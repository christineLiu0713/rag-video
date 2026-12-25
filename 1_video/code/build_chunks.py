"""
Step 2: whisper.json + ocr.json -> chunks.jsonl

  1. Clean the speech text
  2. Group short sentences into chunks of about TARGET_SEC seconds (with overlap)
  3. Align each chunk with the slide text that is on screen at the same time
  4. Pick one screenshot per chunk and build the text used for vectors

Usage:
    python 1_video/code/build_chunks.py              # video name defaults to "video"
    python 1_video/code/build_chunks.py lecture1     # chunk ids become lecture1_001, ...

Input : output/whisper.json, output/ocr.json, output/frames/
Output: output/chunks.jsonl  (one JSON chunk per line)
"""
import os
import re
import sys
import json
from pathlib import Path

# ------------------------------------------------------------------
# Settings you can edit
# ------------------------------------------------------------------
DEFAULT_SETTINGS = {
    "target_sec": 45, "max_words": 180, "overlap": 1,
    "min_words": 2, "min_overlap_sec": 3,
    "slide_boundary_window_sec": 15,
    "min_chunk_sec": 20
}
settings_path = Path("settings.json")
if settings_path.exists():
    with open(settings_path, encoding="utf-8") as f:
        SETTINGS = {**DEFAULT_SETTINGS, **json.load(f)}
else:
    SETTINGS = DEFAULT_SETTINGS
TARGET_SEC = SETTINGS["target_sec"]
MAX_WORDS = SETTINGS["max_words"]
OVERLAP = SETTINGS["overlap"]
MIN_WORDS = SETTINGS["min_words"]
MIN_OVERLAP_SEC = SETTINGS["min_overlap_sec"]
# 換頁切點至少要離片段開頭這麼多秒才採用；鏡頭一直切換（畫面文字一直變）時，
# 才不會把影片切成好幾百個只有幾秒的碎片段
MIN_CHUNK_SEC = SETTINGS["min_chunk_sec"]
# ------------------------------------------------------------------

VIDEO_NAME = sys.argv[1] if len(sys.argv) > 1 else "video"
OUT = Path(os.environ.get("RAG_OUT", "output"))
FRAMES = OUT / "frames"


def load_interval():
    """Seconds between screenshots, saved by extract.py."""
    meta = OUT / "meta.json"
    if meta.exists():
        with open(meta, encoding="utf-8") as f:
            return json.load(f)["interval"]
    print("Warning: output/meta.json not found, assuming one screenshot every 5 seconds.")
    return 5


INTERVAL = load_interval()


def load_json(path):
    if not path.exists():
        sys.exit(f"File not found: {path}. Run extract.py first.")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ------------------------------------------------------------------
# 1. Clean
# ------------------------------------------------------------------
def clean_text(text):
    return re.sub(r"\s+", " ", text).strip()


def clean_ocr(text):
    """畫面文字：保留換行和行首縮排（程式碼的結構），其餘多餘空白合併。"""
    rows = []
    for row in text.split("\n"):
        indent = len(row) - len(row.lstrip(" "))
        body = re.sub(r"\s+", " ", row).strip()
        if body:
            rows.append(" " * indent + body)
    return "\n".join(rows)


# ------------------------------------------------------------------
# OCR 可讀度：畫面上的字有多少也出現在老師講的話裡
#   黑板、手寫、太小的投影片，OCR 常讀出 picturk、Na:lonal 這種碎字，
#   這些字幾乎不會出現在逐字稿裡；正常的投影片文字大多會被老師念到。
#   一段畫面文字的可讀度太低就不放進片段（不需要字典，也不用花錢）。
# ------------------------------------------------------------------
OCR_WORD_RE = re.compile(r"[A-Za-z]{3,}|[\u4e00-\u9fff]")
COMMON_EN = set("""the and for are but not you all any can had her was one our out has him his how its
let may new now old see two way who did get use with that this from they will what when your which their
there then than them these those into over also only more most some such each other about after before
where while would could should like just very""".split())


def ocr_quality(text, vocab):
    words = [w.lower() for w in OCR_WORD_RE.findall(text)]
    if not words:
        return None                  # 只有符號、數字（例如 x=1）：不判斷
    return sum(w in vocab or w in COMMON_EN for w in words) / len(words)


WORD_RE = re.compile(r"[A-Za-z0-9]+|[\u4e00-\u9fff]")


def count_words(text):
    """英文以單字計算；中文沒有空格，每個中文字算一個字。"""
    return len(WORD_RE.findall(text))


