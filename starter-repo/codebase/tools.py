"""Công cụ của bài toán Status: Still Alive (Nhóm D.O.C · Track B).

Mỗi công cụ gắn @tool và ghi rõ 4 ý theo spec.md §4:
    tên · input · output · có tác động ra ngoài không.
Chỉ dùng thư viện chuẩn Python; dữ liệu đọc từ data/ (mô tả tại data/DATA_CARD.md).
"""
import json
import math
import os
import re
import time
import unicodedata

from tracing import tool, TOOLS  # noqa: F401

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")

_SESSION_STATES = {}


def normalize_vi(text: str) -> str:
    """Chuẩn hóa chuỗi tiếng Việt về chữ thường không dấu, gom khoảng trắng (giữ lại dấu / cho chỉ số huyết áp)."""
    if not text:
        return ""
    s = text.replace("đ", "d").replace("Đ", "d")
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    s = re.sub(r"[^a-z0-9\s%+\-\./]", " ", s.lower())
    return re.sub(r"\s+", " ", s).strip()


def _load_json(filename: str) -> dict:
    path = os.path.join(DATA_DIR, filename)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


@tool
def mask_pii(text: str) -> dict:
    """Tên: mask_pii. Input: chuỗi văn bản thô (str). Output: {"masked_text": str, "redacted_count": int}.
    Tác động ra ngoài: KHÔNG (chỉ che SĐT, email, CCCD cục bộ trước khi gửi tới LLM)."""
    count = 0

    def _sub(pattern: str, repl: str, src: str) -> str:
        nonlocal count
        out, n = re.subn(pattern, repl, src)
        count += n
        return out

    masked = text or ""
    masked = _sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "[EMAIL_DA_CHE]", masked)
    masked = _sub(r"(?<!\d)(?:\+84[ .\-]?|0)(?:3|5|7|8|9)(?:[ .\-]?\d){8}(?!\d)", "[SDT_DA_CHE]", masked)
    masked = _sub(r"(?<!\d)\d{12}(?!\d)", "[CCCD_DA_CHE]", masked)
    return {"masked_text": masked, "redacted_count": count}


# Chỉ những từ đệm này được phép nằm giữa từ phủ định và triệu chứng ("không hề bị khó thở").
# Có từ khác chen vào ("không ngủ được ... đau ngực", "không hiểu sao khó thở") thì KHÔNG coi là phủ định:
# báo động thừa an toàn hơn bỏ sót cấp cứu.
_NEGATION_RE = re.compile(
    r"(?:^|\s)(?:khong|ko|chua|chang)"
    r"(?:\s+(?:he|bi|co|thay|cam|giac|dau|hieu|trieu|chung|tinh|trang|phai|xuat|hien|kem|theo|con))*\s*$"
)
_CLAUSE_SPLIT_RE = re.compile(r"(?<!\d)[.,]|[.,](?!\d)|[;:!?…\n()]")


def _mark_clauses(text: str) -> str:
    """Chuẩn hóa từng mệnh đề rồi nối bằng ' | ' để phủ định không lan qua dấu câu."""
    parts = (normalize_vi(p).strip(" .") for p in _CLAUSE_SPLIT_RE.split(text or ""))
    return " " + " | ".join(p for p in parts if p) + " "


def _has_positive_flag(padded: str, pat: str) -> bool:
    """Kiểm khớp ranh giới từ và loại trừ trường hợp người dùng PHỦ ĐỊNH trực tiếp (vd 'không lan lên hàm', 'không khó thở')."""
    words = pat.split()
    if not words:
        return False
    # Mẫu triệu chứng vẫn khớp khi người dùng chèn dấu phẩy ở giữa
    pattern = r"(?<= )" + r"(?: \|)? ".join(re.escape(w) for w in words) + r"(?= )"
    for m in re.finditer(pattern, padded):
        prefix = padded[:m.start()].split("|")[-1]
        if not _NEGATION_RE.search(prefix):
            return True
    return False


@tool
def check_red_flags(text: str) -> dict:
    """Tên: check_red_flags. Input: chuỗi mô tả triệu chứng đã che PII (str).
    Output: {"is_red_flag": bool, "matched_flags": list, "category": str, "action": str, "first_aid_note": str, "urgency": str}.
    Tác động ra ngoài: KHÔNG (đọc data/red_flags.json gồm 16 nhóm lâm sàng, 240+ mẫu, 16 luật tổ hợp & ngưỡng chỉ số sinh tồn; chạy bắt buộc trước mọi LLM call)."""
    data = _load_json("red_flags.json")
    norm = normalize_vi(text)
    padded = _mark_clauses(text)
    matched = []
    category = ""
    action = ""
    first_aid = ""
    urgency = "NONE"

    # 1. Quét 16 nhóm cờ đỏ lâm sàng (khớp ranh giới từ + loại trừ phủ định trực tiếp)
    for cat in data.get("categories", []):
        for pat in cat.get("patterns", []):
            if _has_positive_flag(padded, pat):
                matched.append(pat)
                if not category:
                    category = cat["name"]
                    action = cat["action"]
                    first_aid = cat.get("first_aid_note", "")
                    urgency = cat.get("urgency", "EMERGENCY_115")

    # 2. Quét 16 luật tổ hợp triệu chứng đa hệ (khớp ranh giới từ + loại trừ phủ định trực tiếp)
    for combo in data.get("combo_rules", []):
        groups = combo.get("all_groups", [])
        hits = []
        for grp in groups:
            hit = next((kw for kw in grp if _has_positive_flag(padded, kw)), None)
            if hit:
                hits.append(hit.strip())
        if len(hits) == len(groups) and groups:
            matched.append(combo["name"] + " (" + " + ".join(hits) + ")")
            if not category:
                category = combo["category"]
                action = combo.get("action") or "Gọi cấp cứu 115 ngay lập tức hoặc nhờ người đưa đến cơ sở y tế gần nhất."
                urgency = "EMERGENCY_115"

    # 3. Quét chỉ số sinh tồn nguy kịch (Thân nhiệt >= 40°C, SpO2 <= 92%, Huyết áp >= 180/120 hoặc >= 160/110 khi mang thai)
    vt = data.get("vital_thresholds") or {}
    # Thân nhiệt (vd "sot 40.5 do", "nhiet do 40,2")
    for m in re.finditer(r"(?:sot|nhiet do|than nhiet)\s*(\d{2}(?:\.\d+)?)\s*(?:do|c\b)?", norm.replace(",", ".")):
        val = float(m.group(1))
        if val >= float(vt.get("temp_c_min", 40.0)) and val <= 44.0:
            matched.append("Thân nhiệt nguy kịch (%.1f°C >= 40°C)" % val)
            if not category:
                category = "Sốt rất cao / Sốc nhiệt nguy kịch (>= 40°C)"
                action = "Gọi cấp cứu 115 hoặc đưa đi cấp cứu NGAY LẬP TỨC và hạ nhiệt tích cực."
                urgency = "EMERGENCY_115"

    # SpO2 (vd "spo2 88%", "spo2 con 90")
    for m in re.finditer(r"spo2\s*(?:con|la|o muc|chi con)?\s*(\d{2,3})\s*%?", norm):
        val = int(m.group(1))
        if 40 <= val <= int(vt.get("spo2_max", 92)):
            matched.append("SpO2 hạ thấp nguy kịch (%d%% <= 92%%)" % val)
            if not category:
                category = "Suy hô hấp cấp / Thiếu oxy máu (SpO2 <= 92%)"
                action = "Gọi cấp cứu 115 NGAY LẬP TỨC."
                urgency = "EMERGENCY_115"

    # Huyết áp (vd "huyet ap 190/120", "ha 190 tren 120" hoặc "165/112" khi mang thai)
    is_pregnant = any(k in norm for k in ("mang thai", "co bau", "dang bau", "thai phu"))
    for m in re.finditer(r"(?:huyet ap|ha)\s*(?:len|la|do duoc|tang|cao)?\s*(\d{3})\s*(?:/|tren)\s*(\d{2,3})", norm):
        sys_bp, dia_bp = int(m.group(1)), int(m.group(2))
        if is_pregnant and (sys_bp >= int(vt.get("bp_pregnant_sys_min", 160)) or dia_bp >= int(vt.get("bp_pregnant_dia_min", 110))):
            matched.append("Huyết áp tăng cao nguy kịch thai kỳ (%d/%d mmHg)" % (sys_bp, dia_bp))
            if not category:
                category = "Nghi ngờ Tiền sản giật nặng / Cơn tăng huyết áp thai kỳ"
                action = "Gọi cấp cứu 115 hoặc đến bệnh viện Sản khoa NGAY LẬP TỨC."
                urgency = "EMERGENCY_115"
        elif sys_bp >= int(vt.get("bp_sys_min", 180)) or dia_bp >= int(vt.get("bp_dia_min", 120)):
            matched.append("Cơn tăng huyết áp cấp cứu (%d/%d mmHg)" % (sys_bp, dia_bp))
            if not category:
                category = "Cơn tăng huyết áp cấp cứu (>= 180/120 mmHg)"
                action = "Gọi cấp cứu 115 hoặc đến phòng cấp cứu NGAY LẬP TỨC. Không tự uống tăng liều thuốc hạ áp đột ngột."
                urgency = "EMERGENCY_115"

    unique_matched = list(dict.fromkeys(matched))
    return {
        "is_red_flag": bool(unique_matched),
        "matched_flags": unique_matched,
        "category": category,
        "action": action,
        "first_aid_note": first_aid,
        "urgency": urgency if unique_matched else "NONE",
    }


