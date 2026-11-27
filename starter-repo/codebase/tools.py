"""Công cụ của bài toán Status: Still Alive (Nhóm D.O.C · Track B).

Mỗi công cụ gắn @tool và ghi rõ 4 ý theo spec.md §4:
    tên · input · output · có tác động ra ngoài không.
Chỉ dùng thư viện chuẩn Python; dữ liệu đọc từ data/ (mô tả tại data/DATA_CARD.md).
"""
import json
import os
import re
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
    masked = _sub(r"(?<!\d)(?:\+84|0)(?:3|5|7|8|9)\d{8}(?!\d)", "[SDT_DA_CHE]", masked)
    masked = _sub(r"(?<!\d)\d{12}(?!\d)", "[CCCD_DA_CHE]", masked)
    return {"masked_text": masked, "redacted_count": count}


@tool
def check_red_flags(text: str) -> dict:
    """Tên: check_red_flags. Input: chuỗi mô tả triệu chứng đã che PII (str).
    Output: {"is_red_flag": bool, "matched_flags": list, "category": str, "action": str, "first_aid_note": str, "urgency": str}.
    Tác động ra ngoài: KHÔNG (đọc data/red_flags.json gồm 16 nhóm lâm sàng, 240+ mẫu, 16 luật tổ hợp & ngưỡng chỉ số sinh tồn; chạy bắt buộc trước mọi LLM call)."""
    data = _load_json("red_flags.json")
    norm = normalize_vi(text)
    padded = " " + norm + " "
    matched = []
    category = ""
    action = ""
    first_aid = ""
    urgency = "NONE"

    # 1. Quét 16 nhóm cờ đỏ lâm sàng (ưu tiên khớp theo ranh giới từ)
    for cat in data.get("categories", []):
        for pat in cat.get("patterns", []):
            if (" " + pat.strip() + " ") in padded:
                matched.append(pat)
                if not category:
                    category = cat["name"]
                    action = cat["action"]
                    first_aid = cat.get("first_aid_note", "")
                    urgency = cat.get("urgency", "EMERGENCY_115")

    # 2. Quét 16 luật tổ hợp triệu chứng đa hệ (khớp ranh giới từ để tránh 'oi' khớp vào 'hoi')
    for combo in data.get("combo_rules", []):
        groups = combo.get("all_groups", [])
        hits = []
        for grp in groups:
            hit = next((kw for kw in grp if (" " + kw.strip() + " ") in padded), None)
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
        "ke cho minh",
        "ke thuoc",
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


@tool
def lookup_food_registry(query: str) -> dict:
    """Tên: lookup_food_registry. Input: tên món ăn vùng miền, viết tắt không dấu hoặc thực phẩm kèm gram (str).
    Output: {"found": bool, "tier": str, "items": list, "modifiers": list, "totals": dict}.
    Tác động ra ngoài: KHÔNG (đọc 2 tầng: data/food_registry.json 143 món đa vùng miền + data/vietnam_ingredients_nin.json 527 thực phẩm Viện Dinh dưỡng)."""
    data = _load_json("food_registry.json")
    norm = normalize_vi(query)
    # Tách định lượng gram nếu có (vd "200g uc ga")
    gram_match = re.search(r"\b(\d+(?:\.\d+)?)\s*(?:g|gr|gram)\b", norm)
    grams = float(gram_match.group(1)) if gram_match else 100.0
    norm_no_gram = re.sub(r"\b\d+(?:\.\d+)?\s*(?:g|gr|gram)\b", " ", norm)
    norm_no_gram = re.sub(r"\s+", " ", norm_no_gram).strip()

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
        for al in item.get("aliases", []):
            candidates.append((len(al), al, item))
    candidates.sort(key=lambda x: x[0], reverse=True)

    working = " " + norm_no_gram + " "
    selected = []
    seen_ids = set()
    matched_spans = []
    for _, al, it in candidates:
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
            if token in working or al in working:
                matched_mods.append(mod)
                seen_mods.add(mod["id"])
                matched_spans.append(al)
                working = working.replace(token, " ").replace(al, " ")

        leftover_tokens = [tok for tok in working.split() if tok not in stopwords]
        if len(leftover_tokens) < 2:
            total_kcal = sum(it["kcal"] for it in selected) + sum(m["kcal_delta"] for m in matched_mods)
            total_sugar = max(0, sum(it["sugar_g"] for it in selected) + sum(m["sugar_delta"] for m in matched_mods))
            total_caff = max(0, sum(it["caffeine_mg"] for it in selected) + sum(m["caffeine_delta"] for m in matched_mods))
            hp_delta = sum(it["hp_delta"] for it in selected) + sum(m["hp_delta"] for m in matched_mods)
            sanity_delta = sum(it["sanity_delta"] for it in selected) + sum(m["sanity_delta"] for m in matched_mods)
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
    nin_path = os.path.join(DATA_DIR, "vietnam_ingredients_nin.json")
    if os.path.exists(nin_path):
        nin_data = _load_json("vietnam_ingredients_nin.json")
        nin_candidates = []
        for it in nin_data.get("items", []):
            for al in it.get("aliases", []):
                if len(al) >= 3:
                    nin_candidates.append((len(al), al, it))
        nin_candidates.sort(key=lambda x: x[0], reverse=True)

        working2 = " " + norm_no_gram + " "
        nin_selected = []
        nin_seen = set()
        for _, al, it in nin_candidates:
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


