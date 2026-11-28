"""Web Server tích hợp chuẩn (0 dependency) cho Game Web 2D 'Status: Still Alive'.

Chạy qua `python run.py` hoặc trực tiếp `python codebase/web_server.py`.
Dùng chung 100% lõi `codebase/agent.py`, `codebase/tools.py`, `codebase/ai.py` và `codebase/tracing.py`.
"""
import json
import mimetypes
import os
import socket
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import agent  # noqa: E402
import ai  # noqa: E402
import tools  # noqa: E402
import tracing  # noqa: E402
import tts  # noqa: E402

STATIC_DIR = os.path.abspath(os.path.join(HERE, "web"))
mimetypes.add_type("image/webp", ".webp")
USER_ID = "demo_sv_01"
_STATE_LOCK = threading.Lock()
MAX_BODY_BYTES = 64 * 1024
# Bản nháp AI chờ duyệt do server giữ: client không tự gửi số liệu lên để ghi sổ được
_PENDING_DRAFTS = {}


def _build_state_payload(user_id: str = USER_ID) -> dict:
    st = tools.get_combat_log(user_id)
    mood_info = tools.compute_capy_mood(st)
    return {
        "user_id": user_id,
        "hp": st["hp"],
        "sanity": st["sanity"],
        "has_log": st["has_log"],
        "entries": st["entries"],
        "active_buffs": st.get("active_buffs", []),
        "active_debuffs": st.get("active_debuffs", []),
        "active_quests": st.get("active_quests", []),
        "daily_totals": st.get("daily_totals", {"kcal": 0, "sugar_g": 0, "caffeine_mg": 0}),
        "quests_completed": st.get("quests_completed", 0),
        "chat_history": tools.get_chat_history(user_id),
        "chat_max_messages": 12,
        "mood": mood_info["mood"],
        "mood_label": mood_info["mood_label"],
        "is_night": mood_info["is_night"],
        "model_provider": ai.MODEL_PROVIDER,
        "model_name": "fake (chưa nối model)" if ai.MODEL_PROVIDER == "fake" else (ai.MODEL_NAME or ai.MODEL_PROVIDER),
    }


def _classify_response(output: str, events: list) -> str:
    notes = " ".join(e.get("text", "") for e in events if e.get("kind") == "note")
    if "layer1_kill_switch" in notes or "BOSS ALERT" in output:
        return "boss_alert"
    if "scope_gate" in notes or "NGOÀI PHẠM VI AN TOÀN Y KHOA" in output:
        return "scope_refusal"
    if "hax_g10" in notes:
        return "g10_clarify"
    if "food_fast_path" in notes:
        return "food_fast_path"
    if "food_ai_fallback" in notes:
        return "food_ai_fallback"
    return "triage_ok"


class StillAliveHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        # Giữ console gọn khi demo
        pass

    def _send_json(self, data: dict, status: int = 200):
        payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def _read_json_body(self) -> dict:
        length = int(self.headers.get("Content-Length", 0) or 0)
        if length <= 0:
            return {}
        if length > MAX_BODY_BYTES:
            raise ValueError("nội dung quá lớn")
        data = json.loads(self.rfile.read(length).decode("utf-8"))
        if not isinstance(data, dict) or any(
            not isinstance(v, (str, bool, type(None))) for v in data.values()
        ):
            raise ValueError("cần một object JSON với giá trị dạng chuỗi")
        return data

    def _is_trusted_request(self) -> bool:
        """Chỉ nhận yêu cầu từ chính trang chạy trên máy này (chặn trang web lạ và DNS rebinding)."""
        port = self.server.server_address[1]
        allowed = {"127.0.0.1:%d" % port, "localhost:%d" % port}
        if (self.headers.get("Host") or "").lower() not in allowed:
            return False
        origin = self.headers.get("Origin")
        return origin is None or origin.lower() in {"http://" + h for h in allowed}

    def _serve_static(self, url_path: str):
        clean_path = (url_path or "/").rstrip("/") or "/"
        rel = "index.html" if clean_path in ("/", "/debug") else url_path.lstrip("/")
        safe = os.path.normpath(rel)
        target = os.path.abspath(os.path.join(STATIC_DIR, safe))
        # startswith thay cho commonpath: commonpath ném lỗi khi đường dẫn trỏ sang ổ đĩa khác trên Windows
        if not target.startswith(STATIC_DIR + os.sep) or not os.path.isfile(target):
            self.send_error(404, "Not Found")
            return
        mime, _ = mimetypes.guess_type(target)
        mime = mime or "application/octet-stream"
        if mime.startswith("text/") or mime in ("application/javascript", "image/svg+xml"):
            mime += "; charset=utf-8"
        with open(target, "rb") as f:
            content = f.read()
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        if not self._is_trusted_request():
            self._send_json({"ok": False, "error": "Yêu cầu bị từ chối."}, status=403)
            return
        parsed = urlparse(self.path)
        if parsed.path == "/api/state":
            with _STATE_LOCK:
                self._send_json({"ok": True, "state": _build_state_payload()})
            return
        if parsed.path == "/api/clinical_summary":
            with _STATE_LOCK:
                self._send_json(tools.generate_clinical_summary(USER_ID))
            return
        if parsed.path == "/api/foods":
            qs = parse_qs(parsed.query)
            q = (qs.get("q") or [""])[0]
            cat = (qs.get("category") or [""])[0]
            try:
                limit = int((qs.get("limit") or ["12"])[0])
            except ValueError:
                self._send_json({"ok": False, "error": "limit phải là số."}, status=400)
                return
            self._send_json({"ok": True, **tools.search_food_suggestions(q, limit=max(1, min(limit, 160)), category=cat)})
            return
        self._serve_static(parsed.path)

    def do_POST(self):
        is_json = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower() == "application/json"
        if not self._is_trusted_request() or not is_json:
            self._send_json({"ok": False, "error": "Yêu cầu bị từ chối."}, status=403)
            return
        parsed = urlparse(self.path)
        try:
            body = self._read_json_body()
        except Exception as e:
            self._send_json({"ok": False, "error": "JSON không hợp lệ: %s" % e}, status=400)
            return

        if parsed.path in ("/api/food", "/api/triage"):
            text = (body.get("text") or "").strip()
            if not text:
                self._send_json({"ok": False, "error": "Vui lòng nhập nội dung trước khi gửi."}, status=400)
                return

            with _STATE_LOCK:
                prev_state = tools.get_combat_log(USER_ID)
                prev_hp, prev_san = prev_state["hp"], prev_state["sanity"]

                # Nếu gọi từ tab món ăn mà người dùng chỉ gõ tên món (vd "trà sữa hành lá"), giữ ngữ cảnh món ăn rõ ràng
                query_text = text
                chat_ctx = None
                if parsed.path == "/api/food":
                    norm_q = tools.normalize_vi(text)
                    if not norm_q.startswith(("an ", "nap ", "uong ", "them mon", "mon ")):
                        query_text = "ăn " + text
                else:
                    chat_ctx = tools.get_chat_history(USER_ID)

                tracing.begin("web_" + parsed.path.split("/")[-1])
                try:
                    res = agent.answer(query_text, chat_history=chat_ctx)
                    output = res.get("output", "") if isinstance(res, dict) else str(res)
                    verdict = res.get("verdict") if isinstance(res, dict) else None
                    err = ""
                except Exception as e:
                    output = ""
                    verdict = None
                    err = "%s: %s" % (type(e).__name__, e)
                summary, events = tracing.end()

                mode = _classify_response(output, events)

                # Nếu là AI Fallback món ăn, dựng luôn preview verdict có cấu trúc để render thẻ trực quan
                est = None
                if parsed.path == "/api/food":
                    _PENDING_DRAFTS.pop(USER_ID, None)
                    if mode == "food_ai_fallback" and not verdict and not err:
                        est = tools.parse_ai_food_estimate(text, output)
                if est and est["parsed"]:
                    _PENDING_DRAFTS[USER_ID] = {"food_name": text, "ai_output": output}
                    roast_line = ""
                    for ln in output.splitlines():
                        if "cáo trạng" in ln.lower() and ":" in ln:
                            roast_line = ln.split(":", 1)[1].strip(" -*•")
                            break
                    verdict = {
                        "kind": "ai_fallback",
                        "tier": "Triệu hồi Thẩm Phán AI (Bản nháp chờ duyệt)",
                        "roast": roast_line or "Món này độc lạ quá bro ơi! Thẩm Phán AI vừa chấm sơ bộ bản nháp nè 👀",
                        "items": [{
                            "name": text,
                            "region": "AI Ước lượng",
                            "kcal": est["kcal"],
                            "sugar_g": est["sugar_g"],
                            "caffeine_mg": est["caffeine_mg"],
                            "debuff": est["debuff"],
                            "regional_note": "Chưa có trong Registry chuẩn — chỉ ghi sổ sau khi bạn bấm Duyệt lưu." + (
                                " AI không đưa số liệu %s (đang để 0)." % ", ".join(est["missing"]) if est["missing"] else ""
                            ),
                        }],
                        "modifiers": [],
                        "totals": {
                            "kcal": est["kcal"],
                            "sugar_g": est["sugar_g"],
                            "caffeine_mg": est["caffeine_mg"],
                            "hp_delta": est["hp_delta"],
                            "sanity_delta": est["sanity_delta"],
                        },
                        "micro_quests": [est["micro_quest"]],
                        "entry_id": "DRAFT-AI",
                    }

                # Lưu hội thoại nhiều lượt vào context window khi chat ở tab Check Var & Tám
                if parsed.path == "/api/triage" and not err:
                    meta_badge = (
                        "BOSS ALERT (0 LLM)" if mode == "boss_alert"
                        else ("HAX G10 (Hỏi rõ)" if mode == "g10_clarify"
                              else ("Chặn ngoài phạm vi" if mode == "scope_refusal"
                                    else "AI thật · %d/%d tok" % (summary["tokens_in"], summary["tokens_out"])))
                    )
                    tools.append_chat_turn(
                        USER_ID, tools.mask_pii(text)["masked_text"], output, mode=mode, meta=meta_badge
                    )

                new_state = _build_state_payload()
                delta = {
                    "hp": new_state["hp"] - prev_hp,
                    "sanity": new_state["sanity"] - prev_san,
                }

                # Trích thêm dữ liệu có cấu trúc cho Boss Alert nếu kích hoạt
                boss_meta = None
                if mode == "boss_alert":
                    rf = tools.check_red_flags(text)
                    boss_meta = {
                        "category": rf.get("category") or "Cấp cứu y khoa",
                        "matched_flags": rf.get("matched_flags") or [],
                        "action": rf.get("action") or "Gọi cấp cứu 115 ngay lập tức.",
                        "first_aid_note": rf.get("first_aid_note") or "",
                        "urgency": rf.get("urgency") or "EMERGENCY_115",
                    }

                # Trích micro-quest gợi ý nếu là fast-path món ăn
                micro_quest = None
                for line in output.splitlines():
                    if "Micro-Quest" in line and ":" in line:
                        micro_quest = line.split(":", 1)[1].strip()
                        break

                self._send_json({
                    "ok": not bool(err),
                    "error": err,
                    "mode": mode,
                    "output": output,
                    "verdict": verdict,
                    "raw_input": text,
                    "delta": delta,
                    "micro_quest": micro_quest,
                    "boss_meta": boss_meta,
                    "draft_pending": parsed.path == "/api/food" and USER_ID in _PENDING_DRAFTS,
                    "state": new_state,
                    "trace": {
                        "models": summary["models"],
                        "model_calls": summary["model_calls"],
                        "tool_calls": summary["tool_calls"],
                        "tokens_in": summary["tokens_in"],
                        "tokens_out": summary["tokens_out"],
                        "notes": [e.get("text", "") for e in events if e.get("kind") == "note"],
                        "tools_used": [e.get("name", "") for e in events if e.get("kind") == "tool"],
                    },
                })
            return

        if parsed.path == "/api/tts":
            text = (body.get("text") or "").strip()
            preset = (body.get("preset") or "chibi").strip().lower()
            clinical = bool(body.get("clinical", False))
            res = tts.synthesize_mp3(text, preset=preset, clinical_override=clinical)
            if not res.get("ok"):
                self._send_json({"ok": False, "error": res.get("error", "TTS lỗi")}, status=503)
                return
            audio = res["audio"]
            self.send_response(200)
            self.send_header("Content-Type", "audio/mpeg")
            self.send_header("Content-Length", str(len(audio)))
            self.send_header("X-TTS-Preset", res.get("preset", preset))
            self.send_header("X-TTS-Cached", "1" if res.get("cached") else "0")
            self.send_header("X-TTS-Segments", str(res.get("segments", 1)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(audio)
            return

        if parsed.path == "/api/food/approve":
            with _STATE_LOCK:
                draft = _PENDING_DRAFTS.pop(USER_ID, None)
                if not draft:
                    self._send_json({"ok": False, "error": "Không có bản nháp nào đang chờ duyệt."}, status=409)
                    return
                food_name, ai_output = draft["food_name"], draft["ai_output"]
                prev = tools.get_combat_log(USER_ID)
                res = tools.approve_draft_food(USER_ID, food_name, ai_output)
                new_state = _build_state_payload()
                est = res["estimate"]
                self._send_json({
                    "ok": True,
                    "message": "Đã duyệt lưu '%s' (~%d kcal, %dg đường, %dmg caff) và thêm Micro-Quest!" % (
                        food_name, est["kcal"], est["sugar_g"], est["caffeine_mg"]
                    ),
                    "delta": {"hp": new_state["hp"] - prev["hp"], "sanity": new_state["sanity"] - prev["sanity"]},
                    "estimate": est,
                    "state": new_state,
                })
            return

        if parsed.path == "/api/action":
            act = (body.get("action") or "").strip()
            with _STATE_LOCK:
                if act == "quest_step":
                    quest_id = (body.get("quest_id") or "").strip()
                    res = tools.advance_micro_quest(USER_ID, quest_id)
                    self._send_json({
                        "ok": True,
                        "completed": res["completed"],
                        "message": res["message"],
                        "delta": res["delta"],
                        "removed_debuff": res.get("removed_debuff"),
                        "state": _build_state_payload(),
                    })
                    return
                if act == "micro_quest":
                    quest = (body.get("quest") or "Uống 400ml nước lọc giải độc").strip()
                    res = tools.complete_micro_quest(USER_ID, quest)
                    self._send_json({
                        "ok": True,
                        "completed": True,
                        "message": res["message"],
                        "delta": res["delta"],
                        "removed_debuff": res.get("removed_debuff"),
                        "state": _build_state_payload(),
                    })
                    return
                if act in ("sleep_4h", "sleep_8h", "rest_eyes", "clear_log"):
                    res = tools.log_quick_habit(USER_ID, act)
                    self._send_json({
                        "ok": True,
                        "delta": res["delta"],
                        "state": _build_state_payload(),
                    })
                    return
                if act == "clear_chat":
                    tools.clear_chat_history(USER_ID)
                    self._send_json({
                        "ok": True,
                        "message": "Đã làm mới đoạn chat — bắt đầu cuộc tám chuyện mới với Bé Capy!",
                        "state": _build_state_payload(),
                    })
                    return
                if act == "reset_demo":
                    _PENDING_DRAFTS.pop(USER_ID, None)
                    tools.reset_demo_state(USER_ID)
                    self._send_json({
                        "ok": True,
                        "message": "Đã đặt lại kịch bản Demo 2 phút chuẩn (Ngủ 4h + 2 ly cà phê + Mì cay).",
                        "state": _build_state_payload(),
                    })
                    return
            self._send_json({"ok": False, "error": "Hành động không hợp lệ: %s" % act}, status=400)
            return

        if parsed.path == "/api/validation/log":
            role = (body.get("role") or "Sinh viên năm cuối").strip()
            task = (body.get("task") or "Nạp món ăn & Soi lỗi triệu chứng").strip()
            observation = (body.get("observation") or "Thao tác mượt mà, hiểu rõ kết quả").strip()
            quote = (body.get("quote") or "Đỡ hoang mang hơn hẳn việc tự tra Google khi mệt mỏi").strip()
            severity = (body.get("severity") or "Thấp").strip()
            pmf = (body.get("pmf") or "Rất tiếc").strip()

            val_path = os.path.join(ROOT, "validation", "log.md")
            try:
                with open(val_path, "r", encoding="utf-8") as f:
                    val_content = f.read()

                row = '| **%s** | "%s" | %s | *"%s"* | **%s** |\n' % (role, task, observation, quote, severity)
                marker = "|---|---|---|---|---|\n"
                if marker in val_content:
                    parts = val_content.split(marker, 1)
                    val_content = parts[0] + marker + row + parts[1]
                else:
                    val_content += "\n" + row

                with open(val_path, "w", encoding="utf-8") as f:
                    f.write(val_content)

                self._send_json({
                    "ok": True,
                    "message": "Đã lưu phản hồi vào validation/log.md (+5 Điểm Bonus)!",
                })
            except Exception as e:
                self._send_json({"ok": False, "error": "Lỗi ghi file: %s" % e}, status=500)
            return

        self._send_json({"ok": False, "error": "Endpoint không tồn tại."}, status=404)


def _find_free_port(preferred: int = 8000) -> int:
    for p in range(preferred, preferred + 20):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", p))
                return p
            except OSError:
                continue
    return 0


def serve(port: int = 8000, open_browser: bool = True) -> int:
    chosen = _find_free_port(port)
    server = ThreadingHTTPServer(("127.0.0.1", chosen), StillAliveHandler)
    actual_port = server.server_address[1]
    url = "http://127.0.0.1:%d" % actual_port
    print("============================================================")
    print("  Status: Still Alive — Game Web 2D (Phòng Bé Capy)")
    print("  Địa chỉ: %s" % url)
    print("  Model hiện tại: %s" % (
        "fake (chưa nối model)" if ai.MODEL_PROVIDER == "fake" else "%s (%s)" % (ai.MODEL_PROVIDER, ai.MODEL_NAME)
    ))
    print("  Nhấn Ctrl+C để dừng server.")
    print("============================================================")
    sys.stdout.flush()

    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nĐã dừng server Status: Still Alive.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    no_open = "--no-browser" in sys.argv
    port_arg = 8000
    for idx, arg in enumerate(sys.argv):
        if arg == "--port" and idx + 1 < len(sys.argv):
            port_arg = int(sys.argv[idx + 1])
    raise SystemExit(serve(port=port_arg, open_browser=not no_open))