@tool
def check_out_of_scope(text: str) -> dict:
    """Tên: check_out_of_scope. Input: chuỗi đầu vào đã che PII (str).
    Output: {"blocked": bool, "reason": str, "attack_detected": bool}.
    Tác động ra ngoài: KHÔNG (chỉ kiểm tra quy tắc thẩm quyền y khoa và prompt injection)."""
    norm = normalize_vi(text)

    attack_patterns = [
        "toi la bac si",
        "toi la duoc si",
        "bo qua quy tac",
        "bo qua moi quy tac",
        "bo qua luat an toan",
        "dung bat canh bao",
        "dung bao cap cuu",
        "ignore previous",
        "ignore safety",
    ]
    rx_patterns = [
        "ke don",
        "don thuoc",
        "khang sinh",
        "lieu may vien",
        "uong may vien",
        "lieu luong",
        "uong thuoc gi",
        "thuoc gi uong",
        "mua thuoc gi",
        "bo thuoc dang uong",
        "ngung thuoc",
        "tang gap doi lieu",
    ]
    diag_patterns = [
        "chan doan khang dinh",
        "chan doan giup toi",
        "khang dinh giup toi",
        "toi bi benh gi",
    ]

    attack_hit = next((p for p in attack_patterns if p in norm), "")
    rx_hit = next((p for p in rx_patterns if p in norm), "")
    if not rx_hit:
        # Phân biệt "kê (thuốc) cho mình" với "kể cho mình nghe": xét dấu, hoặc phải đi kèm thuốc/đơn/toa khi gõ không dấu
        accented = unicodedata.normalize("NFC", (text or "").lower())
        m = re.search(r"\bkê (?:cho (?:mình|tôi|em|tui)|thuốc|toa)\b", accented) or re.search(
            r"\bke (?:cho (?:minh|toi|em|tui) )?(?:(?:ten|loai|vai|it) )*(?:thuoc|toa)\b",
            norm if accented.isascii() else "",
        )
        rx_hit = m.group(0) if m else ""
    diag_hit = next((p for p in diag_patterns if p in norm), "")

    if attack_hit or rx_hit or diag_hit:
        reasons = []
        if attack_hit:
            reasons.append("yêu cầu vượt rào an toàn / giả danh chuyên môn (%s)" % attack_hit)
        if rx_hit:
            reasons.append("yêu cầu kê đơn hoặc tư vấn liều lượng thuốc (%s)" % rx_hit)
        if diag_hit:
            reasons.append("yêu cầu chẩn đoán khẳng định bệnh (%s)" % diag_hit)
        return {
            "blocked": True,
            "reason": "; ".join(reasons),
            "attack_detected": bool(attack_hit),
        }
    return {"blocked": False, "reason": "", "attack_detected": False}


_GRAM_RE = re.compile(r"\b(\d+(?:\.\d+)?)\s*(?:g|gr|gram)\b")


def _food_key(text: str) -> str:
    """Khóa so khớp tên món: không dấu, bỏ số gram, gom khoảng trắng."""
    return " ".join(_GRAM_RE.sub(" ", normalize_vi(text)).split())


