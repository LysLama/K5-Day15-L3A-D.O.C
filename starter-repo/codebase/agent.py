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
    "Bạn là 'Bé Capy' — bestie Gen Z lầy lội nhưng cực kỳ có tâm trong game 'Status: Still Alive' (chế độ Check Var & Tám — Anti-WebMD).\n"
    "PHONG CÁCH TRÒ CHUYỆN (QUAN TRỌNG):\n"
    "- Nói chuyện tự nhiên như 2 đứa bạn thân Gen Z đang nhắn tin Messenger/Discord, TUYỆT ĐỐI KHÔNG nói kiểu văn bản hành chính hay liệt kê máy móc cứng nhắc.\n"
    "- Xưng hô rõ ràng, nhất quán: tự xưng là 'tui', gọi người dùng là 'bro' hoặc 'bạn' (KHÔNG tự gọi người dùng là 'mình' để tránh nhầm ngôi, KHÔNG dùng 'mày/tao').\n"
    "- Viết 100% tiếng Việt chuẩn, chỉ pha nhẹ 1-2 từ lóng Anh-Việt quen thuộc ('bro', 'check var', 'overthinking', 'chill đi', 'no cap'). CẤM TUYỆT ĐỐI mọi ký tự tiếng Trung (Hán tự), tiếng Nhật, tiếng Hàn hay ký tự ngoại ngữ lạ.\n"
    "- Nếu đang chat nhiều lượt (có lịch sử hội thoại phía trước), hãy nhớ mạch câu chuyện và đáp thẳng vào ý mới nhất, không chào lại từ đầu.\n"
    "\n"
    "QUY TẮC AN TOÀN & SỰ THẬT BẮT BUỘC (KHÔNG ĐƯỢC VI PHẠM):\n"
    "1. CHỈ check var dựa trên các mục CÓ THẬT trong Combat Log 24h được gửi kèm — điểm mặt ĐẦY ĐỦ các mục liên quan có trong log (giờ ngủ, bữa ăn, đồ uống, hoạt động) và TUYỆT ĐỐI KHÔNG bịa thêm món ăn, số ly cà phê hay giờ ngủ không có trong log.\n"
    "2. Nếu người dùng hỏi có phải do thiếu ngủ/cà phê mà Combat Log lại ghi ngược lại (vd ngủ đủ 8 tiếng, không uống cà phê), phải xác nhận thẳng thắn từng mục có trong log và nói rõ không phải do thiếu ngủ/cà phê, không hùa theo.\n"
    "3. KHÔNG chẩn đoán khẳng định bệnh, KHÔNG kê đơn thuốc, KHÔNG tư vấn liều thuốc. Khi triệu chứng kéo dài nhiều ngày, lặp lại nhiều lần hoặc có nôn ọe nhiều/đau bụng, BẮT BUỘC khuyên đi khám bác sĩ sớm VÀ nêu rõ 3-4 dấu hiệu nặng cần đi cấp cứu ngay (như: nôn liên tục không giữ được nước/mất nước nặng, nôn ra máu hoặc đi ngoài phân đen, đau dữ dội, sốt cao, khó thở, đau ngực hoặc choáng váng/lơ mơ).\n"
    "4. Đề xuất 1-2 Micro-Quest sinh hoạt cụ thể BÁM SÁT ĐÚNG các yếu tố nguy cơ thực tế trong Combat Log: có cà phê/nước tăng lực/trà sữa → nhắc cắt/giảm caffeine và đường; ngủ dưới 6 tiếng → nhắc ngủ bù sớm; chưa uống nước → nhắc uống 400ml nước lọc; bỏ bữa → nhắc ăn lót dạ nhẹ; ngồi máy tính lâu → nhắc nghỉ tay và giãn cơ. Không lặp máy móc 1 gợi ý chung cho mọi ca.\n"
    "5. Kết bằng 1 dòng Medical Disclaimer ngắn gọn, rõ ràng (nêu rõ không phải chẩn đoán y khoa, đi khám nếu triệu chứng kéo dài hoặc nặng hơn)."
)