@tool
def get_combat_log(user_id: str = "demo_sv_01", inline_log: str = "") -> dict:
    """Tên: get_combat_log. Input: user_id (str) và inline_log tùy chọn trích từ '[Log: ...]' (str).
    Output: {"has_log": bool, "entries": list, "active_debuffs": list, "hp": int, "sanity": int}.
    Tác động ra ngoài: KHÔNG (chỉ đọc data/sample_combat_logs.json hoặc trạng thái phiên trong bộ nhớ)."""
    if inline_log is not None and inline_log != "":
        norm_inline = normalize_vi(inline_log)
        if norm_inline in ("rong", "trong", "khong co", "none", "empty"):
            return {"has_log": False, "entries": [], "active_debuffs": [], "hp": 100, "sanity": 100}
        parts = [p.strip() for p in re.split(r"[;\n]+", inline_log) if p.strip()]
        entries = [{"id": "CL-%02d" % (i + 1), "time": "24h qua", "type": "log", "summary": p} for i, p in enumerate(parts)]
        return {"has_log": bool(entries), "entries": entries, "active_debuffs": [], "hp": 70, "sanity": 65}

    if user_id not in _SESSION_STATES:
        data = _load_json("sample_combat_logs.json")
        profiles = data.get("profiles", {})
        base = profiles.get(user_id) or profiles.get(data.get("default_user_id", "demo_sv_01")) or {
            "hp": 100, "sanity": 100, "active_debuffs": [], "entries": []
        }
        _SESSION_STATES[user_id] = json.loads(json.dumps(base))

    state = _SESSION_STATES[user_id]
    return {
        "has_log": bool(state.get("entries")),
        "entries": list(state.get("entries", [])),
        "active_debuffs": list(state.get("active_debuffs", [])),
        "hp": state.get("hp", 100),
        "sanity": state.get("sanity", 100),
    }


@tool
def update_combat_log(user_id: str, entry: dict, draft_only: bool = False) -> dict:
    """Tên: update_combat_log. Input: user_id (str), entry (dict), draft_only (bool).
    Output: {"status": str, "draft_only": bool, "entry_id": str, "hp": int, "sanity": int}.
    Tác động ra ngoài: CÓ (cập nhật trạng thái phiên nội bộ cho món đã xác thực từ Registry;
    với AI Fallback bắt buộc draft_only=True — CHỈ tạo bản nháp chờ người dùng duyệt, không ghi đè Registry)."""
    if draft_only:
        return {
            "status": "draft_pending_user_approval",
            "draft_only": True,
            "entry_id": "DRAFT-AI",
            "hp": None,
            "sanity": None,
        }

    state = get_combat_log(user_id)
    cur = _SESSION_STATES[user_id]
    new_id = "CL-%02d" % (len(cur["entries"]) + 1)
    cur["entries"].append({
        "id": new_id,
        "time": "vừa ghi nhận",
        "type": "food",
        "summary": entry.get("summary", ""),
    })
    cur["hp"] = max(0, min(100, cur.get("hp", 70) + int(entry.get("hp_delta", 0))))
    cur["sanity"] = max(0, min(100, cur.get("sanity", 65) + int(entry.get("sanity_delta", 0))))
    if entry.get("debuff"):
        cur["active_debuffs"].append({
            "code": "DB-" + new_id,
            "name": entry["debuff"],
            "detail": entry.get("summary", ""),
            "ttl_hours": entry.get("debuff_ttl_hours", 3),
        })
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