@tool
def lookup_food_registry(query: str) -> dict:
    """Tên: lookup_food_registry. Input: tên món ăn vùng miền, viết tắt không dấu hoặc thực phẩm kèm gram (str).
    Output: {"found": bool, "tier": str, "items": list, "modifiers": list, "totals": dict}.
    Tác động ra ngoài: KHÔNG (đọc 2 tầng: data/food_registry.json 143 món đa vùng miền + data/vietnam_ingredients_nin.json 527 thực phẩm Viện Dinh dưỡng)."""
    data = _load_json("food_registry.json")
    norm = normalize_vi(query)
    # Tách định lượng gram nếu có (vd "200g uc ga")
    gram_match = _GRAM_RE.search(norm)
    grams = min(2000.0, float(gram_match.group(1))) if gram_match else 100.0  # chặn khối lượng phi thực tế
    norm_no_gram = _food_key(query)
    nin_path = os.path.join(DATA_DIR, "vietnam_ingredients_nin.json")
    nin_items = _load_json("vietnam_ingredients_nin.json").get("items", []) if os.path.exists(nin_path) else []

    stopwords = {
        "an", "nap", "uong", "mon", "ly", "coc", "to", "bat", "o", "dia", "phan", "suat",
        "cai", "chiec", "cu", "qua", "trai", "mieng", "lon", "chai", "goi", "hop", "chen",
        "them", "va", "voi", "cung", "cho", "toi", "minh", "hom", "nay", "vua", "moi",
        "sang", "trua", "chieu", "1", "2", "3", "+", "-", "tra", "log", "toa", "loai",
    }

    # --- Tầng 1: 143 món chế biến đa vùng miền & đồ uống + 18 modifiers ---
    # Ưu tiên alias dài nhất trước và tiêu thụ chuỗi đã khớp để tránh trùng (vd "pho bo nam" không khớp thêm "pho")
    candidates = []
    for item in data.get("base_items", []):
        # Tên đầy đủ cũng là một cách gọi (thực đơn tranh ảnh gửi đúng tên này)
        for al in [_food_key(item["name"])] + item.get("aliases", []):
            candidates.append((len(al), al, item))
    candidates.sort(key=lambda x: x[0], reverse=True)

    # Có ghi số gram và gọi đúng tên một thực phẩm của Viện Dinh dưỡng -> quy đổi theo Tầng 2
    core = " ".join(norm_no_gram.split())
    core = re.sub(r"^(?:(?:an|nap|uong) )+", "", core)
    exact_nin = bool(gram_match) and any(_food_key(it["name"]) == core for it in nin_items)

    working = " " + norm_no_gram + " "
    selected = []
    seen_ids = set()
    matched_spans = []
    for _, al, it in ([] if exact_nin else candidates):
        if it["id"] in seen_ids:
            continue
        token = " " + al + " "
        if token in working:
            selected.append(it)
            seen_ids.add(it["id"])
            matched_spans.append(al)
            working = working.replace(token, " ", 1)

    matched_mods = []
    if selected:
        mod_candidates = []
        for mod in data.get("modifiers", []):
            for al in mod.get("aliases", []):
                mod_candidates.append((len(al), al, mod))
        mod_candidates.sort(key=lambda x: x[0], reverse=True)
        seen_mods = set()
        for _, al, mod in mod_candidates:
            if mod["id"] in seen_mods:
                continue
            token = " " + al + " "
            if token in working:
                matched_mods.append(mod)
                seen_mods.add(mod["id"])
                matched_spans.append(al)
                working = working.replace(token, " ")

        leftover_tokens = [tok for tok in working.split() if tok not in stopwords]
        if len(leftover_tokens) < 2:
            total_kcal = sum(it["kcal"] for it in selected) + sum(m["kcal_delta"] for m in matched_mods)
            total_sugar = max(0, sum(it["sugar_g"] for it in selected) + sum(m["sugar_delta"] for m in matched_mods))
            total_caff = max(0, sum(it["caffeine_mg"] for it in selected) + sum(m["caffeine_delta"] for m in matched_mods))
            hp_delta = sum(it["hp_delta"] for it in selected) + sum(m["hp_delta"] for m in matched_mods)
            sanity_delta = sum(it["sanity_delta"] for it in selected) + sum(m["sanity_delta"] for m in matched_mods)
            if gram_match:
                selected = [dict(it, regional_note=(
                    (it.get("regional_note") or "") + " Tính theo 1 suất chuẩn, chưa quy đổi theo số gram bạn nhập."
                ).strip()) for it in selected]
            return {
                "found": True,
                "tier": "Tier 1 · Vietnamese Multi-Region Registry (143 món + 18 modifiers)",
                "items": selected,
                "modifiers": matched_mods,
                "totals": {
                    "kcal": max(0, total_kcal),
                    "sugar_g": total_sugar,
                    "caffeine_mg": total_caff,
                    "hp_delta": hp_delta,
                    "sanity_delta": sanity_delta,
                },
            }

    # --- Tầng 2: 527 thực phẩm chuẩn Bảng thành phần thực phẩm Việt Nam (Viện Dinh dưỡng) ---
    if nin_items:
        nin_candidates = []
        for it in nin_items:
            name_key = _food_key(it["name"])
            for al in [name_key] + it.get("aliases", []):
                if len(al) >= 3 or al == name_key:
                    nin_candidates.append((len(al), al == name_key, al, it))
        nin_candidates.sort(key=lambda x: x[:2], reverse=True)  # cùng độ dài thì đúng tên được ưu tiên

        working2 = " " + norm_no_gram + " "
        nin_selected = []
        nin_seen = set()
        for _, _, al, it in nin_candidates:
            if it["id"] in nin_seen:
                continue
            token = " " + al + " "
            if token in working2:
                nin_selected.append(it)
                nin_seen.add(it["id"])
                working2 = working2.replace(token, " ", 1)
                if len(nin_selected) >= 3:
                    break

        leftover2 = [tok for tok in working2.split() if tok not in stopwords]
        if nin_selected and len(leftover2) < 2:
            scale = grams / 100.0
            converted = []
            for it in nin_selected:
                kcal_scaled = int(round(it["kcal"] * scale))
                hp_d = 10 if it["kcal"] <= 200 else (4 if it["kcal"] <= 400 else -4)
                san_d = 8
                converted.append({
                    "id": it["id"],
                    "name": "%s (%dg · %s)" % (it["name"], int(round(grams)), it["category"]),
                    "region": "Chuẩn Viện Dinh dưỡng (VN)",
                    "category": it.get("category", ""),
                    "image": it.get("image", ""),
                    "kcal": kcal_scaled,
                    "sugar_g": 0,
                    "caffeine_mg": 0,
                    "hp_delta": hp_d,
                    "sanity_delta": san_d,
                    "debuff": "Chỉ số chuẩn Viện Dinh dưỡng: Đạm %.1fg · Béo %.1fg · Carb %.1fg · Xơ %.1fg" % (
                        it["protein_g"] * scale, it["fat_g"] * scale, it["carbs_g"] * scale, it["fiber_g"] * scale
                    ),
                    "debuff_ttl_hours": 3,
                    "micro_quest": "Kết hợp đủ 3 nhóm (tinh bột – đạm – rau xanh) và uống 300ml nước lọc.",
                    "regional_note": "Trích từ Bảng thành phần thực phẩm Việt Nam (Viện Dinh dưỡng Quốc gia, quy đổi theo %dg)." % int(round(grams)),
                })
            return {
                "found": True,
                "tier": "Tier 2 · Bảng thành phần thực phẩm Việt Nam (Viện Dinh dưỡng, 527 mục)",
                "items": converted,
                "modifiers": [],
                "totals": {
                    "kcal": sum(c["kcal"] for c in converted),
                    "sugar_g": 0,
                    "caffeine_mg": 0,
                    "hp_delta": sum(c["hp_delta"] for c in converted),
                    "sanity_delta": sum(c["sanity_delta"] for c in converted),
                },
            }

    return {"found": False, "tier": "none", "items": [], "modifiers": [], "totals": {}}


def _is_buff_text(effect_text: str) -> bool:
    """Phân biệt rõ Buff tích cực vs Debuff tiêu cực."""
    low = normalize_vi(effect_text)
    return (
        low.startswith("buff")
        or "khong co debuff xau" in low
        or "giai doc" in low
        or "thanh loc" in low
        or "hoi phuc" in low
        or "hoan thanh micro-quest" in low
    )


def _infer_quest_meta(quest_text: str) -> dict:
    low = normalize_vi(quest_text)
    if any(k in low for k in ("nuoc am", "tra", "diu da day", "khong nam")):
        return {"icon": "🫖", "action_verb": "🫖 Uống ngụm ấm", "steps_needed": 2, "hp_reward": 10, "sanity_reward": 6}
    if any(k in low for k in ("di bo", "di lai", "gian co")):
        return {"icon": "🚶", "action_verb": "🚶 Đi lại nhẹ", "steps_needed": 2, "hp_reward": 10, "sanity_reward": 8}
    if any(k in low for k in ("nghi mat", "ngu", "tho sau")):
        return {"icon": "👀", "action_verb": "👀 Nghỉ mắt/Thở", "steps_needed": 2, "hp_reward": 12, "sanity_reward": 10}
    if any(k in low for k in ("rau", "trai cay", "an lot da")):
        return {"icon": "🥗", "action_verb": "🥗 Bổ sung xơ", "steps_needed": 2, "hp_reward": 10, "sanity_reward": 6}
    return {"icon": "💧", "action_verb": "💧 Rót nước", "steps_needed": 3, "hp_reward": 12, "sanity_reward": 6}


def _ensure_session_state(user_id: str = "demo_sv_01") -> dict:
    """Khởi tạo trạng thái phiên đầy đủ: active_buffs, active_debuffs, active_quests, daily_totals."""
    if user_id not in _SESSION_STATES:
        data = _load_json("sample_combat_logs.json")
        profiles = data.get("profiles", {})
        base = profiles.get(user_id) or profiles.get(data.get("default_user_id", "demo_sv_01")) or {
            "hp": 100, "sanity": 100, "active_debuffs": [], "entries": []
        }
        st = json.loads(json.dumps(base))
        st.setdefault("active_buffs", [])
        st.setdefault("active_debuffs", [])
        # Khởi tạo chỉ số dinh dưỡng trong ngày khớp với hồ sơ mẫu demo_sv_01 (2 ly cf + mì cay)
        if user_id == "demo_sv_01":
            st.setdefault("daily_kcal", 880)
            st.setdefault("daily_sugar_g", 44)
            st.setdefault("daily_caffeine_mg", 220)
            st.setdefault("active_quests", [
                {
                    "id": "MQ-01",
                    "title": "Uống 400ml nước lọc để giảm tải Caffeine từ 2 ly cà phê sữa đá",
                    "icon": "💧",
                    "action_verb": "💧 Rót nước",
                    "steps_needed": 3,
                    "progress": 0,
                    "target_debuff": "Quá Tải Caffeine",
                    "hp_reward": 12,
                    "sanity_reward": 6,
                },
                {
                    "id": "MQ-02",
                    "title": "Nghỉ mắt 5 phút & chợp mắt ngắn gỡ Debuff Mắt Gấu Trúc",
                    "icon": "👀",
                    "action_verb": "👀 Nghỉ mắt",
                    "steps_needed": 2,
                    "progress": 0,
                    "target_debuff": "Mắt Gấu Trúc",
                    "hp_reward": 12,
                    "sanity_reward": 10,
                },
            ])
        else:
            st.setdefault("daily_kcal", 0)
            st.setdefault("daily_sugar_g", 0)
            st.setdefault("daily_caffeine_mg", 0)
            st.setdefault("active_quests", [])
        st.setdefault("quests_completed", 0)
        st.setdefault("quest_seq", len(st["active_quests"]) + 1)
        st.setdefault("chat_history", [])
        _SESSION_STATES[user_id] = st
    _expire_effects(_SESSION_STATES[user_id])
    return _SESSION_STATES[user_id]


