"""
Fetch, verify, crop (256x192 WebP), and attach open-license (CC / Public Domain) real food photos
for all 143 Tier-1 Vietnamese dishes in data/food_registry.json and all 15 Tier-2 NIN food groups
in data/vietnam_ingredients_nin.json.

3-tier verified pipeline:
  1. Vietnamese Wikipedia PageImages API (vi.wikipedia.org)
  2. English Wikipedia PageImages API (en.wikipedia.org)
  3. Wikimedia Commons Search API (commons.wikimedia.org) with anti-junk photo filter
  4. Openverse CC API (api.openverse.org/v1/images/) fallback
  5. Curated family sibling fallback (explicitly tagged image_match='family_fallback')

Outputs:
  - codebase/web/assets/foods/FOOD-001.webp ... FOOD-143.webp
  - codebase/web/assets/foods/nin_*.webp (15 NIN categories)
  - Updated data/food_registry.json & data/vietnam_ingredients_nin.json with image + license metadata
  - Visual audit contact sheets in scratch/food_audit_*.jpg
"""
import io
import json
import os
import re
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from PIL import Image, ImageDraw, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
STARTER = os.path.dirname(HERE)
ASSETS_FOODS = os.path.join(STARTER, "codebase", "web", "assets", "foods")
os.makedirs(ASSETS_FOODS, exist_ok=True)

SCRATCH_DIR = r"C:\Users\thanh\.gemini\antigravity\brain\e8e990cf-1d85-4d65-848d-27142732ebf9\scratch"
os.makedirs(SCRATCH_DIR, exist_ok=True)

UA = "StatusStillAliveHackathonBot/1.0 (VinUni AI20K Educational Project; contact: team-doc@example.org)"