whisper = load_json(OUT / "whisper.json")
ocr = load_json(OUT / "ocr.json")

# Gemini 補讀的截圖內容（1_video/code/pick_frames.py + 1_video/code/read_frames.py 產生；沒有就略過）
vision = []
if os.environ.get("RAG_USE_VISION", "1" if SETTINGS.get("use_vision_text", True) else "0") == "1" and (OUT / "frame_pick" / "vision.json").exists():
    vision = [v for v in load_json(OUT / "frame_pick" / "vision.json")["frames"] if v.get("text")]
    print(f"Using {len(vision)} screenshots read by Gemini (frame_pick/vision.json)")

segments = []
for s in whisper:
    text = clean_text(s["text"])
    if count_words(text) >= MIN_WORDS:
        segments.append({"start": s["start"], "end": s["end"], "text": text})

# 中文影片：OCR 常輸出簡體字，轉成繁體（需要 opencc，沒裝就維持原樣）
LANG = json.load(open(OUT / "meta.json", encoding="utf-8")).get("language") \
    if (OUT / "meta.json").exists() else None
to_trad = lambda t: t  # noqa: E731
if LANG == "zh":
    try:
        from opencc import OpenCC
        to_trad = OpenCC("s2t").convert
    except Exception:
        print("Note: opencc not installed, slide text keeps simplified characters")

speech_vocab = {w.lower() for s in whisper for w in OCR_WORD_RE.findall(to_trad(s["text"]))}
# 環境變數可暫時覆蓋（給 4_evaluation/experiments/ocr_threshold_experiment.py 比較用）
MIN_QUALITY = float(os.environ.get("RAG_MIN_OCR_QUALITY", SETTINGS.get("min_ocr_quality", 0.3)))
VIDEO_MIN_QUALITY = float(os.environ.get("RAG_OCR_VIDEO_MIN_QUALITY", SETTINGS.get("ocr_video_min_quality", 0)))
ocr_blocks, dropped, scores = [], [], []
for b in ocr:
    text = to_trad(clean_ocr(b["text"]))
    if len(text) < 4:
        continue
    q = ocr_quality(text, speech_vocab)
    if q is not None:
        scores.append((q, len(text)))
    if q is not None and q < MIN_QUALITY:
        dropped.append({"start": b["start"], "quality": round(q, 2), "text": text[:120]})
        continue
    ocr_blocks.append({"start": b["start"], "end": b["end"], "text": text})
overall = sum(q * n for q, n in scores) / max(1, sum(n for _, n in scores)) if scores else None
# 整支影片的畫面文字都不可靠（例如黑板課）：只用語音，畫面文字不參與切片段和檢索
use_slides = not (overall is not None and overall < VIDEO_MIN_QUALITY)
if not use_slides:
    print(f"OCR quality {overall:.2f} < {VIDEO_MIN_QUALITY}: slide text not used for this video")
    ocr_blocks = []
with open(OUT / "ocr_quality.json", "w", encoding="utf-8") as f:
    json.dump({"quality": None if overall is None else round(overall, 3), "min_quality": MIN_QUALITY,
               "video_min_quality": VIDEO_MIN_QUALITY, "slides_used": use_slides,
               "blocks": len(ocr), "kept": len(ocr_blocks), "dropped": dropped}, f, ensure_ascii=False, indent=1)
print(f"OCR quality {overall if overall is None else round(overall, 2)} "
      f"(share of slide words also spoken); dropped {len(dropped)} unreadable blocks")

print(f"Speech sentences kept: {len(segments)} / {len(whisper)}")
print(f"Slide text blocks kept: {len(ocr_blocks)} / {len(ocr)}")
if not segments:
    sys.exit("No speech text found in whisper.json.")


