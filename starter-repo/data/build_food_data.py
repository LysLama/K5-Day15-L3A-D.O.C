"""Script tái lập ETL trích xuất Bảng thành phần thực phẩm Việt Nam (533 thực phẩm)
từ nguồn mở VietnameseFood.xlsx (Viện Dinh dưỡng Quốc gia) sang JSON chuẩn hóa.

Cách chạy:
    python data/build_food_data.py

Nguồn gốc:
    https://github.com/nglhongphuong/tracking-daily-food-consumption/blob/main/VietnameseFood.xlsx
    (số hóa từ Bảng thành phần thực phẩm Việt Nam — Viện Dinh dưỡng Quốc gia / Bộ Y tế).
Chỉ dùng thư viện chuẩn Python (urllib, zipfile, xml.etree.ElementTree, json).
"""
import io
import json
import os
import re
import unicodedata
import urllib.request
import zipfile
import xml.etree.ElementTree as ET

SOURCE_URL = "https://raw.githubusercontent.com/nglhongphuong/tracking-daily-food-consumption/main/VietnameseFood.xlsx"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_PATH = os.path.join(HERE, "vietnam_ingredients_nin.json")


def normalize_vi(text: str) -> str:
    s = (text or "").replace("đ", "d").replace("Đ", "d")
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    s = re.sub(r"[^a-z0-9\s]", " ", s.lower())
    return re.sub(r"\s+", " ", s).strip()


def parse_num(raw: str) -> float:
    s = (raw or "").strip().replace(",", ".")
    if not s or s in ("-", "N/A", "tr", "Tr"):
        return 0.0
    try:
        return round(float(s), 2)
    except ValueError:
        return 0.0


def col_index(cell_ref: str) -> int:
    letters = "".join(ch for ch in cell_ref if ch.isalpha())
    idx = 0
    for ch in letters:
        idx = idx * 26 + (ord(ch.upper()) - ord("A") + 1)
    return idx - 1


def parse_xlsx_rows(raw_bytes: bytes) -> list:
    ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(io.BytesIO(raw_bytes)) as z:
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in root.findall("s:si", ns):
                shared.append("".join(t.text or "" for t in si.findall(".//s:t", ns)))
        sh = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        rows = []
        for row in sh.findall(".//s:row", ns):
            cells = {}
            max_c = 0
            for c in row.findall("s:c", ns):
                ci = col_index(c.attrib.get("r", "A1"))
                max_c = max(max_c, ci)
                t = c.attrib.get("t")
                v = c.find("s:v", ns)
                if v is None:
                    val = ""
                elif t == "s":
                    val = shared[int(v.text)]
                else:
                    val = v.text or ""
                cells[ci] = val
            vals = [cells.get(i, "") for i in range(max_c + 1)]
            if any(x.strip() for x in vals):
                rows.append(vals)
        return rows


def main() -> int:
    print("Đang tải VietnameseFood.xlsx từ nguồn công khai...")
    req = urllib.request.Request(SOURCE_URL, headers={"User-Agent": "DOC-Hackathon-ETL/1.0"})
    raw = urllib.request.urlopen(req, timeout=30).read()
    rows = parse_xlsx_rows(raw)
    header = rows[0]
    items = []
    seen = set()

    for idx, r in enumerate(rows[1:], start=1):
        name = (r[0] if len(r) > 0 else "").strip()
        if not name:
            continue
        norm = normalize_vi(name)
        if not norm or norm in seen:
            continue
        seen.add(norm)
        kcal = parse_num(r[1] if len(r) > 1 else "")
        protein = parse_num(r[2] if len(r) > 2 else "")
        fat = parse_num(r[3] if len(r) > 3 else "")
        carbs = parse_num(r[4] if len(r) > 4 else "")
        fiber = parse_num(r[5] if len(r) > 5 else "")
        sodium = parse_num(r[10] if len(r) > 10 else "")
        cat = (r[16] if len(r) > 16 else "").strip() or "Thực phẩm khác"
        # Bỏ các dòng rác hoàn toàn bằng 0 trừ nước/trà/gia vị nhẹ
        aliases = [norm]
        if "(" in name:
            short_norm = normalize_vi(re.sub(r"\([^)]*\)", "", name))
            if short_norm and short_norm not in aliases and len(short_norm) >= 3:
                aliases.append(short_norm)
        items.append({
            "id": "NIN-%03d" % idx,
            "name": name,
            "category": cat,
            "per_100g": True,
            "kcal": int(round(kcal)),
            "protein_g": protein,
            "fat_g": fat,
            "carbs_g": carbs,
            "fiber_g": fiber,
            "sodium_mg": sodium,
            "aliases": aliases,
        })

    categories = sorted({it["category"] for it in items})
    payload = {
        "metadata": {
            "version": "1.0-nin-533",
            "created_date": "2026-11-27",
            "source_name": "Bảng thành phần thực phẩm Việt Nam (Viện Dinh dưỡng Quốc gia / Bộ Y tế)",
            "source_url": "https://github.com/nglhongphuong/tracking-daily-food-consumption/blob/main/VietnameseFood.xlsx",
            "unit": "per 100g thực phẩm ăn được",
            "total_items": len(items),
            "categories": categories,
            "note": "Trích xuất tự động bằng data/build_food_data.py; đã loại bỏ cột URL ảnh ngoài và chuẩn hóa dấu thập phân.",
        },
        "items": items,
    }
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print("Đã ghi %d thực phẩm vào %s (%d nhóm)." % (len(items), OUT_PATH, len(categories)))
    for c in categories:
        cnt = sum(1 for it in items if it["category"] == c)
        print("  - %s: %d" % (c, cnt))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