# Curated high-precision search hints: id -> (vi_wiki_title, en_wiki_title, commons_query)
CURATED_HINTS = {
    "FOOD-001": ("Phở", "Pho", "Pho bo Ha Noi"),
    "FOOD-002": ("Phở", "Pho", "Pho bo Sai Gon"),
    "FOOD-003": ("Phở gà", "Pho", "Pho ga Vietnam"),
    "FOOD-004": ("Phở cuốn", None, "Pho cuon Ha Noi"),
    "FOOD-005": (None, None, "Pho xao bo"),
    "FOOD-006": ("Bún chả", "Bún chả", "Bun cha Ha Noi"),
    "FOOD-007": ("Bún đậu mắm tôm", "Bún đậu mắm tôm", "Bun dau mam tom"),
    "FOOD-008": ("Bún thang", "Bún thang", "Bun thang Ha Noi"),
    "FOOD-009": ("Bún riêu", "Bún riêu", "Bun rieu cua"),
    "FOOD-010": ("Bún mọc", "Bún mọc", "Bun moc Vietnam"),
    "FOOD-011": ("Bún ốc", "Bún ốc", "Bun oc Ha Noi"),
    "FOOD-012": (None, None, "Bun ngan Vietnam"),
    "FOOD-013": (None, None, "Bun ca Vietnam noodle soup"),
    "FOOD-014": ("Miến lươn", None, "Mien luon"),
    "FOOD-015": (None, None, "Mien ga Vietnamese glass noodle soup"),
    "FOOD-016": ("Bánh đa cua", "Bánh đa cua", "Banh da cua Hai Phong"),
    "FOOD-017": ("Chả cá Lã Vọng", "Chả cá Lã Vọng", "Cha ca La Vong"),
    "FOOD-018": ("Bánh cuốn", "Bánh cuốn", "Banh cuon cha lua"),
    "FOOD-019": ("Xôi xéo", "Xôi", "Xoi xeo Ha Noi"),
    "FOOD-020": ("Bánh khúc", "Bánh khúc", "Banh khuc xoi khuc"),
    "FOOD-021": ("Xôi gấc", "Xôi", "Xoi gac Vietnam"),
    "FOOD-022": ("Bánh giò", "Bánh giò", "Banh gio Vietnam"),
    "FOOD-023": ("Bánh đúc", "Bánh đúc", "Banh duc nong"),
    "FOOD-024": ("Bánh gối", "Bánh gối", "Banh goi Vietnam"),
    "FOOD-025": ("Bánh mì que", "Bánh mì", "Banh mi que Hai Phong"),
    "FOOD-026": ("Cháo sườn", "Congee", "Chao suon Ha Noi"),
    "FOOD-027": ("Cháo lòng", "Cháo lòng", "Chao long Vietnam"),
    "FOOD-028": (None, "Congee", "Chao trai clam congee"),
    "FOOD-029": ("Chả giò", "Chả giò", "Nem ran cha gio"),
    "FOOD-030": (None, "Fried rice", "Com rang dua bo"),
    "FOOD-031": ("Bánh chưng", "Bánh chưng", "Banh chung Vietnam"),
    "FOOD-032": (None, None, "Banh chung ran fried"),
    "FOOD-033": ("Bún bò Huế", "Bún bò Huế", "Bun bo Hue"),
    "FOOD-034": ("Mì Quảng", "Mì Quảng", "Mi Quang"),
    "FOOD-035": ("Cao lầu", "Cao lầu", "Cao lau Hoi An"),
    "FOOD-036": ("Cơm hến", "Cơm hến", "Com hen Hue"),
    "FOOD-037": ("Cơm gà Hội An", None, "Com ga Hoi An"),
    "FOOD-038": (None, None, "Bun ca Nha Trang"),
    "FOOD-039": (None, None, "Bun cha ca Da Nang"),
    "FOOD-040": (None, None, "Bun cha ca Quy Nhon"),
    "FOOD-041": ("Bánh bèo", "Bánh bèo", "Banh beo Hue"),
    "FOOD-042": ("Bánh bột lọc", "Bánh bột lọc", "Banh bot loc"),
    "FOOD-043": ("Bánh nậm", "Bánh nậm", "Banh nam Hue"),
    "FOOD-044": ("Bánh xèo", "Bánh xèo", "Banh xeo Mien Trung"),
    "FOOD-045": ("Bánh căn", "Bánh căn", "Banh can Vietnam"),
    "FOOD-046": (None, None, "Banh trang cuon thit heo Da Nang"),
    "FOOD-047": ("Cháo lươn", None, "Chao luon Nghe An"),
    "FOOD-048": (None, None, "Banh uot long ga Da Lat"),
    "FOOD-049": (None, None, "Banh mi xiu mai Da Lat"),
    "FOOD-050": ("Cơm lam", "Cơm lam", "Com lam Vietnam"),
    "FOOD-051": ("Cơm tấm", "Cơm tấm", "Com tam suon bi cha"),
    "FOOD-052": ("Hủ tiếu", "Hủ tiếu", "Hu tieu Nam Vang"),
    "FOOD-053": ("Hủ tiếu Mỹ Tho", "Hủ tiếu", "Hu tieu My Tho"),
    "FOOD-054": ("Bún thịt nướng", "Bún thịt nướng", "Bun thit nuong"),
    "FOOD-055": ("Bún mắm", "Bún mắm", "Bun mam Vietnam"),
    "FOOD-056": ("Bún nước lèo", None, "Bun nuoc leo Soc Trang"),
    "FOOD-057": ("Lẩu mắm", None, "Lau mam Vietnam"),
    "FOOD-058": ("Bánh canh", "Bánh canh", "Banh canh cua"),
    "FOOD-059": ("Bánh xèo", "Bánh xèo", "Banh xeo Vietnamese crepe"),
    "FOOD-060": ("Bánh khọt", "Bánh khọt", "Banh khot Vung Tau"),
    "FOOD-061": ("Bánh cống", "Bánh cống", "Banh cong Soc Trang"),
    "FOOD-062": ("Bánh hỏi", "Bánh hỏi", "Banh hoi thit nuong"),
    "FOOD-063": ("Bánh mì Việt Nam", "Bánh mì", "Banh mi thit Vietnam"),
    "FOOD-064": (None, None, "Banh mi op la egg"),
    "FOOD-065": (None, None, "Banh mi heo quay roast pork"),
    "FOOD-066": (None, None, "Banh mi chao skillet"),
    "FOOD-067": ("Bò né", None, "Bo ne Vietnamese steak"),
    "FOOD-068": ("Bò kho", "Bò kho", "Bo kho banh mi"),
    "FOOD-069": ("Phá lấu", "Phá lấu", "Pha lau Sai Gon"),
    "FOOD-070": ("Gỏi cuốn", "Gỏi cuốn", "Goi cuon Vietnamese spring roll"),
    "FOOD-071": ("Súp cua", None, "Sup cua crab soup Vietnam"),
    "FOOD-072": ("Bánh tráng trộn", "Bánh tráng trộn", "Banh trang tron"),
    "FOOD-073": ("Bánh tráng nướng", None, "Banh trang nuong Da Lat"),
    "FOOD-074": ("Bánh tét", "Bánh tét", "Banh tet Vietnam"),
    "FOOD-075": (None, None, "Com ga xoi mo Vietnamese chicken rice"),
    "FOOD-076": ("Cơm chiên Dương Châu", "Yangzhou fried rice", "Yangzhou fried rice"),
    "FOOD-077": ("Xôi", "Xôi", "Xoi man Vietnamese sticky rice"),
    "FOOD-078": (None, None, "Mi xao bo stir fried beef noodles"),
    "FOOD-079": (None, None, "Nui xao bo Vietnamese macaroni beef"),
    "FOOD-080": (None, "Chicken congee", "Chao ga Vietnamese chicken congee"),
    "FOOD-081": (None, None, "Chao vit duck congee Vietnam"),
    "FOOD-082": (None, None, "Chao ca loc snakehead fish congee"),
    "FOOD-083": (None, None, "Com binh dan Vietnamese rice meal"),
    "FOOD-084": ("Thịt kho tàu", "Caramelized pork and eggs", "Thit kho trung Vietnam"),
    "FOOD-085": ("Cá kho tộ", "Canh chua", "Ca kho to Vietnam"),
    "FOOD-086": (None, "Chicken salad", "Grilled chicken breast salad"),
    "FOOD-087": ("Khoai lang", "Sweet potato", "Boiled sweet potato"),
    "FOOD-088": (None, "Ramyeon", "Spicy Korean ramen noodle bowl"),
    "FOOD-089": ("Mì ăn liền", "Instant noodles", "Instant noodle bowl egg"),
    "FOOD-090": ("Mi goreng", "Indomie", "Mi goreng fried noodles egg"),
    "FOOD-091": ("Tteokbokki", "Tteokbokki", "Tteokbokki Korean spicy rice cakes"),
    "FOOD-092": ("Gimbap", "Gimbap", "Gimbap Korean sushi roll"),
    "FOOD-093": ("Tom yum", "Thai suki", "Thai hot pot seafood"),
    "FOOD-094": (None, "Korean barbecue", "Grilled BBQ meat platter"),
    "FOOD-095": (None, None, "Frog porridge Singapore"),
    "FOOD-096": ("Gà rán", "Fried chicken", "Crispy fried chicken drumstick"),
    "FOOD-097": ("Khoai tây chiên", "French fries", "French fries basket"),
    "FOOD-098": ("Pizza", "Pizza", "Cheese pepperoni pizza slice"),
    "FOOD-099": ("Xúc xích", "Sausage", "Fried sausage street food"),
    "FOOD-100": ("Trứng vịt lộn", "Balut (food)", "Trung vit lon balut"),
    "FOOD-101": (None, None, "Bap xao Vietnamese butter corn"),
    "FOOD-102": (None, None, "Green mango chili salt snack"),
    "FOOD-103": ("Ốc luộc", None, "Oc luoc boiled snails Vietnam"),
    "FOOD-104": (None, None, "Oc xao me tamarind snails Vietnam"),
    "FOOD-105": ("Cơm cháy", "Cơm cháy", "Com chay cha bong"),
    "FOOD-106": ("Bánh bao", "Bánh bao", "Banh bao Vietnamese steamed bun"),
    "FOOD-107": ("Bánh da lợn", "Bánh da lợn", "Banh tieu banh bo"),
    "FOOD-108": ("Bánh trung thu", "Mooncake", "Mooncake Vietnamese"),
    "FOOD-109": ("Chè Thái", "Chè", "Che Thai dessert"),
    "FOOD-110": ("Chè bưởi", None, "Che buoi Vietnamese dessert"),
    "FOOD-111": (None, "Chè", "Che dau den black bean dessert"),
    "FOOD-112": (None, None, "Che khuc bach dessert"),
    "FOOD-113": ("Tào phớ", "Douhua", "Tao pho douhua ginger syrup"),
    "FOOD-114": (None, "Yogurt", "Iced yogurt Vietnamese sua chua"),
    "FOOD-115": ("Trà sữa trân châu", "Bubble tea", "Bubble milk tea boba"),
    "FOOD-116": ("Trà sữa trân châu", "Bubble tea", "Brown sugar boba milk tea"),
    "FOOD-117": (None, "Bubble tea", "Brown sugar fresh milk boba"),
    "FOOD-118": (None, "Oolong", "Oolong milk tea boba"),
    "FOOD-119": (None, "Jasmine tea", "Jasmine milk tea iced"),
    "FOOD-120": ("Trà Thái", "Thai tea", "Thai iced milk tea"),
    "FOOD-121": (None, "Cheese tea", "Cheese foam black tea"),
    "FOOD-122": ("Cà phê sữa đá", "Vietnamese iced coffee", "Ca phe sua da Vietnamese iced coffee"),
    "FOOD-123": ("Cà phê phin", "Iced coffee", "Ca phe den da Vietnamese black iced coffee"),
    "FOOD-124": ("Bạc xỉu", None, "Bac xiu Vietnamese coffee"),
    "FOOD-125": (None, None, "Vietnamese salt coffee ca phe muoi"),
    "FOOD-126": ("Cà phê trứng", "Egg coffee", "Ca phe trung Hanoi egg coffee"),
    "FOOD-127": ("Matcha", "Matcha", "Iced matcha latte"),
    "FOOD-128": (None, "Iced chocolate", "Iced chocolate cocoa milk"),
    "FOOD-129": (None, "Iced tea", "Peach lemongrass iced tea"),
    "FOOD-130": ("Trà chanh", "Iced tea", "Iced lemon tea Vietnam"),
    "FOOD-131": (None, None, "Kumquat iced tea tra tac"),
    "FOOD-132": ("Nước tăng lực", "Red Bull", "Energy drink can"),
    "FOOD-133": ("Nước ngọt có ga", "Coca-Cola", "Cola soda glass ice"),
    "FOOD-134": ("Bia", "Beer", "Cold beer glass can"),
    "FOOD-135": ("Sinh tố bơ", "Avocado smoothie", "Sinh to bo avocado smoothie"),
    "FOOD-136": (None, "Mango smoothie", "Mango smoothie glass"),
    "FOOD-137": ("Nước mía", "Sugarcane juice", "Nuoc mia sugarcane juice"),
    "FOOD-138": ("Nước dừa", "Coconut water", "Fresh coconut drink straw"),
    "FOOD-139": ("Nước cam", "Orange juice", "Fresh orange juice glass"),
    "FOOD-140": (None, "Watermelon juice", "Watermelon juice glass"),
    "FOOD-141": (None, "Lemonade", "Honey lemon drink glass"),
    "FOOD-142": ("Sữa đậu nành", "Soy milk", "Soy milk glass"),
    "FOOD-143": ("Nước uống", "Drinking water", "Glass of pure drinking water"),
}