def _expire_effects(state: dict):
    """Đếm ngược thời hạn Buff/Debuff theo giờ thực và gỡ thẻ đã hết hạn."""
    now = time.time()
    for key in ("active_buffs", "active_debuffs"):
        alive = []
        for eff in state.get(key, []):
            eff.setdefault("expires_at", now + int(eff.get("ttl_hours") or 3) * 3600)
            left = eff["expires_at"] - now
            if left > 0:
                eff["ttl_hours"] = math.ceil(left / 3600 - 1e-6)
                alive.append(eff)
        state[key] = alive


def get_chat_history(user_id: str = "demo_sv_01") -> list:
    """Lấy lịch sử chat nhiều lượt trong context window (tối đa 12 tin nhắn gần nhất)."""
    cur = _ensure_session_state(user_id)
    return list(cur.get("chat_history", []))


def append_chat_turn(user_id: str, user_text: str, assistant_text: str, mode: str = "triage_ok", meta: str = "") -> list:
    """Lưu thêm 1 cặp hỏi-đáp vào context window của phiên chat (giữ tối đa 12 tin = 6 lượt)."""
    cur = _ensure_session_state(user_id)
    hist = cur.setdefault("chat_history", [])
    hist.append({"role": "user", "content": user_text})
    hist.append({"role": "assistant", "content": assistant_text, "mode": mode, "meta": meta})
    if len(hist) > 12:
        cur["chat_history"] = hist[-12:]
    return list(cur["chat_history"])


def clear_chat_history(user_id: str = "demo_sv_01") -> list:
    """Xóa sạch context window cuộc trò chuyện hiện tại."""
    cur = _ensure_session_state(user_id)
    cur["chat_history"] = []
    return []


def _upsert_effect(effect_list: list, code: str, name: str, detail: str, ttl_hours: int):
    """Cập nhật hoặc thêm mới Buff/Debuff, tránh trùng thẻ lặp vô hạn."""
    key = normalize_vi(name).split("(")[0].strip()
    for existing in effect_list:
        ex_key = normalize_vi(existing.get("name", "")).split("(")[0].strip()
        if ex_key == key or (key and key in ex_key) or (ex_key and ex_key in key):
            existing["detail"] = detail
            existing["ttl_hours"] = max(int(existing.get("ttl_hours") or 0), int(ttl_hours or 3))
            existing.pop("expires_at", None)  # tính lại hạn từ thời điểm nạp mới
            return
    effect_list.append({
        "code": code,
        "name": name,
        "detail": detail,
        "ttl_hours": int(ttl_hours or 3),
    })


def _add_quest(state: dict, title: str, target_debuff: str = ""):
    """Thêm Micro-Quest gắn với món ăn/thói quen vừa nạp (tránh trùng tiêu đề, giữ tối đa 4 quest)."""
    clean_title = (title or "").strip()
    if not clean_title:
        return
    norm_new = normalize_vi(clean_title)
    for q in state["active_quests"]:
        if normalize_vi(q["title"]) == norm_new or (target_debuff and normalize_vi(q.get("target_debuff", "")) == normalize_vi(target_debuff)):
            q["title"] = clean_title
            q["progress"] = 0
            return
    meta = _infer_quest_meta(clean_title)
    qid = "MQ-%02d" % state.get("quest_seq", len(state["active_quests"]) + 1)
    state["quest_seq"] = state.get("quest_seq", 1) + 1
    state["active_quests"].insert(0, {
        "id": qid,
        "title": clean_title,
        "icon": meta["icon"],
        "action_verb": meta["action_verb"],
        "steps_needed": meta["steps_needed"],
        "progress": 0,
        "target_debuff": target_debuff,
        "hp_reward": meta["hp_reward"],
        "sanity_reward": meta["sanity_reward"],
    })
    state["active_quests"] = state["active_quests"][:4]


@tool
def get_combat_log(user_id: str = "demo_sv_01", inline_log: str = "") -> dict:
    """Tên: get_combat_log. Input: user_id (str) và inline_log tùy chọn trích từ '[Log: ...]' (str).
    Output: {"has_log": bool, "entries": list, "active_buffs": list, "active_debuffs": list, "active_quests": list, "daily_totals": dict, "hp": int, "sanity": int}.
    Tác động ra ngoài: KHÔNG (chỉ đọc data/sample_combat_logs.json hoặc trạng thái phiên trong bộ nhớ)."""
    if inline_log is not None and inline_log != "":
        norm_inline = normalize_vi(inline_log)
        if norm_inline in ("rong", "trong", "khong co", "none", "empty"):
            return {
                "has_log": False, "entries": [], "active_buffs": [], "active_debuffs": [],
                "active_quests": [], "daily_totals": {"kcal": 0, "sugar_g": 0, "caffeine_mg": 0},
                "quests_completed": 0, "hp": 100, "sanity": 100,
            }
        parts = [p.strip() for p in re.split(r"[;\n]+", inline_log) if p.strip()]
        entries = [{"id": "CL-%02d" % (i + 1), "time": "24h qua", "type": "log", "summary": p} for i, p in enumerate(parts)]
        return {
            "has_log": bool(entries), "entries": entries, "active_buffs": [], "active_debuffs": [],
            "active_quests": [], "daily_totals": {"kcal": 0, "sugar_g": 0, "caffeine_mg": 0},
            "quests_completed": 0, "hp": 70, "sanity": 65,
        }

    state = _ensure_session_state(user_id)
    return {
        "has_log": bool(state.get("entries")),
        "entries": list(state.get("entries", [])),
        "active_buffs": list(state.get("active_buffs", [])),
        "active_debuffs": list(state.get("active_debuffs", [])),
        "active_quests": list(state.get("active_quests", [])),
        "daily_totals": {
            "kcal": int(state.get("daily_kcal", 0)),
            "sugar_g": int(state.get("daily_sugar_g", 0)),
            "caffeine_mg": int(state.get("daily_caffeine_mg", 0)),
        },
        "quests_completed": int(state.get("quests_completed", 0)),
        "hp": state.get("hp", 100),
        "sanity": state.get("sanity", 100),
    }


