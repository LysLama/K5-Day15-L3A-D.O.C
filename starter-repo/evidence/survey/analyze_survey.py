"""Script thống kê tái lập kết quả khảo sát từ evidence/survey/results.csv.

Cách chạy:
    python evidence/survey/analyze_survey.py
"""
import csv
import os
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "results.csv")


def pct(x: int, n: int) -> str:
    return "%.1f%%" % (100.0 * x / n) if n else "0.0%"


def main() -> int:
    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    n = len(rows)
    print("Tổng số phản hồi hợp lệ (n): %d" % n)
    print("=" * 60)

    for col, title in [
        ("role", "Câu 1 — Đối tượng"),
        ("late_night_caffeine", "Câu 2 — Thức khuya / Caffeine (1 tuần qua)"),
        ("calorie_app_status", "Câu 3 — Dùng app tính calo"),
        ("first_action_symptom", "Câu 5 — Phản ứng đầu tiên khi khó chịu"),
        ("search_freq_1m", "Câu 6 — Số lần tự tra triệu chứng / tháng"),
        ("time_spent_last_search", "Câu 8 — Thời gian tra cứu & lo lắng lần gần nhất"),
    ]:
        print("\n" + title)
        c = Counter(r[col].strip() for r in rows)
        for k, v in c.most_common():
            print("  - %s: %d/%d (%s)" % (k, v, n, pct(v, n)))

    # Tỷ lệ bỏ cuộc trong nhóm đã từng thử app calo
    ever_tried = [r for r in rows if r["calorie_app_status"] != "Chưa từng dùng bao giờ"]
    dropped = [r for r in ever_tried if "đã bỏ" in r["calorie_app_status"]]
    print("\nTỷ lệ bỏ app calo (trong nhóm đã từng dùng): %d/%d (%s)" % (len(dropped), len(ever_tried), pct(len(dropped), len(ever_tried))))

    # Câu 4 — Multi-select rào cản app calo
    barriers = Counter()
    for r in rows:
        for b in [x.strip() for x in r["calorie_app_barriers"].split(";") if x.strip()]:
            barriers[b] += 1
    print("\nCâu 4 — Rào cản / Lý do bỏ app calo (chọn nhiều)")
    for k, v in barriers.most_common():
        print("  - %s: %d/%d (%s)" % (k, v, n, pct(v, n)))

    # Câu 7 — Multi-select cảm giác khi tra triệu chứng
    emos = Counter()
    for r in rows:
        for e in [x.strip() for x in r["search_emotion_result"].split(";") if x.strip()]:
            emos[e] += 1
    print("\nCâu 7 — Cảm giác / kết quả khi tra triệu chứng (chọn nhiều)")
    for k, v in emos.most_common():
        print("  - %s: %d/%d (%s)" % (k, v, n, pct(v, n)))

    # Thống kê gộp: ít nhất 1 lần tra trong 1 tháng qua
    searched = sum(1 for r in rows if not r["search_freq_1m"].startswith("0"))
    anxious_or_confused = sum(
        1 for r in rows
        if ("lo âu" in r["search_emotion_result"] or "bối rối" in r["search_emotion_result"])
    )
    willing = sum(1 for r in rows if r["interview_willing"].startswith("Có"))
    consented = sum(1 for r in rows if r["quote_consent"] == "Đồng ý")
    print("\nChỉ số tổng hợp chính:")
    print("  - Thức khuya/caffeine >= 3 ngày/tuần: %d/%d (%s)" % (
        sum(1 for r in rows if ("5–7" in r["late_night_caffeine"] or "3–4" in r["late_night_caffeine"])),
        n,
        pct(sum(1 for r in rows if ("5–7" in r["late_night_caffeine"] or "3–4" in r["late_night_caffeine"])), n),
    ))
    print("  - Tự tra triệu chứng >= 1 lần/tháng qua: %d/%d (%s)" % (searched, n, pct(searched, n)))
    print("  - Cảm thấy lo âu/hoảng loạn hoặc bối rối thiếu bối cảnh ăn/ngủ: %d/%d (%s)" % (anxious_or_confused, n, pct(anxious_or_confused, n)))
    print("  - Sẵn lòng phỏng vấn 10 phút: %d/%d (%s)" % (willing, n, pct(willing, n)))
    print("  - Đồng ý trích dẫn ẩn danh: %d/%d (%s)" % (consented, n, pct(consented, n)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
