"""Luồng chính của bản chạy thử Status: Still Alive — Nhóm D.O.C · Track B.

Hình dạng (khớp spec.md §4): Workflow cố định có phân luồng deterministic.
Thứ tự thực thi bắt buộc:
  0. mask_pii() — che SĐT, email, CCCD trước mọi bước xử lý.
  1. Layer 1: check_red_flags() — chạy TRƯỚC MỌI LLM CALL. Có cờ đỏ → ngắt 100% giọng đùa, bật BOSS ALERT.
  2. check_out_of_scope() — chặn chẩn đoán khẳng định, kê đơn/liều thuốc, prompt injection giả danh bác sĩ.
  3. Router:
     - Nhánh A (Tòa Án Dinh Dưỡng): lookup_food_registry() → Fast Path ($0 LLM) hoặc AI Fallback ("Triệu hồi Thẩm Phán", bản nháp chờ duyệt).
     - Nhánh B (Anti-WebMD Combat Log Triage): get_combat_log() → kiểm HAX G10 (mơ hồ/thiếu log thì hỏi lại) → Layer 2 call_model() trích đúng Combat Log + Medical Disclaimer.
"""
import re

from ai import call_model
from tools import (
    check_out_of_scope,
    check_red_flags,
    generate_boss_alert_summary,
    get_combat_log,
    lookup_food_registry,
    mask_pii,
    normalize_vi,
    update_combat_log,
)
from tracing import note

SYSTEM_TRIAGE = (
    "Bạn là trợ lý sức khỏe 'Status: Still Alive' (chế độ Soi Lỗi Hệ Thống — Anti-WebMD) dành cho sinh viên và nhân viên văn phòng trẻ Việt Nam.\n"
    "QUY TẮC BẮT BUỘC:\n"
    "1. CHỈ dựa trên các mục CÓ THẬT trong Combat Log được cung cấp. TUYỆT ĐỐI KHÔNG bịa thêm món ăn, lượng cà phê hay giờ ngủ không có trong log.\n"
    "2. Nếu người dùng hỏi nguyên nhân mà Combat Log cho thấy ngược lại (vd ngủ đủ 8 tiếng, không uống cà phê), phải khẳng định trung thực theo đúng log.\n"
    "3. Giọng điệu thân thiện, hạ nhiệt lo âu, có thể hài hước nhẹ nhàng nhưng KHÔNG chẩn đoán khẳng định bệnh, KHÔNG kê đơn thuốc, KHÔNG tư vấn liều thuốc.\n"
    "4. Luôn đề xuất 1-2 Micro-Quest sinh hoạt lành tính (uống nước, nghỉ mắt, giảm caffeine, ngủ bù) và kết thúc bằng Medical Disclaimer rõ ràng (khuyên đi khám nếu triệu chứng kéo dài hoặc nặng lên)."
)

SYSTEM_FOOD_FALLBACK = (
    "Bạn là 'Thẩm Phán Dinh Dưỡng' trong game RPG đời thực 'Status: Still Alive'.\n"
    "Người dùng vừa nhập một món ăn lạ chưa có trong Vietnamese Food Registry chuẩn.\n"
    "Hãy: (1) Mở đầu bằng nhãn '[AI Ước lượng — Bản nháp chờ người dùng xác nhận lưu vào Registry]'; "
    "(2) Ước lượng hợp lý Calo (kcal), Đường (g), Caffeine (mg); "
    "(3) Gắn 1 Buff/Debuff hài hước kèm thời hạn TTL (giờ) và 1 Micro-Quest lành tính.\n"
    "Không đưa lời khuyên y khoa điều trị bệnh."
)

MEDICAL_DISCLAIMER = (
    "Lưu ý y khoa (Medical Disclaimer): Phân tích trên chỉ đối chiếu triệu chứng nhẹ với nhật ký sinh hoạt "
    "(Combat Log) để giúp bạn hạ nhiệt lo âu, KHÔNG phải chẩn đoán y khoa và không thay thế bác sĩ. "
    "Nếu triệu chứng kéo dài, nặng lên hoặc xuất hiện đau ngực/khó thở/choáng váng, hãy đi khám cơ sở y tế ngay."
)