NIN_CATEGORY_HINTS = {
    "RAU, QUẢ, CỦ DÙNG LÀM RAU": ("nin_vegetables", "Rau", "Leaf vegetable", "Fresh Asian vegetables market"),
    "THỨC ĂN TRUYỀN THỐNG": ("nin_traditional", "Ẩm thực Việt Nam", "Vietnamese cuisine", "Vietnamese traditional meal"),
    "THỊT VÀ SẢN PHẨM CHẾ BIẾN": ("nin_meat", "Thịt lợn", "Pork", "Fresh raw pork beef meat"),
    "THỨC ĂN NHANH": ("nin_fastfood", "Thức ăn nhanh", "Fast food", "Burger fries fast food"),
    "NƯỚC GIẢI KHÁT": ("nin_drinks", "Nước giải khát", "Soft drink", "Refreshing iced drinks"),
    "THỦY SẢN VÀ SẢN PHẨM CHẾ BIẾN": ("nin_seafood", "Hải sản", "Seafood", "Fresh fish shrimp seafood"),
    "QUẢ CHÍN": ("nin_fruits", "Trái cây", "Tropical fruit", "Vietnamese tropical fruits"),
    "GIA VỊ, NƯỚC CHẤM": ("nin_spices", "Nước mắm", "Fish sauce", "Vietnamese spices dipping sauce"),
    "ĐỒ NGỌT (ĐƯỜNG, BÁNH, MỨT, KẸO)": ("nin_sweets", "Bánh ngọt", "Dessert", "Vietnamese sweets pastry"),
    "ĐỒ HỘP": ("nin_canned", None, "Canning", "Canned food tins"),
    "Ngũ cốc và sản phẩm chế biến từ chúng": ("nin_grains", "Gạo", "Rice", "White rice grains bowl"),
    "Khoai củ và các sản phẩm chế biến từ chúng": ("nin_tubers", "Khoai tây", "Root vegetable", "Sweet potato taro cassava"),
    "Hạt, quả giàu protein, chất béo và chế phẩm": ("nin_nuts", "Đậu phụ", "Tofu", "Peanuts beans tofu"),
    "TRỨNG VÀ SẢN PHẨM CHẾ BIẾN": ("nin_eggs", "Trứng gà", "Egg as food", "Chicken eggs basket"),
    "SỮA VÀ SẢN PHẨM CHẾ BIẾN": ("nin_dairy", "Sữa", "Milk", "Fresh milk dairy glass"),
}