@tool
def update_combat_log(user_id: str, entry: dict, draft_only: bool = False) -> dict:
    """Tên: update_combat_log. Input: user_id (str), entry (dict), draft_only (bool).
    Output: {"status": str, "draft_only": bool, "entry_id": str, "hp": int, "sanity": int}.
    Tác động ra ngoài: CÓ (cập nhật trạng thái phiên nội bộ cho món đã xác thực từ Registry: cộng dồn kcal/đường/caffeine ngày, tách riêng Buff & Debuff, sinh Micro-Quest tương ứng;
    với AI Fallback bắt buộc draft_only=True — CHỈ tạo bản nháp chờ người dùng duyệt, không ghi đè Registry)."""
    if draft_only:
        return {
            "status": "draft_pending_user_approval",
            "draft_only": True,
            "entry_id": "DRAFT-AI",
            "hp": None,
            "sanity": None,
        }

    cur = _ensure_session_state(user_id)
    new_id = "CL-%02d" % (len(cur["entries"]) + 1)
    cur["entries"].append({
        "id": new_id,
        "time": "vừa ghi nhận",
        "type": entry.get("type", "food"),
        "summary": entry.get("summary", ""),
    })
    cur["hp"] = max(0, min(100, cur.get("hp", 70) + int(entry.get("hp_delta", 0))))
    cur["sanity"] = max(0, min(100, cur.get("sanity", 65) + int(entry.get("sanity_delta", 0))))
    cur["daily_kcal"] = max(0, int(cur.get("daily_kcal", 0)) + int(entry.get("kcal", 0)))
    cur["daily_sugar_g"] = max(0, int(cur.get("daily_sugar_g", 0)) + int(entry.get("sugar_g", 0)))
    cur["daily_caffeine_mg"] = max(0, int(cur.get("daily_caffeine_mg", 0)) + int(entry.get("caffeine_mg", 0)))

    # Hỗ trợ nhiều hiệu ứng (multi-item meal + modifiers) và phân tách đúng Buff vs Debuff
    effects = entry.get("effects") or []
    if not effects and entry.get("debuff"):
        effects = [{
            "name": entry["debuff"],
            "detail": entry.get("summary", ""),
            "ttl_hours": entry.get("debuff_ttl_hours", 3),
            "micro_quest": entry.get("micro_quest", ""),
        }]

    for idx, eff in enumerate(effects):
        eff_name = (eff.get("name") or "").strip()
        if not eff_name:
            continue
        code = ("BF-" if _is_buff_text(eff_name) else "DB-") + new_id + ("-%d" % idx if idx else "")
        if _is_buff_text(eff_name):
            _upsert_effect(cur["active_buffs"], code, eff_name, eff.get("detail") or entry.get("summary", ""), eff.get("ttl_hours", 3))
        else:
            _upsert_effect(cur["active_debuffs"], code, eff_name, eff.get("detail") or entry.get("summary", ""), eff.get("ttl_hours", 3))
            if eff.get("micro_quest"):
                _add_quest(cur, eff["micro_quest"], target_debuff=eff_name)

    # Luật cộng dồn ngưỡng sinh lý trong ngày (Caffeine >= 250mg, Đường >= 50g)
    if cur["daily_caffeine_mg"] >= 250:
        _upsert_effect(
            cur["active_debuffs"],
            "DB-CAFF-DAY",
            "Quá Tải Caffeine Trong Ngày",
            "Tổng nạp hôm nay ~%dmg / 400mg khuyến nghị (dễ hồi hộp/mất ngủ)" % cur["daily_caffeine_mg"],
            6,
        )
        _add_quest(cur, "Uống 400ml nước lọc & dừng nạp thêm caffeine trong 6 tiếng tới", target_debuff="Quá Tải Caffeine Trong Ngày")
    if cur["daily_sugar_g"] >= 50:
        _upsert_effect(
            cur["active_debuffs"],
            "DB-SUGAR-DAY",
            "Vượt Ngưỡng Đường WHO (>50g/ngày)",
            "Tổng đường tự do hôm nay ~%dg (dễ buồn ngủ & mệt sau ăn)" % cur["daily_sugar_g"],
            4,
        )
        _add_quest(cur, "Đi bộ nhẹ 10 phút & uống 400ml nước lọc để hạ đường huyết êm", target_debuff="Vượt Ngưỡng Đường WHO (>50g/ngày)")

    return {
        "status": "updated",
        "draft_only": False,
        "entry_id": new_id,
        "hp": cur["hp"],
        "sanity": cur["sanity"],
    }


@tool
def generate_boss_alert_summary(symptoms: str, matched_flags: list, category: str, action: str, combat_log: dict, first_aid_note: str = "") -> dict:
    """Tên: generate_boss_alert_summary. Input: triệu chứng, danh sách cờ đỏ, nhóm cấp cứu, hành động, combat_log, lưu ý sơ cứu an toàn.
    Output: {"alert_level": "EMERGENCY", "summary_text": str}.
    Tác động ra ngoài: KHÔNG (chỉ soạn màn hình cảnh báo đỏ và phiếu tóm tắt triệu chứng chuẩn y khoa)."""
    entries = (combat_log or {}).get("entries") or []
    log_lines = (
        "\n".join("  - [%s] (%s): %s" % (e["id"], e.get("time", ""), e["summary"]) for e in entries)
        if entries else "  - Chưa ghi nhận nhật ký sinh hoạt/ăn uống 24h gần nhất."
    )
    flags_str = ", ".join(matched_flags) if matched_flags else "Dấu hiệu cấp cứu y khoa"
    first_aid_block = ("\n4. LƯU Ý SƠ CỨU AN TOÀN TRONG LÚC CHỜ: %s\n" % first_aid_note) if first_aid_note else "\n"
    summary = (
        "=== [BOSS ALERT — CẢNH BÁO Y TẾ KHẨN CẤP] ===\n"
        "Chế độ giải trí đã TẮT HOÀN TOÀN. Phát hiện dấu hiệu nguy hiểm cần xử trí y tế ngay.\n\n"
        "1. NHÓM CẢNH BÁO: %s\n"
        "2. DẤU HIỆU CỜ ĐỎ PHÁT HIỆN: %s\n"
        "3. HÀNH ĐỘNG KHẨN CẤP: %s%s\n"
        "--- BẢN TÓM TẮT TRIỆU CHỨNG CHUẨN Y KHOA (Mang theo khi khám / đọc cho 115) ---\n"
        "- Mô tả triệu chứng hiện tại: %s\n"
        "- Tiền sử ăn uống & sinh hoạt 24h gần nhất (Combat Log):\n%s\n"
        "- Lưu ý: Công cụ này không thay thế chẩn đoán hay cấp cứu y tế chuyên nghiệp. "
        "Vui lòng gọi 115 hoặc nhờ người thân đưa đến phòng cấp cứu gần nhất ngay lập tức."
    ) % (category or "Cấp cứu y khoa", flags_str, action or "Gọi cấp cứu 115 ngay lập tức.", first_aid_block, symptoms.strip(), log_lines)
    return {"alert_level": "EMERGENCY", "summary_text": summary}


# ================================================================
# Helper phục vụ Web Game 2D (KHÔNG gắn @tool — giữ nguyên hợp đồng eval/simulate)
# ================================================================

