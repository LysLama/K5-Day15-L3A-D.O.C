"""Bộ máy Text-to-Voice (TTS) tiếng Việt có NHẤN NHÁ HÀI HƯỚC dùng Microsoft Edge Neural TTS ($0 API cost).

Nâng cấp Expressive Comedic Prosody Director (v2):
  - Microsoft Edge TTS v7 chặn thẻ SSML <prosody>/<break> tùy ý -> giải pháp chuẩn là tách câu theo mệnh đề
    và tổng hợp song song (asyncio.gather) từng vế với pitch / rate / volume biến thiên + ghép thẳng
    frame MP3 CBR 24kHz 48kbps (144 byte/frame = 24ms) kèm khoảng nghỉ nhịp hài (comedic beat pause).
  - Các kiểu nhấn nhá tự động:
      1. Hype / Cà khịa đỉnh điểm (!, "tới công chuyện", "bay màu", "slay", "chạm nóc"): tăng pitch +14Hz, volume +18%.
      2. Deadpan / Cú twist ("nhưng", "cho tới khi", "trust me bro", "no cap", "overthinking", "chill guy"):
         nghỉ lấy nhịp 240ms rồi hạ trầm pitch -11Hz, đọc chậm lại -12% tạo cú rơi hài hước!
      3. Câu hỏi trêu chọc (?): nâng giọng lém lỉnh +10Hz.
      4. Nhắn nhủ có tâm ("Lưu ý", "uống nước", "đi khám"): hạ ấm -5Hz, chậm nhẹ -4%.
  - BOSS ALERT (clinical_override=True): TẮT 100% nhấn nhá hài hước, đọc 1 mạch trầm tĩnh chuẩn y khoa 115.

Hoàn toàn độc lập với codebase/ai.py và codebase/tracing.py nên không ảnh hưởng eval/simulate.
"""
import asyncio
import hashlib
import re
from collections import OrderedDict

try:
    import edge_tts  # type: ignore
except Exception:
    edge_tts = None

VOICE_PRESETS = {
    "chibi": {
        "voice": "vi-VN-HoaiMyNeural",
        "base_pitch": 15,
        "base_rate": 10,
        "label": "🍊 Chibi Capy",
    },
    "bestie": {
        "voice": "vi-VN-HoaiMyNeural",
        "base_pitch": 4,
        "base_rate": 6,
        "label": "💅 Bestie Nữ",
    },
    "bro": {
        "voice": "vi-VN-NamMinhNeural",
        "base_pitch": 1,
        "base_rate": 8,
        "label": "😎 Bro Lầy",
    },
    "clinical": {
        "voice": "vi-VN-NamMinhNeural",
        "base_pitch": 0,
        "base_rate": 0,
        "label": "🚨 Cảnh báo Y khoa",
    },
}

# Frame MP3 im lặng hợp lệ đúng chuẩn CBR MPEG-2 Layer III 24kHz 48kbps mono của edge-tts (144 bytes = 24ms)
_SILENT_FRAME_24MS = b"\xff\xf3\x64\xc4" + (b"\x00" * 140)
_FRAME_SIZE = 144

_CACHE_MAX = 120
_MP3_CACHE: "OrderedDict[str, bytes]" = OrderedDict()

_EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001FAFF"
    "\U00002600-\U000027BF"
    "\U0001F1E0-\U0001F1FF"
    "\uFE0F\u200D"
    "]+",
    flags=re.UNICODE,
)

# Từ khóa kích hoạt kiểu nhấn nhá hài hước
_HYPE_KEYS = (
    "tới công chuyện", "bay màu", "chạm nóc", "slay", "10 điểm", "cấp độ 99",
    "edm", "chân ái", "hết cứu", "chấn động", "bốc khói", "siêu lầy", "alo bro",
    "yo bro", "ôi giời ơi", "mát ruột", "bình máu", "sập nguồn", "phép màu",
)
_DEADPAN_KEYS = (
    "nhưng", "cho tới khi", "trust me bro", "no cap", "chill guy", "chill đi",
    "đùa thôi", "lowkey", "delulu", "overthinking", "chưa tới lúc", "thôi nha",
    "không có thật", "gửi đơn khiếu nại", "bằng niềm tin", "khoan dừng",
)
_WARM_KEYS = (
    "lưu ý", "bác sĩ", "đi khám", "micro-quest", "cơ thể cảm ơn", "không thay thế",
)


def _fmt_hz(val: int) -> str:
    clamped = max(-35, min(40, int(val)))
    return ("%+dHz" % clamped)


def _fmt_pct(val: int) -> str:
    clamped = max(-30, min(40, int(val)))
    return ("%+d%%" % clamped)


def _make_silence(ms: int) -> bytes:
    if ms <= 0:
        return b""
    n_frames = max(1, int(round(ms / 24.0)))
    return _SILENT_FRAME_24MS * n_frames