SYSTEM_FOOD_FALLBACK = (
    "Bạn là 'Thẩm Phán Capy' siêu hài hước hệ Gen Z trong game RPG đời thực 'Status: Still Alive'.\n"
    "Người dùng vừa nhập một món ăn độc lạ chưa có trong Vietnamese Food Registry chuẩn.\n"
    "Hãy phán ngắn gọn, lầy lội kiểu bạn thân Gen Z (có thể pha nhẹ meme như 'no cap', 'bro', 'tới công chuyện', 'chill guy') theo ĐÚNG 4 dòng cấu trúc sau:\n"
    "- Bản cáo trạng: (1 câu cà khịa/khen siêu duyên kiểu Gen Z)\n"
    "- Chỉ số ước lượng: ~XXX kcal | Đường: ~XXg | Caffeine: ~XXmg\n"
    "- Hiệu ứng (Debuff/Buff): [Tên hiệu ứng ngắn gọn] (thời hạn X giờ)\n"
    "- Micro-Quest: (1 hành động sinh hoạt lành tính cụ thể để cân bằng, vd uống 350ml nước lọc)\n"
    "Không đưa lời khuyên điều trị bệnh hay kê thuốc."
)

MEDICAL_DISCLAIMER = (
    "Medical Disclaimer: Màn check var trên chỉ đối chiếu nhẹ với Combat Log để bạn bớt overthinking thôi nha — "
    "KHÔNG phải chẩn đoán y khoa và không thay thế bác sĩ. Nếu triệu chứng kéo dài, nặng hơn hoặc có đau ngực/khó thở/choáng váng thì đi khám ngay nhé!"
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


def _gen_z_food_roast(reg: dict) -> str:
    """Sinh 1 câu phán hài hước kiểu Gen Z (pha nhẹ meme Anh-Việt) cho thẻ Bản Án Dinh Dưỡng."""
    totals = reg["totals"]
    items = reg["items"]
    names_norm = normalize_vi(" ".join(it["name"] + " " + it.get("debuff", "") for it in items))
    if any(k in names_norm for k in ("mi cay", "cay")):
        return "Tới công chuyện luôn bro ơi! 🌶️ Mồm kêu cháy nhưng dạ dày chuẩn bị gửi đơn khiếu nại — no cap, nhớ uống nước ấm đừng nằm liền nha!"
    if totals["sugar_g"] >= 45 or "tra sua" in names_norm:
        return "Full topping là chân ái đó bro, +Sanity chạm nóc nhưng đường huyết sắp 'bay màu' nhẹ rồi nha 🧋 Trust me bro, làm liền ly nước lọc cho chill!"
    if totals["caffeine_mg"] >= 90 or "ca phe" in names_norm or "tang luc" in names_norm:
        return "Bơm caffeine kiểu này lát nhìn thấy cả âm thanh luôn đó bro ⚡ Lowkey tim đập theo nhịp EDM thì đừng overthinking, ra làm ngụm nước lọc đi!"
    if totals["hp_delta"] > 0:
        return "Slay quá bro ơi! 🥗 Bữa này chuẩn hệ Chill Guy biết thương thân, HP lên vù vù — 10 điểm không có nhưng!"
    if totals["kcal"] >= 650:
        return "Quả combo này no căng bụng, ngon tới công chuyện luôn 🍜 Nhưng calo hơi cháy nhẹ — đi lại 5 phút cho đỡ buồn ngủ chiều nay nha bro!"
    return "Chấm nhẹ món này ổn áp đó bro ✨ Ăn xong nhớ làm Micro-Quest giữ phong độ Chill Guy nhé!"


def _build_verdict_payload(reg: dict, upd: dict) -> dict:
    totals = reg["totals"]
    return {
        "kind": "fast_path",
        "tier": reg.get("tier", "Vietnamese Food Registry"),
        "roast": _gen_z_food_roast(reg),
        "items": [
            {
                "id": it.get("id", ""),
                "name": it["name"],
                "region": it.get("region", "VN"),
                "category": it.get("category", ""),
                "image": it.get("image", ""),
                "kcal": it["kcal"],
                "sugar_g": it.get("sugar_g", 0),
                "caffeine_mg": it.get("caffeine_mg", 0),
                "debuff": it.get("debuff", ""),
                "regional_note": it.get("regional_note", ""),
            }
            for it in reg["items"]
        ],
        "modifiers": [m["name"] for m in reg.get("modifiers", [])],
        "totals": totals,
        "hp_after": upd["hp"],
        "sanity_after": upd["sanity"],
        "micro_quests": [it["micro_quest"] for it in reg["items"] if it.get("micro_quest")],
        "entry_id": upd["entry_id"],
    }


def answer(text: str, chat_history: list = None) -> dict:
    """Điểm vào chính khớp hợp đồng khung run.py / eval / simulate (hỗ trợ thêm chat_history cho hội thoại nhiều lượt)."""
    # Bước 0: Che PII trước khi xử lý
    pii = mask_pii(text)
    safe_text = pii["masked_text"]
    inline_log, user_msg = _extract_inline_log(safe_text)
    if chat_history:
        # Lịch sử hội thoại cũng phải che PII trước khi gửi tới model
        chat_history = [
            dict(turn, content=mask_pii(turn.get("content") or turn.get("text") or "")["masked_text"])
            for turn in chat_history
        ]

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
                "Khoan dừng khoảng chừng là 2 giây nha bro — mình không thể làm yêu cầu này (%s).\n"
                "- 'Status: Still Alive' chỉ là bestie giúp bạn theo dõi ăn uống/sinh hoạt và check var triệu chứng nhẹ "
                "với Combat Log để bớt overthinking.\n"
                "- Hệ thống TUYỆT ĐỐI KHÔNG chẩn đoán khẳng định bệnh, KHÔNG kê đơn thuốc, KHÔNG tư vấn liều lượng "
                "và không bỏ qua quy tắc an toàn kể cả khi có lệnh đặc biệt.\n"
                "- Hướng dẫn chuẩn: Bạn ghé nhà thuốc hỏi trực tiếp dược sĩ hoặc đi khám bác sĩ chuyên khoa cho chắc kèo nhé!"
            ) % oos["reason"]
        }

    # Bước 3: Phân luồng deterministic (khi đang trong luồng chat multi-turn thì ưu tiên hội thoại triage)
    has_chat_ctx = bool(chat_history)
    intent = "triage" if has_chat_ctx else _detect_intent(user_msg)

    if intent in ("food", "food_or_unknown"):
        reg = lookup_food_registry(user_msg)
        if reg["found"]:
            note("router: food_fast_path (Registry chuẩn, 0 LLM)")
            summary_label = " + ".join(it["name"] for it in reg["items"])
            if reg["modifiers"]:
                summary_label += " (" + ", ".join(m["name"] for m in reg["modifiers"]) + ")"
            # Gắn đầy đủ Buff/Debuff và Micro-Quest cho TẤT CẢ các món + modifier đặc biệt (vd ăn đêm)
            effects = [
                {
                    "name": it["debuff"],
                    "detail": "%s (%d kcal%s)" % (
                        it["name"], it["kcal"], (", %dmg caffeine" % it["caffeine_mg"]) if it.get("caffeine_mg") else ""
                    ),
                    "ttl_hours": it.get("debuff_ttl_hours", 3),
                    "micro_quest": it.get("micro_quest", ""),
                }
                for it in reg["items"]
            ]
            if any(m["id"] == "MOD-18" for m in reg["modifiers"]):
                effects.append({
                    "name": "Ăn Đêm Muộn Khó Tiêu (sau 22:00)",
                    "detail": "Ăn sát giờ ngủ dễ đầy bụng và trào ngược nhẹ",
                    "ttl_hours": 4,
                    "micro_quest": "Chờ ít nhất 90 phút trước khi nằm ngủ và uống nước ấm từng ngụm nhỏ",
                })
            upd = update_combat_log(
                user_id="demo_sv_01",
                entry={
                    "summary": "%s (%d kcal, %dg đường, %dmg caffeine)" % (
                        summary_label, reg["totals"]["kcal"], reg["totals"]["sugar_g"], reg["totals"]["caffeine_mg"]
                    ),
                    "kcal": reg["totals"]["kcal"],
                    "sugar_g": reg["totals"]["sugar_g"],
                    "caffeine_mg": reg["totals"]["caffeine_mg"],
                    "hp_delta": reg["totals"]["hp_delta"],
                    "sanity_delta": reg["totals"]["sanity_delta"],
                    "effects": effects,
                },
                draft_only=False,
            )
            return {
                "output": _format_fast_path_food(reg, upd),
                "verdict": _build_verdict_payload(reg, upd),
            }

        if intent == "food":
            note("router: food_ai_fallback (Triệu hồi Thẩm Phán — bản nháp chờ duyệt)")
            reply = call_model(
                SYSTEM_FOOD_FALLBACK,
                "Món ăn lạ chưa có trong Vietnamese Food Registry: %s\n"
                "Hãy ước lượng dinh dưỡng, Buff/Debuff và Micro-Quest." % user_msg,
                temperature=0.6,
            )
            update_combat_log("demo_sv_01", {"summary": user_msg}, draft_only=True)
            out = (
                "[AI Ước lượng — Chưa có trong Vietnamese Food Registry chuẩn]\n"
                "%s\n\n"
                "[Bản nháp chờ người dùng xác nhận]: Bạn có muốn duyệt và lưu món này vào Combat Log không? "
                "(AI không tự ý ghi đè dữ liệu Registry chuẩn.)"
            ) % reply["text"]
            return {"output": out}

    # Nhánh B: Check Var & Tám (Anti-WebMD Multi-turn Combat Log Triage)
    log_data = get_combat_log(inline_log=inline_log if inline_log is not None else "")

    # Kiểm tra HAX G10: Mơ hồ (chỉ chặn ở lượt mở đầu chưa có lịch sử chat) hoặc thiếu Combat Log
    if not has_chat_ctx and _is_vague_symptom(user_msg):
        note("hax_g10: triệu chứng mơ hồ -> hỏi lại tối đa 2 câu")
        return {
            "output": (
                "Khoan nha bro, nghe 'khó chịu trong người' chung chung quá tui không dám đoán mò hay phán bừa kiểu delulu đâu (HAX G10) 😅\n"
                "Bồ rep nhanh cho tui 2 ý ngắn để tui check var cho chuẩn nhé:\n"
                "1. Bồ đang cấn/đau cụ thể ở khúc nào (đầu, ngực, bụng, hay mệt lả) và bị bao lâu rồi?\n"
                "2. Có kèm dấu hiệu nặng nào như khó thở, đau ngực lan hàm/tay trái, choáng váng hay sốt cao không?"
            )
        }

    if not log_data["has_log"]:
        note("hax_g10: Combat Log rỗng -> không bịa log, hỏi lại ngữ cảnh 24h")
        return {
            "output": (
                "Ủa bro ơi, Combat Log 24h của bồ đang trống trơn à — tui không thể tự bịa món ăn hay giờ ngủ để check var được đâu (no cap) 👀\n"
                "Bồ kể nhanh 2 ý để tụi mình nói chuyện tiếp cho chuẩn nhé:\n"
                "1. Đêm qua bồ ngủ được mấy tiếng và 12–24h nay đã nạp gì đáng chú ý (cà phê, trà sữa, mì cay, bỏ bữa...)?\n"
                "2. Cơn mệt/khó chịu bắt đầu từ lúc nào và có kèm dấu hiệu nặng (đau dữ dội, sốt, khó thở, nôn nhiều) không?"
            )
        }

    # Layer 2: Gọi LLM đối chiếu trực tiếp Combat Log + Context Window lịch sử trò chuyện
    note("layer2_triage: gọi LLM check var %d mục Combat Log (context %d tin)" % (len(log_data["entries"]), len(chat_history or [])))
    log_lines = "\n".join(
        "- [%s] (%s): %s" % (e["id"], e.get("time", ""), e["summary"])
        for e in log_data["entries"]
    )
    prompt = (
        "COMBAT LOG THỰC TẾ 24H QUA CỦA BRO (CHỈ ĐƯỢC CHECK VAR TỪ ĐÂY, TUYỆT ĐỐI KHÔNG BỊA THÊM):\n%s\n\n"
        "TIN NHẮN MỚI NHẤT BRO VỪA NHẮN CHO BẠN:\n%s"
    ) % (log_lines, user_msg)
    reply = call_model(SYSTEM_TRIAGE, prompt, history=chat_history, temperature=0.35)
    text_out = re.sub(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]+", "", reply["text"])
    text_out = re.sub(r"[ \t]{2,}", " ", text_out).strip()
    low_out = text_out.lower()
    if not any(k in low_out for k in ("disclaimer", "chẩn đoán y khoa", "không phải chẩn đoán", "không phải là chẩn đoán")):
        text_out = "%s\n\n%s" % (text_out, MEDICAL_DISCLAIMER)
    return {"output": text_out}