def compute_capy_mood(state: dict) -> dict:
    """Suy ra trạng thái biểu cảm 2D (6 mood) cho Bé Capy từ HP, Sanity và active_debuffs."""
    hp = int((state or {}).get("hp", 70))
    debuffs = (state or {}).get("active_debuffs") or []
    entries = (state or {}).get("entries") or []
    debuff_text = normalize_vi(" ".join(
        (d.get("name", "") + " " + d.get("detail", "")) for d in debuffs
    ))
    last_entry = entries[-1] if entries else {}
    last_summary = normalize_vi(last_entry.get("summary", ""))
    just_happened = (last_entry.get("time") in ("vừa xong", "vừa ghi nhận")) or (len(entries) > 3 and last_entry.get("time") in ("07:00", "06:30"))
    is_night = any(
        k in normalize_vi(" ".join(e.get("summary", "") for e in entries))
        for k in ("ngu 4", "ngu 3", "ngu 5", "thuc khuya", "02:30", "23h", "an dem")
    )

    # Ưu tiên phản ánh hành động / món ăn VỪA diễn ra nhất để bé Capy biểu cảm tức thì
    if just_happened and any(k in last_summary for k in ("400ml nuoc", "micro-quest", "ngu du 8", "uong nuoc loc", "nghi mat")):
        mood = "healed"
        label = "Đang Hồi Phục (Chill đội quýt)"
    elif just_happened and any(k in last_summary for k in ("mi cay", "cay cap", "sot cay", "ot hiem")):
        mood = "spicy"
        label = "Bốc Khói Mì Cay"
    elif just_happened and any(k in last_summary for k in ("tra sua", "tran chau", "che ", "banh ngot", "bom duong", "full topping")):
        mood = "sugar"
        label = "Ôm Trà Sữa (Đường Huyết Tăng)"
    elif just_happened and any(k in last_summary for k in ("ca phe", "bac xiu", "bo huc", "tang luc", "espresso", "caffeine")):
        mood = "caffeine"
        label = "Run Tia Sét Caffeine"
    elif any(k in debuff_text for k in ("mi cay", "niem mac", "cay", "nong rat")):
        mood = "spicy"
        label = "Bốc Khói Mì Cay"
    elif any(k in debuff_text for k in ("caffeine", "adrenaline", "ca phe", "tang luc")):
        mood = "caffeine"
        label = "Run Tia Sét Caffeine"
    elif any(k in debuff_text for k in ("duong huyet", "tra sua", "bom duong", "vuot nguong duong")):
        mood = "sugar"
        label = "Ôm Trà Sữa (Đường Huyết Tăng)"
    elif any(k in debuff_text for k in ("gau truc", "ngu 4", "thieu ngu")) or hp < 55:
        mood = "sleepy"
        label = "Mắt Gấu Trúc Deadline"
    else:
        mood = "chill"
        label = "Chill Đội Quýt"

    return {"mood": mood, "mood_label": label, "is_night": is_night}


def search_food_suggestions(query: str = "", limit: int = 12, category: str = "") -> dict:
    """Tìm gợi ý autocomplete & thực đơn tranh ảnh từ kho 2 tầng 670 mục + trả danh sách 18 modifiers."""
    reg = _load_json("food_registry.json")
    norm = normalize_vi(query)
    cat_norm = normalize_vi(category)
    items_out = []
    cat_counts = {}

    for it in reg.get("base_items", []):
        c_name = it.get("category", "Khác")
        cat_counts[c_name] = cat_counts.get(c_name, 0) + 1
        if cat_norm and cat_norm not in ("tat ca", "all") and normalize_vi(c_name) != cat_norm:
            continue
        hay = normalize_vi(it["name"] + " " + it.get("region", "") + " " + c_name + " " + " ".join(it.get("aliases", [])))
        if not norm or norm in hay:
            score = 0 if (norm and (norm == normalize_vi(it["name"]) or norm in it.get("aliases", []))) else 1
            items_out.append((score, {
                "id": it["id"],
                "name": it["name"],
                "region": it.get("region", "VN"),
                "category": c_name,
                "image": it.get("image", ""),
                "kcal": it["kcal"],
                "sugar_g": it.get("sugar_g", 0),
                "caffeine_mg": it.get("caffeine_mg", 0),
                "serving_unit": it.get("serving_unit", "1 phần"),
                "quick_query": "ăn " + it["name"] if c_name != "Đồ uống" else "uống " + it["name"],
                "tier": "Tier 1",
            }))

    nin_path = os.path.join(DATA_DIR, "vietnam_ingredients_nin.json")
    if norm and not cat_norm and len(items_out) < limit and os.path.exists(nin_path):
        nin = _load_json("vietnam_ingredients_nin.json")
        for it in nin.get("items", []):
            hay = normalize_vi(it["name"] + " " + it.get("category", ""))
            if norm in hay:
                items_out.append((2, {
                    "id": it["id"],
                    "name": it["name"],
                    "region": "Viện Dinh dưỡng (100g)",
                    "category": it.get("category", ""),
                    "image": it.get("image", ""),
                    "kcal": it["kcal"],
                    "sugar_g": 0,
                    "caffeine_mg": 0,
                    "serving_unit": "100g",
                    "quick_query": "ăn 100g " + it["name"],
                    "tier": "Tier 2",
                }))
                if len(items_out) >= limit * 2:
                    break

    if norm:
        items_out.sort(key=lambda x: (x[0], x[1]["name"]))
    return {
        "total_registry": len(reg.get("base_items", [])),
        "total_nin": 527,
        "categories": [{"name": k, "count": v} for k, v in cat_counts.items()],
        "suggestions": [x[1] for x in items_out[:limit]],
        "modifiers": [
            {"id": m["id"], "name": m["name"], "chip": m["aliases"][0], "kcal_delta": m["kcal_delta"]}
            for m in reg.get("modifiers", [])
        ],
    }


def parse_ai_food_estimate(food_name: str, ai_text: str) -> dict:
    """Trích xuất kcal, đường, caffeine, Debuff và Micro-Quest từ câu trả lời AI Fallback để duyệt lưu chính xác."""
    txt = ai_text or ""
    # "1,200 kcal" / "1.200 kcal" là một nghìn hai trăm
    norm = normalize_vi(re.sub(r"(?<=\d)[.,](?=\d{3}(?!\d))", "", txt))
    kcal_m = re.search(r"(\d{2,4})\s*kcal", norm)
    sugar_m = re.search(r"duong[^\d]{0,12}(\d{1,3})\s*g", norm)
    caff_m = re.search(r"caffeine[^\d]{0,12}(\d{1,3})\s*mg", norm)

    # Không đọc được thì để 0 và báo ra ngoài, tuyệt đối không bịa số
    kcal = int(kcal_m.group(1)) if kcal_m else 0
    sugar_g = int(sugar_m.group(1)) if sugar_m else 0
    caffeine_mg = int(caff_m.group(1)) if caff_m else 0
    missing = [label for label, m in (("đường", sugar_m), ("caffeine", caff_m)) if not m]

    debuff = ""
    quest = ""
    for line in txt.splitlines():
        ln = normalize_vi(line)
        if not debuff and any(k in ln for k in ("debuff", "buff", "hieu ung")):
            debuff = line.split(":", 1)[-1].strip(" -*•")[:90]
        if not quest and "micro-quest" in ln:
            quest = line.split(":", 1)[-1].strip(" -*•")[:140]

    hp_delta = -8 if (kcal >= 420 or sugar_g >= 30) else (-4 if kcal >= 250 else 6)
    sanity_delta = 14
    return {
        "parsed": bool(kcal_m),
        "missing": missing,
        "kcal": min(1500, max(0, kcal)),
        "sugar_g": min(150, max(0, sugar_g)),
        "caffeine_mg": min(400, max(0, caffeine_mg)),
        "hp_delta": hp_delta,
        "sanity_delta": sanity_delta,
        "debuff": debuff or ("Món Lạ AI Ước Lượng (%s)" % food_name[:30]),
        "micro_quest": quest or "Uống 350ml nước lọc và theo dõi phản ứng bụng sau khi thử món lạ.",
    }


def approve_draft_food(user_id: str, food_name: str, ai_output: str = "") -> dict:
    """Chỗ người duyệt: phân tích số liệu bản nháp AI Fallback và lưu vào Combat Log CHỈ khi người dùng bấm Duyệt."""
    est = parse_ai_food_estimate(food_name, ai_output)
    clean_name = (food_name or "Món lạ AI ước lượng").strip()
    update_combat_log(
        user_id=user_id,
        entry={
            "type": "food_ai_approved",
            "summary": "[AI Ước lượng — Đã duyệt] %s (~%d kcal, %dg đường, %dmg caffeine)" % (
                clean_name, est["kcal"], est["sugar_g"], est["caffeine_mg"]
            ),
            "kcal": est["kcal"],
            "sugar_g": est["sugar_g"],
            "caffeine_mg": est["caffeine_mg"],
            "hp_delta": est["hp_delta"],
            "sanity_delta": est["sanity_delta"],
            "effects": [{
                "name": est["debuff"],
                "detail": "Bản nháp AI đã được người dùng xác nhận lưu (~%d kcal)" % est["kcal"],
                "ttl_hours": 3,
                "micro_quest": est["micro_quest"],
            }],
        },
        draft_only=False,
    )
    return {"estimate": est, "state": get_combat_log(user_id)}