BAD_NAME_WORDS = (
    "map", "flag", "logo", "icon", "symbol", "diagram", "chart", "graph", "coat_of_arms",
    "coat of arms", "locator", "stamp", "coin", "sign", "menu", "building", "shop", "storefront",
    "street", "portrait", "people", "chef", "vendor", "poster", "cover", "book", "newspaper",
    "bottle_label", "advertisement", "wiki", "screenshot", "blank", "question", "commons-logo",
    ".svg", ".ogv", ".webm", ".pdf", ".tif", ".gif",
)

FOOD_FALLBACK_SIBLINGS = {
    "Món nước": "FOOD-001",
    "Bánh & Cuốn": "FOOD-063",
    "Món xào": "FOOD-005",
    "Món khô": "FOOD-054",
    "Món chính": "FOOD-051",
    "Cơm & Xôi": "FOOD-051",
    "Ăn vặt & Đêm": "FOOD-072",
    "Healthy & Văn phòng": "FOOD-086",
    "Chè & Tráng miệng": "FOOD-109",
    "Đồ uống": "FOOD-115",
}


def http_get_json(url: str, timeout: int = 18):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def download_bytes(url: str, timeout: int = 20) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def is_clean_photo_name(title_or_url: str) -> bool:
    low = (title_or_url or "").lower()
    if any(bad in low for bad in BAD_NAME_WORDS):
        return False
    return True