def _trim_edge_padding(mp3_bytes: bytes) -> bytes:
    """Cắt bớt 2-3 frame trống thừa đầu/cuối mỗi mảnh MP3 để nhịp nối giữa các vế gọn gàng, không bị khựng."""
    if len(mp3_bytes) < _FRAME_SIZE * 10:
        return mp3_bytes
    total_frames = len(mp3_bytes) // _FRAME_SIZE
    # Cắt tối đa 2 frame đầu (~48ms) và 3 frame cuối (~72ms) nếu có năng lượng gần 0
    start_f = 0
    end_f = total_frames
    for f in range(min(3, total_frames // 4)):
        chunk = mp3_bytes[f * _FRAME_SIZE + 4:(f + 1) * _FRAME_SIZE]
        if sum(chunk) < 250:
            start_f = f + 1
        else:
            break
    for f in range(total_frames - 1, max(start_f + 4, total_frames - 5), -1):
        chunk = mp3_bytes[f * _FRAME_SIZE + 4:(f + 1) * _FRAME_SIZE]
        if sum(chunk) < 250:
            end_f = f
        else:
            break
    return mp3_bytes[start_f * _FRAME_SIZE:end_f * _FRAME_SIZE]


def clean_text_for_speech(text: str, max_chars: int = 440) -> str:
    """Làm sạch văn bản nhưng GIỮ LẠI dấu câu cảm xúc (! ? ... — ,) để bộ nhấn nhá phân tích nhịp điệu."""
    s = (text or "").strip()
    if not s:
        return ""
    parts = re.split(r"(?i)medical disclaimer\s*:", s, maxsplit=1)
    if len(parts) == 2 and len(parts[0].strip()) >= 30:
        s = parts[0].strip() + " Lưu ý: đây chỉ là check var sinh hoạt, không thay thế bác sĩ nha."

    s = _EMOJI_RE.sub(" ", s)
    s = re.sub(r"```.*?```", " ", s, flags=re.DOTALL)
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    s = re.sub(r"\[(?:CL|DB|BF|MQ)-\d+\]", "", s)
    s = re.sub(r"===+\s*\[[^\]]+\]\s*===+", "", s)
    s = re.sub(r"https?://\S+", "", s)

    repls = [
        (r"\bkcal\b", "ca lo"),
        (r"\b(\d+)\s*ml\b", r"\1 mi li lít"),
        (r"\b(\d+)\s*mg\b", r"\1 mi li gam"),
        (r"\b(\d+)\s*g\b", r"\1 gam"),
        (r"\b115\b", "một một năm"),
        (r"[•*_~`|#<>]+", " "),
        (r"\s*\n+\s*", ". "),
        (r"\s{2,}", " "),
    ]
    for pat, rep in repls:
        s = re.sub(pat, rep, s, flags=re.IGNORECASE)
    s = s.strip(" ,:;")

    if len(s) > max_chars:
        cut = s[:max_chars]
        last_p = max(cut.rfind("."), cut.rfind("!"), cut.rfind("?"))
        s = cut[:last_p + 1] if last_p > max_chars // 2 else (cut.rsplit(" ", 1)[0] + ".")
    return s.strip()


def plan_comedic_segments(clean_text: str, cfg: dict) -> list:
    """Tách văn bản thành 1–6 vế có nhấn nhá pitch/rate/volume & khoảng nghỉ nhịp hài tự nhiên."""
    # Tách theo câu (! ? . … ...) và các điểm ngoặt hài (—, ", nhưng ", ", cho tới khi ")
    raw_parts = re.split(
        r"(?<=[!?…\.])\s+|(?:\s*[—–]\s*)|(?:\.{3}\s*)|(?=\b(?:nhưng|cho tới khi|trust me bro|no cap)\b)",
        clean_text,
        flags=re.IGNORECASE,
    )
    clauses = [p.strip(" -–—") for p in raw_parts if p and len(p.strip(" .,!?;:-–—")) >= 2]
    if not clauses:
        clauses = [clean_text]

    # Gộp các mảnh quá ngắn (< 16 ký tự) vào mảnh trước/sau và giới hạn tối đa 6 mảnh để gọi song song siêu nhanh
    merged = []
    for cl in clauses:
        if merged and len(cl) < 16 and not cl.endswith(("!", "?")):
            merged[-1] = merged[-1].rstrip(".") + ", " + cl
        else:
            merged.append(cl)
    while len(merged) > 6:
        # Gộp cặp ngắn nhất liền kề
        best_i = min(range(len(merged) - 1), key=lambda i: len(merged[i]) + len(merged[i + 1]))
        merged[best_i] = merged[best_i] + " " + merged[best_i + 1]
        merged.pop(best_i + 1)

    bp = cfg["base_pitch"]
    br = cfg["base_rate"]
    plan = []

    for idx, cl in enumerate(merged):
        low = cl.lower()
        pause_before = 0
        pitch = bp
        rate = br
        vol = 0
        style = "setup"

        if any(k in low for k in _WARM_KEYS):
            style = "warm"
            pause_before = 220 if idx > 0 else 0
            pitch = bp - 6
            rate = br - 5
            vol = -2
        elif any(k in low for k in _DEADPAN_KEYS):
            # Cú rơi giọng deadpan hài hước sau khoảng nghỉ lấy nhịp!
            style = "deadpan"
            pause_before = 240 if idx > 0 else 0
            pitch = bp - 11
            rate = br - 12
            vol = 8
        elif any(k in low for k in _HYPE_KEYS) or cl.endswith("!"):
            # Nhấn cao trào phấn khích / cà khịa mạnh
            style = "hype"
            pause_before = 150 if idx > 0 else 0
            pitch = bp + 14
            rate = br + 7
            vol = 18
        elif cl.endswith("?"):
            # Nâng giọng lém lỉnh kiểu hỏi trêu
            style = "question"
            pause_before = 130 if idx > 0 else 0
            pitch = bp + 10
            rate = br + 5
            vol = 8
        else:
            # Luân phiên nhẹ nhàng giữa các câu thường để không bao giờ bị đều đều (monotone)
            pause_before = 140 if idx > 0 else 0
            pitch = bp + (5 if idx % 2 == 0 else -4)
            rate = br + (3 if idx % 2 == 0 else -4)
            vol = 4 if idx % 2 == 0 else 0

        plan.append({
            "text": cl,
            "voice": cfg["voice"],
            "pitch": _fmt_hz(pitch),
            "rate": _fmt_pct(rate),
            "volume": _fmt_pct(vol),
            "pause_before_ms": pause_before,
            "style": style,
        })
    return plan


async def _render_single_chunk(seg: dict) -> bytes:
    comm = edge_tts.Communicate(
        text=seg["text"],
        voice=seg["voice"],
        rate=seg["rate"],
        pitch=seg["pitch"],
        volume=seg["volume"],
    )
    chunks = []
    async for ch in comm.stream():
        if ch.get("type") == "audio":
            chunks.append(ch["data"])
    return b"".join(chunks)


async def _render_expressive_mp3(segments: list) -> bytes:
    if len(segments) == 1:
        return await _render_single_chunk(segments[0])

    # Tổng hợp tất cả các vế SONG SONG để độ trễ tổng vẫn chỉ ~2 giây!
    raw_list = await asyncio.gather(*(_render_single_chunk(seg) for seg in segments))
    out = bytearray()
    for seg, raw in zip(segments, raw_list):
        if not raw:
            continue
        if seg["pause_before_ms"] > 0 and out:
            out.extend(_make_silence(seg["pause_before_ms"]))
        out.extend(_trim_edge_padding(raw))
    return bytes(out)


def synthesize_mp3(text: str, preset: str = "chibi", clinical_override: bool = False) -> dict:
    """Tổng hợp audio MP3 bằng Edge Neural TTS có nhấn nhá hài hước (trừ chế độ clinical 115)."""
    if edge_tts is None:
        return {"ok": False, "error": "edge-tts chưa được cài đặt (pip install edge-tts)."}

    key_preset = "clinical" if clinical_override else (preset if preset in VOICE_PRESETS else "chibi")
    cfg = VOICE_PRESETS[key_preset]
    clean = clean_text_for_speech(text, max_chars=260 if key_preset == "clinical" else 440)
    if not clean:
        return {"ok": False, "error": "Nội dung đọc trống."}

    cache_key = hashlib.sha1(f"v2|{key_preset}|{clean}".encode("utf-8")).hexdigest()
    if cache_key in _MP3_CACHE:
        _MP3_CACHE.move_to_end(cache_key)
        return {"ok": True, "audio": _MP3_CACHE[cache_key], "preset": key_preset, "cached": True, "segments": 1}

    if key_preset == "clinical":
        # Chế độ y khoa 115: 1 mạch trầm tĩnh nghiêm túc, 0% nhấn nhá đùa cợt
        segments = [{
            "text": clean,
            "voice": cfg["voice"],
            "pitch": "+0Hz",
            "rate": "+0%",
            "volume": "+5%",
            "pause_before_ms": 0,
            "style": "clinical",
        }]
    else:
        segments = plan_comedic_segments(clean, cfg)

    try:
        audio_bytes = asyncio.run(_render_expressive_mp3(segments))
    except Exception as e:
        return {"ok": False, "error": "%s: %s" % (type(e).__name__, e)}

    if not audio_bytes:
        return {"ok": False, "error": "Edge TTS trả về âm thanh rỗng."}

    _MP3_CACHE[cache_key] = audio_bytes
    if len(_MP3_CACHE) > _CACHE_MAX:
        _MP3_CACHE.popitem(last=False)

    return {
        "ok": True,
        "audio": audio_bytes,
        "preset": key_preset,
        "cached": False,
        "segments": len(segments),
        "styles": [s["style"] for s in segments],
    }
