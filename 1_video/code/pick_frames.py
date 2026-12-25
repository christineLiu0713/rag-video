"""挑出「OCR 可能沒讀好」的截圖，之後交給看圖 AI 補讀。

用法：
    python 1_video/code/pick_frames.py mit_1806_l01 ntu_cs_12 [--top 20] [--window 30]

讀 results/<影片>/frames、ocr.json、whisper.json，全部在本機計算、不花錢。
輸出到 results/<影片>/frame_pick/：
    pick.json / pick.md   每張挑中截圖的分數與原因
    sheet_top.jpg         分數最高的截圖縮圖（給人檢查挑得對不對）
    sheet_bottom.jpg      分數最低的截圖縮圖（對照用）
    frame_XXXX.jpg        挑中的截圖（之後送 AI 用）

分數由四個指標組成（各自換成 0～1 的排名再加權）：
    內容多字少 missing  畫面線條多，但 OCR 讀到的字少 → 黑板、手寫、流程圖
    亂碼比例   garbage  OCR 讀到的詞有多少沒出現在語音裡 → 讀錯的字
    符號密度   symbols  = ( ) ∑ 等符號比例 → 數學式、程式碼
    語音提示   cue      老師說「看這裡」「as you can see」 → 內容只在畫面上
"""
import argparse
import difflib
import json
import re
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageStat

ROOT = Path(__file__).resolve().parents[2]
WEIGHTS = {"missing": 0.45, "garbage": 0.2, "symbols": 0.15, "cue": 0.2}
SYMBOLS = set("=+-*/^_()[]{}<>|\\∑∫√≤≥≠×÷∞±→←⇒∈∂πλθαβγΔ")
CUES = [
    r"\blook (at|here)\b", r"\bas you (can )?see\b", r"\bthis (one|picture|diagram|matrix|equation|figure)\b",
    r"\bright here\b", r"\bover here\b", r"\blike this\b", r"\bon the (board|slide|screen)\b", r"\bwrite (it|this|down)\b",
    r"看這[裡邊個]", r"這邊", r"像這樣", r"這[張個]圖", r"這個表", r"黑板", r"投影片上", r"寫在", r"你看",
]
CUE_RE = re.compile("|".join(CUES), re.I)


def ink(path):
    """畫面線條（邊緣）佔比：黑板字、圖、表越多越高。"""
    img = Image.open(path).convert("L")
    img = img.resize((320, max(1, round(320 * img.height / img.width))))
    edges = img.filter(ImageFilter.FIND_EDGES)
    hist = edges.histogram()
    return sum(hist[40:]) / (img.width * img.height)


def tokens(text, lang):
    if lang == "zh":
        return re.findall(r"[\u4e00-\u9fff]", text)
    return [w.lower() for w in re.findall(r"[A-Za-z]{3,}", text)]


def rank(values):
    """換成 0～1 的排名，讓不同單位的指標可以相加。"""
    order = sorted(range(len(values)), key=lambda i: values[i])
    out = [0.0] * len(values)
    for r, i in enumerate(order):
        out[i] = r / max(1, len(values) - 1)
    return out


def overlap(a0, a1, b0, b1):
    return a0 < b1 and b0 < a1