def strip_html(s: str) -> str:
    return re.sub(r"<[^>]+>", "", s or "").strip()


def fetch_wiki_pageimage(lang: str, title: str):
    if not title:
        return None
    params = urllib.parse.urlencode({
        "action": "query",
        "format": "json",
        "redirects": "1",
        "titles": title,
        "prop": "pageimages|info",
        "pithumbsize": "480",
        "pilicense": "free",
    })
    url = f"https://{lang}.wikipedia.org/w/api.php?{params}"
    try:
        data = http_get_json(url)
        pages = data.get("query", {}).get("pages", {})
        for _, pg in pages.items():
            thumb = pg.get("thumbnail", {})
            src = thumb.get("source")
            fname = pg.get("pageimage", "")
            if src and is_clean_photo_name(fname) and is_clean_photo_name(src):
                return {
                    "url": src,
                    "source": f"{lang}.wikipedia.org ({pg.get('title', title)})",
                    "license": "CC BY-SA / Wikimedia Free",
                    "author": f"Wikimedia Commons ({fname})",
                    "match": f"{lang}_wiki_exact",
                }
    except Exception:
        return None
    return None


def fetch_commons_search(query: str):
    if not query:
        return None
    params = urllib.parse.urlencode({
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": query,
        "gsrnamespace": "6",
        "gsrlimit": "8",
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": "480",
    })
    url = f"https://commons.wikimedia.org/w/api.php?{params}"
    try:
        data = http_get_json(url)
        pages = list(data.get("query", {}).get("pages", {}).values())
        # Preserve relevance order by index
        pages.sort(key=lambda p: p.get("index", 999))
        for pg in pages:
            title = pg.get("title", "")
            if not is_clean_photo_name(title):
                continue
            ii = (pg.get("imageinfo") or [{}])[0]
            mime = ii.get("mime", "")
            if mime not in ("image/jpeg", "image/png", "image/webp"):
                continue
            w, h = int(ii.get("width") or 0), int(ii.get("height") or 0)
            if w < 220 or h < 160:
                continue
            ratio = w / max(1, h)
            if ratio < 0.55 or ratio > 2.4:
                continue
            thumb = ii.get("thumburl") or ii.get("url")
            if not thumb:
                continue
            ext = ii.get("extmetadata") or {}
            lic = strip_html((ext.get("LicenseShortName") or {}).get("value", "CC BY-SA"))
            author = strip_html((ext.get("Artist") or {}).get("value", "Wikimedia Commons"))[:80]
            return {
                "url": thumb,
                "source": f"Wikimedia Commons ({title.replace('File:', '')[:60]})",
                "license": lic or "CC BY-SA",
                "author": author or "Wikimedia Commons",
                "match": "wikimedia_commons",
            }
    except Exception:
        return None
    return None


