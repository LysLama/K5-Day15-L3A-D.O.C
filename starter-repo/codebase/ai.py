"""Nối model — chỗ DUY NHẤT trong bản chạy thử gọi model AI.

Hợp đồng (giữ nguyên để khung tracing.py / eval / simulate đo token thật):
    call_model(system: str, user: str) -> dict với 4 khoá:
        "text":       str   chữ model trả về
        "model":      str   tên model đã gọi
        "tokens_in":  int   số token vào lấy từ trường usage của API
        "tokens_out": int   số token ra lấy từ trường usage của API

Hỗ trợ:
  - MODEL_PROVIDER=cloudflare  (Cloudflare Workers AI OpenAI-compatible endpoint + failover pool)
  - MODEL_PROVIDER=openai      (OpenAI / tương thích OpenAI)
  - MODEL_PROVIDER=fake        (chế độ khung không gọi API khi chưa có .env)
"""
import json
import os
import urllib.error
import urllib.request

from tracing import model_call

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOW_RAW = False


def load_env(path=os.path.join(ROOT, ".env")):
    """Đọc file .env (KEY=VALUE mỗi dòng) vào biến môi trường, không ghi đè biến đã có."""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            k = key.strip()
            v = value.strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
                v = v[1:-1]
            os.environ.setdefault(k, v)


load_env()
MODEL_PROVIDER = (os.environ.get("MODEL_PROVIDER") or "fake").strip().lower()
MODEL_NAME = (os.environ.get("MODEL_NAME") or "@cf/meta/llama-3.3-70b-instruct-fp8-fast").strip()
API_KEY = (os.environ.get("API_KEY") or os.environ.get("CLOUDFLARE_API_TOKEN") or "").strip()
CLOUDFLARE_ACCOUNT_ID = (os.environ.get("CLOUDFLARE_ACCOUNT_ID") or "").strip()
LLM_TEMPERATURE = float(os.environ.get("LLM_TEMPERATURE") or "0.3")


def _get_cloudflare_accounts() -> list:
    """Lấy danh sách (account_id, api_token) ưu tiên tài khoản chính + pool dự phòng khi gặp 429/5xx."""
    accounts = []
    if CLOUDFLARE_ACCOUNT_ID and API_KEY:
        accounts.append((CLOUDFLARE_ACCOUNT_ID, API_KEY))
    pool_raw = (os.environ.get("CLOUDFLARE_LLM_POOL") or "").strip()
    if pool_raw:
        try:
            pool = json.loads(pool_raw)
            if isinstance(pool, list):
                for item in pool:
                    aid = str(item.get("account_id") or "").strip()
                    tok = str(item.get("api_token") or item.get("token") or "").strip()
                    if aid and tok and (aid, tok) not in accounts:
                        accounts.append((aid, tok))
        except Exception:
            pass
    return accounts


def post_json(url: str, headers: dict, body: dict, timeout: int = 60) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        method="POST",
        headers=dict({"Content-Type": "application/json", "User-Agent": "StatusStillAlive/1.0"}, **headers),
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", "replace")[:300]
        raise RuntimeError("HTTP %d: %s" % (e.code, err_body))
    if SHOW_RAW:
        print(json.dumps(data, ensure_ascii=False, indent=2)[:3000])
    return data


def _extract_chat_result(data: dict) -> dict:
    """Đọc phản hồi OpenAI-compatible của Cloudflare Workers AI (hoặc fallback native Workers AI)."""
    if "choices" in data and data["choices"]:
        msg = data["choices"][0].get("message") or {}
        text = (msg.get("content") or "").strip()
        u = data.get("usage") or {}
        return {
            "text": text,
            "tokens_in": int(u.get("prompt_tokens") or u.get("input_tokens") or 0),
            "tokens_out": int(u.get("completion_tokens") or u.get("output_tokens") or 0),
        }
    res = data.get("result") or {}
    if isinstance(res, dict) and "response" in res:
        u = res.get("usage") or {}
        return {
            "text": str(res.get("response") or "").strip(),
            "tokens_in": int(u.get("prompt_tokens") or 0),
            "tokens_out": int(u.get("completion_tokens") or 0),
        }
    raise RuntimeError("Phản hồi Cloudflare AI không chứa choices/result: %s" % str(data)[:200])


def _build_messages(system: str, user: str, history: list = None) -> list:
    """Dựng mảng messages chuẩn OpenAI/Cloudflare hỗ trợ hội thoại nhiều lượt (context window)."""
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    if history:
        for turn in history[-12:]:
            role = turn.get("role")
            content = (turn.get("content") or turn.get("text") or "").strip()
            if role in ("user", "assistant") and content:
                messages.append({"role": role, "content": content[:1200]})
    messages.append({"role": "user", "content": user})
    return messages


def call_cloudflare(system: str, user: str, history: list = None, temperature: float = None) -> dict:
    accounts = _get_cloudflare_accounts()
    if not accounts:
        raise RuntimeError("Thiếu CLOUDFLARE_ACCOUNT_ID / CLOUDFLARE_API_TOKEN trong starter-repo/.env")

    messages = _build_messages(system, user, history=history)
    body = {
        "model": MODEL_NAME,
        "messages": messages,
        "temperature": LLM_TEMPERATURE if temperature is None else float(temperature),
        "max_tokens": 750,
    }

    last_err = None
    for account_id, token in accounts:
        url = "https://api.cloudflare.com/client/v4/accounts/%s/ai/v1/chat/completions" % account_id
        try:
            data = post_json(url, {"Authorization": "Bearer " + token}, body, timeout=60)
            return _extract_chat_result(data)
        except Exception as e:
            last_err = e
            continue
    raise RuntimeError("Tất cả tài khoản Cloudflare AI đều lỗi: %s" % last_err)


def call_openai(system: str, user: str, history: list = None, temperature: float = None) -> dict:
    messages = _build_messages(system, user, history=history)
    data = post_json(
        "https://api.openai.com/v1/chat/completions",
        {"Authorization": "Bearer " + API_KEY},
        {"model": MODEL_NAME, "messages": messages, "temperature": LLM_TEMPERATURE if temperature is None else float(temperature)},
    )
    return _extract_chat_result(data)


@model_call
def call_model(system: str, user: str, history: list = None, temperature: float = None) -> dict:
    if MODEL_PROVIDER == "fake":
        last = (user.strip().splitlines() or [""])[-1]
        return {"text": "[câu trả lời giả — chưa nối model] " + last[:60], "model": "fake", "tokens_in": 0, "tokens_out": 0}

    if MODEL_PROVIDER == "cloudflare":
        r = call_cloudflare(system, user, history=history, temperature=temperature)
    elif MODEL_PROVIDER == "openai":
        r = call_openai(system, user, history=history, temperature=temperature)
    else:
        raise NotImplementedError(
            "chưa hỗ trợ MODEL_PROVIDER=%s trong codebase/ai.py — xem docs/connect-model.md"
            % MODEL_PROVIDER
        )

    return {
        "text": r["text"],
        "model": MODEL_NAME,
        "tokens_in": int(r["tokens_in"]),
        "tokens_out": int(r["tokens_out"]),
    }