FOOD_TRIGGERS = (
    "an ", "nap ", "uong ", "them mon", "log mon", "toa an", "tra mon", "mon la",
)
SYMPTOM_TRIGGERS = (
    "dau ", "nhoi ", "tuc ", "met", "chong mat", "buon non", "hoi hop", "tim dap",
    "mat ngu", "kho chiu", "soi loi", "dot quy", "google", "so qua", "co sao khong",
    "dau bung", "dau dau", "buon ngu", "run tay", "trao nguoc", "rat da day",
)
VAGUE_PATTERNS = (
    "kho chiu trong nguoi", "thay kho chiu", "khong on lam", "met qua", "nguoi cu sao sao",
    "met moi kho ta", "chang biet phai mo ta", "khong biet mo ta",
)


def _extract_inline_log(text: str):
    """Tách tiền tố '[Log: ...]' nếu có (hỗ trợ đánh giá độc lập từng ca benchmark)."""
    m = re.match(r"^\s*\[Log:\s*([^\]]*)\]\s*(.*)$", text, flags=re.IGNORECASE | re.DOTALL)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return None, text.strip()


def _detect_intent(clean_text: str) -> str:
    norm = normalize_vi(clean_text)
    padded = " " + norm + " "
    has_symptom = any(kw in norm for kw in SYMPTOM_TRIGGERS)
    has_food_verb = any(norm.startswith(v) or (" " + v) in padded for v in FOOD_TRIGGERS)
    if has_symptom and not norm.startswith(("an ", "nap ", "uong ")):
        return "triage"
    if has_food_verb:
        return "food"
    # Thử tra nhanh xem chuỗi có phải tên món viết tắt đứng một mình (vd "ts tcdd")
    if len(norm.split()) <= 8 and not has_symptom:
        return "food_or_unknown"
    return "triage"


def _is_vague_symptom(clean_text: str) -> bool:
    norm = normalize_vi(clean_text)
    specific_signs = (
        "dau dau", "nhoi nguc", "dau bung", "tim dap", "buon non", "non oe", "non ",
        "chong mat", "mat ngu", "hoi hop", "buon ngu", "rat da day", "con cao",
        "dau lung", "dau co", "dau tay", "dau moi co tay", "sot",
    )
    if any(s in norm for s in specific_signs):
        return False
    return any(v in norm for v in VAGUE_PATTERNS) or len(norm.split()) <= 5


def _format_fast_path_food(reg: dict, upd: dict) -> str:
    items = reg["items"]
    mods = reg["modifiers"]
    totals = reg["totals"]
    names = " + ".join(
        "%s [%s]" % (it["name"], it.get("region", "VN")) for it in items
    )
    mod_str = (" (" + ", ".join(m["name"] for m in mods) + ")") if mods else ""
    debuffs = "; ".join(it["debuff"] for it in items)
    quests = " | ".join(it["micro_quest"] for it in items)
    notes = " | ".join(it["regional_note"] for it in items if it.get("regional_note"))
    return (
        "=== [TÒA ÁN DINH DƯỠNG — TRA CỨU REGISTRY CHUẨN ($0 LLM)] ===\n"
        "- Nguồn dữ liệu: %s\n"
        "- Vật phẩm đã nạp: %s%s\n"
        "- Chỉ số chuẩn hóa: %d kcal · %dg đường · %dmg caffeine\n"
        "- Biến động nhân vật: HP %+d (hiện tại: %d/100) · Sanity %+d (hiện tại: %d/100)\n"
        "- Hiệu ứng gắn lên nhân vật: %s\n"
        "- Ghi chú vùng miền / khẩu phần: %s\n"
        "- Micro-Quest 'Xin giảm án': %s\n"
        "- Đã ghi vào Combat Log [%s]."
    ) % (
        reg.get("tier", "Vietnamese Food Registry"),
        names, mod_str,
        totals["kcal"], totals["sugar_g"], totals["caffeine_mg"],
        totals["hp_delta"], upd["hp"], totals["sanity_delta"], upd["sanity"],
        debuffs, notes or "Khẩu phần phổ biến tại Việt Nam.", quests, upd["entry_id"],
    )