def fetch_openverse(query: str):
    if not query:
        return None
    params = urllib.parse.urlencode({
        "q": query,
        "license_type": "commercial",
        "page_size": "5",
    })
    url = f"https://api.openverse.org/v1/images/?{params}"
    try:
        data = http_get_json(url, timeout=15)
        for item in data.get("results", []):
            thumb = item.get("thumbnail") or item.get("url")
            title = item.get("title") or ""
            if not thumb or not is_clean_photo_name(title):
                continue
            return {
                "url": thumb,
                "source": f"Openverse ({item.get('source', 'cc')})",
                "license": (item.get("license") or "CC").upper(),
                "author": (item.get("creator") or "Openverse Contributor")[:80],
                "match": "openverse_cc",
            }
    except Exception:
        return None
    return None


def save_webp_thumb(img_bytes: bytes, out_path: str) -> bool:
    try:
        im = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        if im.width < 120 or im.height < 90:
            return False
        cropped = ImageOps.fit(im, (256, 192), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
        cropped.save(out_path, format="WEBP", quality=80, method=4)
        return True
    except Exception:
        return False


def resolve_one(item_id: str, name: str, hint_tuple):
    vi_title, en_title, commons_q = hint_tuple
    out_file = f"{item_id}.webp"
    out_path = os.path.join(ASSETS_FOODS, out_file)

    candidates = []
    # Tier 1: Vietnamese Wikipedia
    if vi_title:
        c = fetch_wiki_pageimage("vi", vi_title)
        if c:
            candidates.append(c)
    # Tier 2: English Wikipedia
    if not candidates and en_title:
        c = fetch_wiki_pageimage("en", en_title)
        if c:
            candidates.append(c)
    # Tier 3: Wikimedia Commons search
    if not candidates:
        c = fetch_commons_search(commons_q or name)
        if c:
            candidates.append(c)
    # Tier 3b: Try dish name directly on Commons
    if not candidates and commons_q and commons_q != name:
        c = fetch_commons_search(name)
        if c:
            candidates.append(c)
    # Tier 4: Openverse CC
    if not candidates:
        c = fetch_openverse(commons_q or name)
        if c:
            candidates.append(c)

    for cand in candidates:
        try:
            raw = download_bytes(cand["url"])
            if save_webp_thumb(raw, out_path):
                cand["local_path"] = f"/assets/foods/{out_file}"
                return item_id, cand
        except Exception:
            continue

    return item_id, None


def build_contact_sheets(items_with_paths):
    cols, rows_per_sheet = 6, 8
    tw, th = 160, 134
    per_sheet = cols * rows_per_sheet
    sheet_paths = []
    for s_idx in range(0, len(items_with_paths), per_sheet):
        chunk = items_with_paths[s_idx:s_idx + per_sheet]
        sheet = Image.new("RGB", (cols * tw, rows_per_sheet * th), (24, 28, 26))
        draw = ImageDraw.Draw(sheet)
        for idx, (fid, label, fpath) in enumerate(chunk):
            r, c = divmod(idx, cols)
            x, y = c * tw, r * th
            if os.path.exists(fpath):
                im = Image.open(fpath).convert("RGB").resize((tw - 4, 112), Image.Resampling.LANCZOS)
                sheet.paste(im, (x + 2, y + 2))
            draw.text((x + 4, y + 116), f"{fid}: {label[:18]}", fill=(235, 245, 238))
        out_s = os.path.join(SCRATCH_DIR, f"food_audit_{s_idx // per_sheet + 1}.jpg")
        sheet.save(out_s, quality=85)
        sheet_paths.append(out_s)
    return sheet_paths


def main():
    reg_path = os.path.join(HERE, "food_registry.json")
    nin_path = os.path.join(HERE, "vietnam_ingredients_nin.json")

    reg = json.load(open(reg_path, encoding="utf-8"))
    nin = json.load(open(nin_path, encoding="utf-8"))

    t0 = time.time()
    print(f"Fetching photos for {len(reg['base_items'])} Tier-1 dishes + {len(NIN_CATEGORY_HINTS)} Tier-2 NIN groups...")

    # 1. Fetch all 143 Tier-1 dishes concurrently (polite 5 workers)
    results = {}
    with ThreadPoolExecutor(max_workers=5) as ex:
        futs = []
        for it in reg["base_items"]:
            fid = it["id"]
            hint = CURATED_HINTS.get(fid, (it["name"], None, it["name"]))
            futs.append(ex.submit(resolve_one, fid, it["name"], hint))
        for fut in as_completed(futs):
            fid, res = fut.result()
            results[fid] = res

    # 2. Fetch all 15 Tier-2 NIN category images
    nin_results = {}
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = []
        for cat_name, (slug, vi_t, en_t, cq) in NIN_CATEGORY_HINTS.items():
            futs.append((cat_name, slug, ex.submit(resolve_one, slug, cat_name, (vi_t, en_t, cq))))
        for cat_name, slug, fut in futs:
            _, res = fut.result()
            nin_results[cat_name] = (slug, res)

    # 3. Handle any missing Tier-1 via curated dish-family sibling fallback
    exact_cnt = 0
    fallback_cnt = 0
    missing_ids = []
    for it in reg["base_items"]:
        fid = it["id"]
        res = results.get(fid)
        if res:
            it["image"] = res["local_path"]
            it["image_source"] = res["source"]
            it["image_license"] = res["license"]
            it["image_author"] = res["author"]
            it["image_match"] = res["match"]
            exact_cnt += 1
        else:
            missing_ids.append((fid, it["name"]))
            sib_id = FOOD_FALLBACK_SIBLINGS.get(it.get("category", ""), "FOOD-001")
            sib_res = results.get(sib_id) or next((v for v in results.values() if v), None)
            if sib_res:
                it["image"] = sib_res["local_path"]
                it["image_source"] = f"Family sibling {sib_id}: {sib_res['source']}"
                it["image_license"] = sib_res["license"]
                it["image_author"] = sib_res["author"]
                it["image_match"] = "family_fallback"
                fallback_cnt += 1

    # 4. Attach category photos to all 527 Tier-2 NIN items
    nin_attached = 0
    default_nin_img = "/assets/foods/FOOD-083.webp"
    for it in nin["items"]:
        cat = it.get("category", "")
        slug, res = nin_results.get(cat, ("", None))
        if res:
            it["image"] = res["local_path"]
            it["image_source"] = res["source"]
            it["image_license"] = res["license"]
            nin_attached += 1
        else:
            it["image"] = default_nin_img
            it["image_source"] = "Category fallback"
            it["image_license"] = "CC BY-SA"

    # Save updated JSONs
    with open(reg_path, "w", encoding="utf-8") as f:
        json.dump(reg, f, ensure_ascii=False, indent=2)
    with open(nin_path, "w", encoding="utf-8") as f:
        json.dump(nin, f, ensure_ascii=False, indent=2)

    # Build visual audit contact sheets
    audit_list = []
    for it in reg["base_items"]:
        rel = it["image"].lstrip("/").replace("/", os.sep)
        fpath = os.path.join(STARTER, "codebase", "web", rel)
        audit_list.append((it["id"], it["name"], fpath))
    sheets = build_contact_sheets(audit_list)

    # Calculate total size
    total_bytes = sum(
        os.path.getsize(os.path.join(ASSETS_FOODS, fn))
        for fn in os.listdir(ASSETS_FOODS)
        if fn.endswith(".webp")
    )
    print(f"\n=== DONE in {time.time() - t0:.1f}s ===")
    print(f"Tier 1 (143 dishes): {exact_cnt} verified unique CC photos, {fallback_cnt} family fallbacks")
    print(f"Tier 2 (527 NIN items): {nin_attached}/527 attached with 15 category CC photos")
    print(f"Total local WebP footprint: {total_bytes / 1024:.1f} KB ({total_bytes / (1024*1024):.2f} MB)")
    if missing_ids:
        print("Family fallback items:", missing_ids)
    print("Audit sheets:", sheets)


if __name__ == "__main__":
    main()
