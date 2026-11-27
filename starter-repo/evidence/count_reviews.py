"""Script đếm lại tỷ lệ nhãn review công khai trong evidence/reviews_labeled.csv.

Cách chạy:
    python evidence/count_reviews.py

Định dạng evidence/reviews_labeled.csv:
    review_id,app,stars,date_viewed,quote_max_2_sentences,labels,source_url
(cột labels phân tách bằng dấu chấm phẩy, vd: NHAP_LIEU_PHIEN;THIEU_MON_VIET)
"""
import csv
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "reviews_labeled.csv")
KNOWN_LABELS = [
    "NHAP_LIEU_PHIEN",
    "THIEU_MON_VIET",
    "PAYWALL_CHAN",
    "LOI_KY_THUAT",
    "KHEN_KHAC",
]


def main() -> int:
    if not os.path.exists(CSV_PATH):
        print("Chưa có file %s. Tạo file CSV với tiêu đề:" % CSV_PATH)
        print("review_id,app,stars,date_viewed,quote_max_2_sentences,labels,source_url")
        return 1

    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if any((v or "").strip() for v in r.values())]

    total = len(rows)
    if total == 0:
        print("File %s chưa có dòng review nào." % CSV_PATH)
        return 0

    counts = Counter()
    for r in rows:
        raw_labels = [x.strip() for x in (r.get("labels") or "").split(";") if x.strip()]
        for lb in set(raw_labels):
            counts[lb] += 1

    print("Tổng số review hợp lệ (N): %d" % total)
    print("-" * 52)
    for lb in KNOWN_LABELS:
        c = counts.get(lb, 0)
        pct = 100.0 * c / total
        print("%-20s : %3d / %3d (%5.1f%%)" % (lb, c, total, pct))
    extra = sorted(set(counts.keys()) - set(KNOWN_LABELS))
    for lb in extra:
        c = counts[lb]
        print("%-20s : %3d / %3d (%5.1f%%) [nhãn ngoài danh sách]" % (lb, c, total, 100.0 * c / total))
    return 0


if __name__ == "__main__":
    sys.exit(main())