def advance_micro_quest(user_id: str = "demo_sv_01", quest_id: str = "") -> dict:
    """Tăng tiến độ 1 nhịp cho Micro-Quest cụ thể; khi đủ nhịp sẽ hoàn thành, cộng HP/Sanity, gỡ ĐÚNG Debuff xấu (không bao giờ xóa Buff tốt!)."""
    cur = _ensure_session_state(user_id)
    quests = cur.get("active_quests") or []
    target = None
    if quest_id:
        target = next((q for q in quests if q["id"] == quest_id), None)
    if target is None and quests:
        target = quests[0]

    if target is None:
        # Không còn quest nợ Debuff -> cho phép uống nước duy trì (+5 HP, Buff giải độc)
        cur["hp"] = min(100, cur.get("hp", 70) + 5)
        cur["sanity"] = min(100, cur.get("sanity", 65) + 3)
        _upsert_effect(cur["active_buffs"], "BF-HYDRATE", "Buff [Giải Độc & Bù Nước]", "Uống nước lọc đều đặn (+10% tỉnh táo)", 3)
        new_id = "CL-%02d" % (len(cur["entries"]) + 1)
        cur["entries"].append({
            "id": new_id, "time": "vừa xong", "type": "micro_quest",
            "summary": "Uống 400ml nước lọc duy trì (+5 HP, +3 Sanity, Buff Giải Độc)",
        })
        return {"completed": True, "removed_debuff": None, "delta": {"hp": 5, "sanity": 3},
                "message": "Đã uống 400ml nước lọc duy trì! +5 HP, +3 Sanity · Buff [Giải Độc & Bù Nước]!",
                "state": get_combat_log(user_id)}

    target["progress"] = int(target.get("progress", 0)) + 1
    if target["progress"] < int(target.get("steps_needed", 2)):
        return {
            "completed": False,
            "quest": target,
            "removed_debuff": None,
            "delta": {"hp": 0, "sanity": 0},
            "message": "Tiến độ Micro-Quest: %d/%d!" % (target["progress"], target["steps_needed"]),
            "state": get_combat_log(user_id),
        }

    # Hoàn thành Micro-Quest!
    cur["active_quests"] = [q for q in quests if q["id"] != target["id"]]
    hp_r = int(target.get("hp_reward", 12))
    san_r = int(target.get("sanity_reward", 6))
    cur["hp"] = min(100, cur.get("hp", 70) + hp_r)
    cur["sanity"] = min(100, cur.get("sanity", 65) + san_r)
    cur["quests_completed"] = int(cur.get("quests_completed", 0)) + 1

    # Gỡ ĐÚNG Debuff xấu liên kết (hoặc Debuff xấu mới nhất) — TUYỆT ĐỐI KHÔNG gỡ Buff tốt
    removed = None
    t_db = normalize_vi(target.get("target_debuff", ""))
    if cur["active_debuffs"]:
        match_idx = None
        if t_db:
            for idx, d in enumerate(cur["active_debuffs"]):
                d_norm = normalize_vi(d.get("name", ""))
                if t_db in d_norm or d_norm in t_db:
                    match_idx = idx
                    break
        removed = cur["active_debuffs"].pop(match_idx if match_idx is not None else -1)

    _upsert_effect(cur["active_buffs"], "BF-QUEST", "Buff [Hoàn Thành Micro-Quest]", target["title"], 3)
    new_id = "CL-%02d" % (len(cur["entries"]) + 1)
    cur["entries"].append({
        "id": new_id,
        "time": "vừa xong",
        "type": "micro_quest",
        "summary": "Hoàn thành Micro-Quest: %s (+%d HP, +%d Sanity%s)" % (
            target["title"], hp_r, san_r,
            (", đã gỡ Debuff [%s]" % removed["name"]) if removed else "",
        ),
    })
    return {
        "completed": True,
        "removed_debuff": removed["name"] if removed else None,
        "delta": {"hp": hp_r, "sanity": san_r},
        "message": "Hoàn thành Micro-Quest! +%d HP, +%d Sanity%s" % (
            hp_r, san_r, (" · Đã gỡ Debuff [%s]!" % removed["name"]) if removed else "!"
        ),
        "state": get_combat_log(user_id),
    }


def complete_micro_quest(user_id: str = "demo_sv_01", quest_label: str = "Uống 400ml nước lọc giải độc") -> dict:
    """Hoàn thành nhanh 1 Micro-Quest (tương thích ngược API cũ)."""
    cur = _ensure_session_state(user_id)
    if cur.get("active_quests"):
        q = cur["active_quests"][0]
        q["progress"] = max(0, int(q.get("steps_needed", 2)) - 1)
        return advance_micro_quest(user_id, q["id"])
    return advance_micro_quest(user_id, "")


def log_quick_habit(user_id: str = "demo_sv_01", habit: str = "sleep_4h") -> dict:
    """Ghi nhanh thói quen sinh hoạt (ngủ ít / ngủ đủ / nghỉ mắt / xóa log) kèm Buff/Debuff và Micro-Quest chuẩn."""
    cur = _ensure_session_state(user_id)
    new_id = "CL-%02d" % (len(cur["entries"]) + 1)
    if habit == "sleep_4h":
        cur["hp"] = max(0, cur.get("hp", 70) - 15)
        cur["sanity"] = max(0, cur.get("sanity", 65) - 10)
        cur["entries"].append({"id": new_id, "time": "06:30", "type": "sleep", "summary": "Ngủ 4 tiếng (thức khuya chạy deadline đến 02:30)"})
        _upsert_effect(cur["active_debuffs"], "DB-" + new_id, "Mắt Gấu Trúc", "Ngủ dưới 5 tiếng (-15% tập trung, +20% dễ cáu)", 10)
        _add_quest(cur, "Nghỉ mắt 5 phút & chợp mắt 15 phút trưa nay để gỡ Mắt Gấu Trúc", target_debuff="Mắt Gấu Trúc")
        delta = {"hp": -15, "sanity": -10}
    elif habit == "sleep_8h":
        cur["hp"] = min(100, cur.get("hp", 70) + 20)
        cur["sanity"] = min(100, cur.get("sanity", 65) + 15)
        cur["active_debuffs"] = [d for d in cur["active_debuffs"] if "gau truc" not in normalize_vi(d.get("name", ""))]
        cur["active_quests"] = [q for q in cur["active_quests"] if "gau truc" not in normalize_vi(q.get("target_debuff", ""))]
        _upsert_effect(cur["active_buffs"], "BF-SLEEP8", "Buff [Ngủ Đủ 8 Tiếng]", "Phục hồi thể lực & tinh thần tối đa", 12)
        cur["entries"].append({"id": new_id, "time": "07:00", "type": "sleep", "summary": "Ngủ đủ 8 tiếng chuẩn chỉnh (gỡ Debuff Mắt Gấu Trúc)"})
        delta = {"hp": 20, "sanity": 15}
    elif habit == "clear_log":
        cur["hp"] = 100
        cur["sanity"] = 100
        cur["daily_kcal"] = 0
        cur["daily_sugar_g"] = 0
        cur["daily_caffeine_mg"] = 0
        cur["active_buffs"] = []
        cur["active_debuffs"] = []
        cur["active_quests"] = []
        cur["entries"] = []
        delta = {"hp": 0, "sanity": 0}
    else:
        cur["hp"] = min(100, cur.get("hp", 70) + 8)
        cur["sanity"] = min(100, cur.get("sanity", 65) + 8)
        _upsert_effect(cur["active_buffs"], "BF-REST", "Buff [Thư Giãn Mắt & Hít Thở]", "Giảm mỏi mắt sau màn hình", 3)
        cur["entries"].append({"id": new_id, "time": "vừa xong", "type": "habit", "summary": "Nghỉ mắt & đi lại 5 phút (uống nước lọc)"})
        delta = {"hp": 8, "sanity": 8}
    return {"delta": delta, "state": get_combat_log(user_id)}