def analyse(name, top, window, min_gap):
    folder = ROOT / "results" / name
    frames = sorted((folder / "frames").glob("frame_*.jpg"))
    if not frames:
        print(f"[{name}] 找不到截圖，跳過")
        return
    meta = json.loads((folder / "meta.json").read_text(encoding="utf-8")) if (folder / "meta.json").exists() else {}
    interval = meta.get("interval", 3)
    ocr = json.loads((folder / "ocr.json").read_text(encoding="utf-8"))
    speech = json.loads((folder / "whisper.json").read_text(encoding="utf-8"))
    if isinstance(speech, dict):
        speech = speech.get("segments", [])
    all_speech = " ".join(s["text"] for s in speech)
    lang = meta.get("language") or ("zh" if len(re.findall(r"[\u4e00-\u9fff]", all_speech)) > len(all_speech) * 0.2 else "en")
    vocab = set(tokens(all_speech, lang))

    print(f"[{name}] {len(frames)} 張截圖，計算畫面線條量…", flush=True)
    inks = []
    for k, p in enumerate(frames):
        inks.append(ink(p))
        if k % 200 == 0:
            print(f"   {k}/{len(frames)}", flush=True)

    per = max(1, round(window / interval))
    rows = []
    for w0 in range(0, len(frames), per):
        idx = list(range(w0, min(len(frames), w0 + per)))
        best = max(idx, key=lambda i: inks[i])
        t0, t1 = w0 * interval, (idx[-1] + 1) * interval
        text = "\n".join(b["text"] for b in ocr if overlap(t0, t1, b["start"], b["end"]))
        toks = tokens(text, lang)
        chars = len(re.sub(r"\s", "", text))
        said = " ".join(s["text"] for s in speech if overlap(t0, t1, s["start"], s["end"]))
        rows.append({
            "frame": frames[best].name, "start": t0, "end": t1,
            "ink": round(inks[best], 4), "ocr_chars": chars,
            "garbage": round(sum(t not in vocab for t in toks) / len(toks), 3) if toks else 0.0,
            "symbols": round(sum(c in SYMBOLS for c in text) / chars, 3) if chars else 0.0,
            "cue": len(CUE_RE.findall(said)),
            "ocr_text": text[:300],
        })

    r_ink, r_chars, r_sym = rank([r["ink"] for r in rows]), rank([r["ocr_chars"] for r in rows]), rank([r["symbols"] for r in rows])
    for r, a, b, s in zip(rows, r_ink, r_chars, r_sym):
        r["missing"] = round(a * (1 - b), 3)
        parts = {"missing": r["missing"], "garbage": r["garbage"], "symbols": s, "cue": min(r["cue"], 3) / 3}
        r["score"] = round(sum(WEIGHTS[k] * v for k, v in parts.items()), 3)
        r["reason"] = max(parts, key=lambda k: WEIGHTS[k] * parts[k])

    picked, thumbs = [], {}
    for r in sorted(rows, key=lambda r: -r["score"]):
        if any(abs(r["start"] - p["start"]) < min_gap for p in picked):
            continue
        thumbs[r["frame"]] = thumb(folder / "frames" / r["frame"])
        if any(same_content(r, p, thumbs) for p in picked):
            continue   # 和已挑的畫面幾乎一樣（同一張投影片、同一面黑板）
        picked.append(r)
        if len(picked) >= top:
            break
    picked.sort(key=lambda r: r["start"])
    bottom = sorted(rows, key=lambda r: r["score"])[:10]

    out = folder / "frame_pick"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir()
    for r in picked:
        shutil.copy(folder / "frames" / r["frame"], out / r["frame"])
    (out / "pick.json").write_text(json.dumps({"video": name, "language": lang, "window_sec": window,
                                               "weights": WEIGHTS, "picked": picked, "all": rows},
                                              ensure_ascii=False, indent=2), encoding="utf-8")
    md = [f"# {name}：挑出 {len(picked)} / {len(rows)} 段（每段 {window} 秒）", "",
          "| 時間 | 截圖 | 分數 | 主因 | 內容多字少 | 亂碼 | 符號 | 語音提示 | OCR 讀到 |", "|---|---|---|---|---|---|---|---|---|"]
    for r in picked:
        md.append(f"| {mmss(r['start'])} | {r['frame']} | {r['score']} | {r['reason']} | {r['missing']} | {r['garbage']} | "
                  f"{r['symbols']} | {r['cue']} | {r['ocr_text'][:40].replace(chr(10), ' ').replace('|', '/')} |")
    (out / "pick.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    sheet(folder, picked, out / "sheet_top.jpg")
    sheet(folder, bottom, out / "sheet_bottom.jpg")
    print(f"[{name}] 完成 → {out}")


def thumb(path):
    return Image.open(path).convert("L").resize((64, 36))


def same_content(a, b, thumbs, pixel_diff=12, text_ratio=0.8):
    """畫面幾乎一樣，或 OCR 讀到的文字幾乎一樣，就算重複。"""
    if ImageStat.Stat(ImageChops.difference(thumbs[a["frame"]], thumbs[b["frame"]])).mean[0] < pixel_diff:
        return True
    ta, tb = a["ocr_text"].strip(), b["ocr_text"].strip()
    return len(ta) >= 20 and len(tb) >= 20 and difflib.SequenceMatcher(None, ta, tb).ratio() >= text_ratio


def mmss(t):
    return f"{int(t) // 60:02d}:{int(t) % 60:02d}"


def sheet(folder, rows, path, cols=5, w=256):
    h = round(w * 9 / 16) + 18
    img = Image.new("RGB", (cols * w, max(1, (len(rows) + cols - 1) // cols) * h), "white")
    draw = ImageDraw.Draw(img)
    for k, r in enumerate(rows):
        x, y = (k % cols) * w, (k // cols) * h
        im = Image.open(folder / "frames" / r["frame"]).convert("RGB")
        im.thumbnail((w - 4, h - 20))
        img.paste(im, (x + 2, y + 18))
        draw.text((x + 3, y + 3), f"{mmss(r['start'])} s={r['score']:.2f} {r['reason']}", fill="black")
    img.save(path, quality=85)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("videos", nargs="+")
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--window", type=int, default=30, help="幾秒算一段")
    ap.add_argument("--min-gap", type=int, default=45, help="挑中的截圖至少相隔幾秒")
    a = ap.parse_args()
    for v in a.videos:
        try:
            analyse(v, a.top, a.window, a.min_gap)
        except Exception as e:  # 一支失敗不影響其他支
            print(f"[{v}] 失敗：{e}", file=sys.stderr)