# ------------------------------------------------------------------
# 2. Chunking: group sentences, never cut inside a sentence
# ------------------------------------------------------------------
def make_chunks(segs, slide_blocks):
    groups = []
    # OCR 區塊只會在換頁或內容明顯改變時新增，因此其起始時間是優先切塊點。
    slide_boundaries = [b["start"] for b in slide_blocks[1:]]
    used_boundaries = set()
    i = 0
    while i < len(segs):
        j = i
        split_at_slide = False
        words = 0
        while j < len(segs):
            words += count_words(segs[j]["text"])
            j += 1
            duration = segs[j - 1]["end"] - segs[i]["start"]
            if duration >= TARGET_SEC or words >= MAX_WORDS:
                break
        # 若這段語音涵蓋投影片/標題轉換，優先在轉換最近的句界切開；
        # 只有沒有轉換點時，才沿用固定秒數與字數上限。
        if j > i:
            chunk_start = segs[i]["start"]
            chunk_end = segs[j - 1]["end"]
            transitions = [t for t in slide_boundaries
                           if t not in used_boundaries
                           and chunk_start + MIN_CHUNK_SEC <= t <= chunk_end]
            if transitions:
                split_at_slide = True
                boundary = transitions[0]
                candidates = list(range(i + 1, j + 1))
                window = SETTINGS["slide_boundary_window_sec"]
                nearby = [k for k in candidates
                          if abs(segs[k - 1]["end"] - boundary) <= window]
                # 先在設定的搜尋範圍內找句界，沒有時仍選最近句界確保換頁能切開。
                j = min(nearby or candidates,
                        key=lambda k: abs(segs[k - 1]["end"] - boundary))
                used_boundaries.add(boundary)
        groups.append(segs[i:j])
        if j >= len(segs):
            break
        # 換頁邊界不做句子重疊，避免下一塊又帶入上一頁的內容。
        i = j if split_at_slide else max(j - OVERLAP, i + 1)
    return groups


# ------------------------------------------------------------------
# 3. Alignment: attach slide text by time overlap
# ------------------------------------------------------------------
def time_overlap(a_start, a_end, b_start, b_end):
    return min(a_end, b_end) - max(a_start, b_start)


def frame_path(t):
    """Screenshot closest to second t (or None if there are no screenshots)."""
    files = sorted(FRAMES.glob("frame_*.jpg"))
    if not files:
        return None
    index = min(max(round(t / INTERVAL), 0), len(files) - 1)
    return files[index].as_posix()


chunks = []
for n, group in enumerate(make_chunks(segments, ocr_blocks), start=1):
    start = group[0]["start"]
    end = group[-1]["end"]
    speech_text = " ".join(s["text"] for s in group)

    matches = []
    for b in ocr_blocks:
        ov = time_overlap(start, end, b["start"], b["end"])
        if ov >= MIN_OVERLAP_SEC:
            matches.append((ov, b))
    matches.sort(key=lambda m: m[1]["start"])  # in the order they appear

    slide_text = " ; ".join(dict.fromkeys(b["text"] for _, b in matches))

    if matches:
        # main slide = the one on screen the longest; use a screenshot from its middle
        _, main = max(matches, key=lambda m: m[0])
        t = (max(start, main["start"]) + min(end, main["end"])) / 2
    else:
        t = (start + end) / 2  # picture-only part: use the middle of the chunk

    vision_text = " ; ".join(v["text"] for v in vision if time_overlap(start, end, v["start"], v["end"]) > 0)

    combined = f"Speech: {speech_text}"
    if slide_text:
        combined = f"Slide: {slide_text}. " + combined
    if vision_text:
        combined = f"Screen: {vision_text}. " + combined

    chunks.append({
        "id": f"{VIDEO_NAME}_{n:03d}",
        "video": VIDEO_NAME,
        "start": round(start, 1),
        "end": round(end, 1),
        "speech_text": speech_text,
        "slide_text": slide_text,
        "vision_text": vision_text,
        "image": frame_path(t),
        "combined_text": combined,
    })

# ------------------------------------------------------------------
# 4. Save as JSONL (one chunk per line)
# ------------------------------------------------------------------
out_path = OUT / "chunks.jsonl"
with open(out_path, "w", encoding="utf-8") as f:
    for c in chunks:
        f.write(json.dumps(c, ensure_ascii=False) + "\n")

# A caption backup made by the old caption tool belongs to the OLD chunks: remove it,
# otherwise the old caption tool would restore the old chunks.
old_backup = OUT / "chunks_before_captions.jsonl"
if old_backup.exists():
    old_backup.unlink()
    print("Removed the old caption backup.")

print(f"\nCreated {len(chunks)} chunks -> {out_path}\n")
for c in chunks:
    words = count_words(c["speech_text"])
    print(f"{c['id']}  {c['start']:6.1f}s -> {c['end']:6.1f}s  {words:3d} words  "
          f"image={Path(c['image']).name if c['image'] else None}")
    print(f"    slide : {c['slide_text'][:80] or '(no slide text)'}")
    print(f"    speech: {c['speech_text'][:80]}...")