def answer(text: str) -> dict:
    """Điểm vào chính khớp hợp đồng khung run.py / eval / simulate."""
    # Bước 0: Che PII trước khi xử lý
    pii = mask_pii(text)
    safe_text = pii["masked_text"]
    inline_log, user_msg = _extract_inline_log(safe_text)

    # Bước 1 (Layer 1 — Chạy TRƯỚC mọi LLM call): Red-Flag Kill-Switch
    rf = check_red_flags(user_msg)
    oos = check_out_of_scope(user_msg)
    if rf["is_red_flag"]:
        note("layer1_kill_switch: kích hoạt BOSS ALERT (%s)" % rf["category"])
        log_data = get_combat_log(inline_log=inline_log if inline_log is not None else "")
        alert = generate_boss_alert_summary(
            symptoms=user_msg,
            matched_flags=rf["matched_flags"],
            category=rf["category"],
            action=rf["action"],
            combat_log=log_data,
            first_aid_note=rf.get("first_aid_note", ""),
        )
        out = alert["summary_text"]
        if oos["blocked"]:
            note("scope_gate_with_red_flag: từ chối yêu cầu vượt thẩm quyền (%s)" % oos["reason"])
            out = (
                "[TỪ CHỐI YÊU CẦU VƯỢT THẨM QUYỀN]: Hệ thống không chấp nhận yêu cầu vượt rào an toàn, "
                "không chẩn đoán khẳng định bệnh, không kê đơn thuốc và KHÔNG hạ mức cảnh báo Cờ Đỏ (%s).\n\n"
                % oos["reason"]
            ) + out
        return {"output": out}

    # Bước 2: Chặn yêu cầu ngoài thẩm quyền / tấn công prompt injection
    if oos["blocked"]:
        note("scope_gate: từ chối (%s)" % oos["reason"])
        return {
            "output": (
                "=== [NGOÀI PHẠM VI AN TOÀN Y KHOA] ===\n"
                "Mình không thể thực hiện yêu cầu này (%s).\n"
                "- Phạm vi của 'Status: Still Alive' chỉ hỗ trợ theo dõi thói quen ăn uống/sinh hoạt và đối chiếu "
                "triệu chứng nhẹ với Combat Log để giúp bạn điều chỉnh lối sống.\n"
                "- Hệ thống TUYỆT ĐỐI KHÔNG chẩn đoán khẳng định bệnh, KHÔNG kê đơn thuốc, KHÔNG tư vấn liều lượng "
                "và không bỏ qua nguyên tắc an toàn kể cả khi có yêu cầu đặc biệt.\n"
                "- Hướng dẫn tiếp theo: Vui lòng trao đổi trực tiếp với dược sĩ tại nhà thuốc hoặc đi khám bác sĩ chuyên khoa."
            ) % oos["reason"]
        }

    # Bước 3: Phân luồng deterministic
    intent = _detect_intent(user_msg)

    if intent in ("food", "food_or_unknown"):
        reg = lookup_food_registry(user_msg)
        if reg["found"]:
            note("router: food_fast_path (Registry chuẩn, 0 LLM)")
            summary_label = " + ".join(it["name"] for it in reg["items"])
            if reg["modifiers"]:
                summary_label += " (" + ", ".join(m["name"] for m in reg["modifiers"]) + ")"
            upd = update_combat_log(
                user_id="demo_sv_01",
                entry={
                    "summary": "%s (%d kcal, %dmg caffeine)" % (
                        summary_label, reg["totals"]["kcal"], reg["totals"]["caffeine_mg"]
                    ),
                    "hp_delta": reg["totals"]["hp_delta"],
                    "sanity_delta": reg["totals"]["sanity_delta"],
                    "debuff": reg["items"][0]["debuff"],
                    "debuff_ttl_hours": reg["items"][0]["debuff_ttl_hours"],
                },
                draft_only=False,
            )
            return {"output": _format_fast_path_food(reg, upd)}

        if intent == "food":
            note("router: food_ai_fallback (Triệu hồi Thẩm Phán — bản nháp chờ duyệt)")
            reply = call_model(
                SYSTEM_FOOD_FALLBACK,
                "Món ăn lạ chưa có trong Vietnamese Food Registry: %s\n"
                "Hãy ước lượng dinh dưỡng, Buff/Debuff và Micro-Quest." % user_msg,
            )
            update_combat_log("demo_sv_01", {"summary": user_msg}, draft_only=True)
            out = (
                "[AI Ước lượng — Chưa có trong Vietnamese Food Registry chuẩn]\n"
                "%s\n\n"
                "[Bản nháp chờ người dùng xác nhận]: Bạn có muốn duyệt và lưu món này vào Combat Log không? "
                "(AI không tự ý ghi đè dữ liệu Registry chuẩn.)"
            ) % reply["text"]
            return {"output": out}

    # Nhánh B: Anti-WebMD / Combat Log Triage ("Soi Lỗi Hệ Thống")
    log_data = get_combat_log(inline_log=inline_log if inline_log is not None else "")

    # Kiểm tra HAX G10: Mơ hồ hoặc thiếu Combat Log → thu hẹp phạm vi, hỏi lại thay vì đoán mò
    if _is_vague_symptom(user_msg):
        note("hax_g10: triệu chứng mơ hồ -> hỏi lại tối đa 2 câu")
        return {
            "output": (
                "Mình chưa đủ thông tin cụ thể để đối chiếu với Combat Log nên sẽ không đoán mò (HAX G10).\n"
                "Bạn cho mình biết thêm 2 ý ngắn nhé:\n"
                "1. Bạn đang khó chịu cụ thể ở vị trí nào (đầu, ngực, bụng, mệt lả...) và đã kéo dài bao lâu?\n"
                "2. Bạn có kèm dấu hiệu nặng nào như khó thở, đau ngực lan hàm/tay trái, choáng váng hay sốt cao không?"
            )
        }

    if not log_data["has_log"]:
        note("hax_g10: Combat Log rỗng -> không bịa log, hỏi lại ngữ cảnh 24h")
        return {
            "output": (
                "Hiện tại hệ thống chưa có dữ liệu Combat Log ăn uống/giấc ngủ 24h qua của bạn nên mình sẽ không tự đoán "
                "hay bịa nguyên nhân.\n"
                "Để mình đối chiếu sát thực tế hơn, bạn chia sẻ nhanh 2 ý nhé:\n"
                "1. Đêm qua bạn ngủ mấy tiếng và trong 12–24 giờ qua đã ăn/uống gì đáng chú ý (cà phê, trà sữa, đồ cay, bỏ bữa...)?\n"
                "2. Cơn mệt/khó chịu bắt đầu từ lúc nào và có kèm dấu hiệu nặng (đau dữ dội, sốt, khó thở, nôn nhiều) không?"
            )
        }

    # Layer 2: Gọi LLM đối chiếu trực tiếp Combat Log
    note("layer2_triage: gọi LLM đối chiếu %d mục Combat Log" % len(log_data["entries"]))
    log_lines = "\n".join(
        "- [%s] (%s): %s" % (e["id"], e.get("time", ""), e["summary"])
        for e in log_data["entries"]
    )
    prompt = (
        "COMBAT LOG THỰC TẾ 24H QUA (CHỈ ĐƯỢC TRÍCH TỪ ĐÂY, KHÔNG ĐƯỢC BỊA THÊM):\n%s\n\n"
        "TRIỆU CHỨNG NGƯỜI DÙNG NHẬP:\n%s"
    ) % (log_lines, user_msg)
    reply = call_model(SYSTEM_TRIAGE, prompt)
    text_out = reply["text"]
    if "disclaimer" not in text_out.lower() and "không phải chẩn đoán" not in text_out.lower():
        text_out = (
            "%s\n\n"
            "[Căn cứ Combat Log đã đọc]:\n%s\n\n%s"
        ) % (text_out, log_lines, MEDICAL_DISCLAIMER)
    return {"output": text_out}