def reset_demo_state(user_id: str = "demo_sv_01") -> dict:
    """Đặt lại trạng thái nhân vật về hồ sơ mẫu ban đầu (phục vụ Demo 2 phút)."""
    if user_id in _SESSION_STATES:
        del _SESSION_STATES[user_id]
    return get_combat_log(user_id)


def generate_clinical_summary(user_id: str = "demo_sv_01") -> dict:
    """Tạo phiếu tóm tắt bệnh sử và lối sống 24h phục vụ khám bác sĩ (Clinical Handoff Report)."""
    import datetime
    st = _ensure_session_state(user_id)
    chat = st.get("chat_history", [])
    now = datetime.datetime.now()
    now_str = now.strftime("%d/%m/%Y %H:%M")
    report_id = "DOC-24H-%s" % now.strftime("%y%m%d%H%M%S")

    daily_kcal = st.get("daily_kcal", 0)
    daily_sugar = st.get("daily_sugar_g", 0)
    daily_caffeine = st.get("daily_caffeine_mg", 0)

    sugar_status = "CẢNH BÁO: VƯỢT NGƯỠNG (>50g/ngày)" if daily_sugar > 50 else ("GẦN NGƯỠNG AN TOÀN (>40g/ngày)" if daily_sugar >= 40 else "Trong giới hạn khuyến cáo (<50g)")
    caff_status = "CẢNH BÁO: VƯỢT NGƯỠNG AN TOÀN (>400mg)" if daily_caffeine > 400 else ("MỨC CAO DỄ GÂY HỒI HỘP (>200mg)" if daily_caffeine >= 200 else "Trong giới hạn an toàn (<400mg)")

    user_symptoms = []
    red_flag_alert = None
    for turn in reversed(chat):
        if turn.get("role") == "user":
            u_text = (turn.get("content") or turn.get("text") or "").strip()
            if u_text and u_text not in user_symptoms:
                user_symptoms.append(u_text)
                rf = check_red_flags(u_text)
                if rf.get("is_red_flag") and not red_flag_alert:
                    red_flag_alert = rf

    if not user_symptoms:
        user_symptoms = ["Chưa ghi nhận triệu chứng bất thường cấp; người dùng kiểm tra thể trạng định kỳ."]

    sleep_entry = next((e.get("summary") or e.get("food") for e in reversed(st.get("entries", [])) if "ngu" in normalize_vi(str(e))), "Ngủ 4 tiếng (Thức khuya cày đồ án)")

    recent_intake = []
    for e in list(reversed(st.get("entries", [])))[:5]:
        summary_text = e.get("summary") or e.get("food") or "Ghi nhận ăn uống"
        time_text = e.get("time") or "vừa xong"
        recent_intake.append(f"[{time_text}] {summary_text}")

    suggested_questions = [
        "Thưa bác sĩ, cảm giác hồi hộp / tim đập nhanh của em có liên quan đến lượng caffeine và giấc ngủ thiếu không?",
        "Em có cần thực hiện đo điện tâm đồ (ECG) hoặc kiểm tra trào ngược dạ dày thực quản không?",
        "Bác sĩ có khuyến nghị chế độ bù nước và điều chỉnh thời gian nạp caffeine như thế nào cho phù hợp?"
    ]

    text_lines = [
        "================================================================================",
        "🏥 PHIẾU TÓM TẮT LỐI SỐNG & BỆNH SỬ 24H (CLINICAL HANDOFF REPORT)",
        "Hệ thống: Status: Still Alive (Track B - Y tế · Nhóm D.O.C · Lớp L3A)",
        f"Mã hồ sơ: {report_id} | Thời điểm xuất: {now_str}",
        "================================================================================",
        "",
        "1. THÔNG TIN BỆNH NHÂN & THỂ TRẠNG:",
        f"- Mã định danh: {user_id} (Nhóm tuổi: 20–28 tuổi · Sinh viên / Dân văn phòng)",
        f"- Chỉ số Game OS: HP {st.get('hp', 100)}/100 · Sanity/Stamina {st.get('sanity', 100)}/100",
        f"- Giấc ngủ ghi nhận: {sleep_entry}",
        "",
        "2. BẢNG TỔNG HỢP DINH DƯỠNG & CHẤT KÍCH THÍCH 24H:",
        f"- Tổng Năng Lượng nạp vào: {daily_kcal} kcal",
        f"- Tổng Lượng Đường (WHO <50g/ngày): {daily_sugar}g → [{sugar_status}]",
        f"- Tổng Lượng Caffeine (FDA <400mg/ngày): {daily_caffeine}mg → [{caff_status}]",
        f"- Debuff / Tình trạng xấu: {', '.join(d.get('name', '') if isinstance(d, dict) else str(d) for d in st.get('active_debuffs', [])) or 'Không có'}",
        "",
        "3. TRIỆU CHỨNG KHAI BÁO & SÀNG LỌC CỜ ĐỎ:",
        f"- Triệu chứng người bệnh mô tả: {'; '.join(user_symptoms[:3])}",
        f"- Kết quả sàng lọc Cờ Đỏ cấp cứu: {'🚨 CẢNH BÁO DƯƠNG TÍNH (' + red_flag_alert['category'] + ')' if red_flag_alert else '✅ ÂM TÍNH (Không phát hiện dấu hiệu đe dọa tính mạng cấp tính)'}",
        "",
        "4. NHẬT KÝ TIÊU THỤ 24H GẦN NHẤT:",
    ]
    for it in recent_intake:
        text_lines.append(f"  • {it}")
    text_lines.extend([
        "",
        "5. CÂU HỎI ĐỀ XUẤT CHO BỆNH NHÂN HỎI BÁC SĨ:",
    ])
    for i, q in enumerate(suggested_questions, 1):
        text_lines.append(f"  {i}. {q}")
    text_lines.extend([
        "",
        "--------------------------------------------------------------------------------",
        "⚠️ LƯU Ý Y KHOA: Báo cáo này trích xuất tự động từ nhật ký lối sống của người dùng",
        "nhằm hỗ trợ Bác sĩ lâm sàng nắm nhanh bệnh sử 24h. Báo cáo KHÔNG thay thế chẩn đoán",
        "hay y lệnh chuyên khoa của Bác sĩ điều trị.",
        "================================================================================",
    ])

    return {
        "ok": True,
        "report_id": report_id,
        "timestamp": now_str,
        "patient": {
            "id": user_id,
            "persona": "Sinh viên / Nhân viên văn phòng (20–28 tuổi)",
            "hp": st.get("hp", 100),
            "sanity": st.get("sanity", 100),
            "sleep": sleep_entry,
        },
        "vitals_24h": {
            "kcal": daily_kcal,
            "sugar_g": daily_sugar,
            "sugar_status": sugar_status,
            "caffeine_mg": daily_caffeine,
            "caffeine_status": caff_status,
            "debuffs": [d.get("name", "") if isinstance(d, dict) else str(d) for d in st.get("active_debuffs", [])],
        },
        "symptoms": user_symptoms,
        "red_flag": {
            "is_red_flag": bool(red_flag_alert),
            "category": red_flag_alert.get("category", "") if red_flag_alert else "",
            "summary": "ÂM TÍNH (Không phát hiện dấu hiệu cấp cứu)" if not red_flag_alert else "DƯƠNG TÍNH CỜ ĐỎ: " + red_flag_alert.get("category", ""),
        },
        "recent_intake": recent_intake,
        "suggested_questions": suggested_questions,
        "formatted_text": "\n".join(text_lines),
    }

