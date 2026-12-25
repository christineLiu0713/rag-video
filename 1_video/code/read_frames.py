"""把 pick_frames.py 挑出的截圖交給 Gemini 看圖，補讀 OCR 讀不好的內容。

用法：
    python 1_video/code/read_frames.py mit_1806_l01 ntu_cs_12 [--model gemini-3.5-flash-lite]

需要先跑 1_video/code/pick_frames.py。金鑰和 answer.py 一樣：gemini_key.txt 或 GEMINI_API_KEY。
輸出 results/<影片>/frame_pick/vision.json、vision.md（每張圖讀到什麼、用了多少 token）。
已讀過的圖會跳過（可以中斷後重跑）。build_chunks.py 會自動把 vision.json 併進各段內容。
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(p) for p in ROOT.glob("*/code")]   # 各模組的程式可以互相 import

PROMPT = """這是課堂影片的一張截圖。請把畫面上的教學內容（黑板、投影片、程式碼、圖表）完整轉成文字：
- 數學式、矩陣用 LaTeX（例如 \\begin{bmatrix}2 & -1\\\\-1 & 2\\end{bmatrix}）
- 程式碼照原樣保留縮排，放在 ``` 裡
- 流程圖、示意圖用「A → B」寫出每個方塊和箭頭的關係
- 照畫面上的語言寫，不要翻譯、不要解釋、不要描述人物或教室
- 看不清楚的字寫 [?]
如果畫面上沒有教學內容，只回答 NONE。"""


def load_key():
    from rag import load_api_key
    return load_api_key()


def main():
    settings = json.loads((ROOT / "settings.json").read_text(encoding="utf-8"))
    ap = argparse.ArgumentParser()
    ap.add_argument("videos", nargs="+")
    ap.add_argument("--model", default=settings.get("vision_model", settings.get("gemini_model")))
    a = ap.parse_args()

    key = load_key()
    if not key:
        sys.exit("找不到 Gemini 金鑰：請在專案資料夾放 gemini_key.txt，或設定 GEMINI_API_KEY")
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=key)
    print(f"模型：{a.model}")

    for name in a.videos:
        folder = ROOT / "results" / name / "frame_pick"
        if not (folder / "pick.json").exists():
            print(f"[{name}] 沒有 frame_pick/pick.json，請先跑 1_video/code/pick_frames.py")
            continue
        picked = json.loads((folder / "pick.json").read_text(encoding="utf-8"))["picked"]
        out_path = folder / "vision.json"
        done = {}
        if out_path.exists():
            done = {r["frame"]: r for r in json.loads(out_path.read_text(encoding="utf-8"))["frames"] if r.get("text") is not None}
        results = []
        for k, r in enumerate(picked, 1):
            if r["frame"] in done:
                results.append(done[r["frame"]])
                continue
            img = (folder / r["frame"]).read_bytes()
            rec = {"frame": r["frame"], "start": r["start"], "end": r["end"], "ocr_text": r["ocr_text"],
                   "text": None, "in_tokens": 0, "out_tokens": 0}
            for attempt in range(4):
                try:
                    t0 = time.time()
                    resp = client.models.generate_content(
                        model=a.model,
                        contents=[types.Part.from_bytes(data=img, mime_type="image/jpeg"), PROMPT])
                    text = (resp.text or "").strip()
                    rec["text"] = "" if text.upper() == "NONE" else text
                    u = resp.usage_metadata
                    rec["in_tokens"] = getattr(u, "prompt_token_count", 0) or 0
                    rec["out_tokens"] = getattr(u, "candidates_token_count", 0) or 0
                    rec["seconds"] = round(time.time() - t0, 1)
                    break
                except Exception as e:
                    msg = str(e)
                    print(f"   {r['frame']} 失敗（第 {attempt + 1} 次）：{msg[:120]}")
                    if "429" in msg or "503" in msg or "RESOURCE_EXHAUSTED" in msg:
                        time.sleep(20 * (attempt + 1))
                    else:
                        break
            results.append(rec)
            print(f"[{name}] {k}/{len(picked)} {r['frame']}：{(rec['text'] or '（沒有內容或失敗）')[:60]!r}", flush=True)
            out_path.write_text(json.dumps({"video": name, "model": a.model, "frames": results}, ensure_ascii=False, indent=2),
                                encoding="utf-8")
        out_path.write_text(json.dumps({"video": name, "model": a.model, "frames": results}, ensure_ascii=False, indent=2),
                            encoding="utf-8")
        write_md(folder, name, a.model, results)


def write_md(folder, name, model, results):
    tin = sum(r["in_tokens"] for r in results)
    tout = sum(r["out_tokens"] for r in results)
    ok = [r for r in results if r["text"]]
    md = [f"# {name}：Gemini 補讀 {len(ok)} / {len(results)} 張截圖", "",
          f"模型 {model}；輸入 {tin:,} token、輸出 {tout:,} token、合計 {tin + tout:,} token", ""]
    for r in results:
        t = int(r["start"])
        md += [f"## {t // 60:02d}:{t % 60:02d}  {r['frame']}", "",
               "**OCR 原本讀到：**", "", "```", r["ocr_text"] or "（沒有）", "```", "",
               "**Gemini 讀到：**", "", r["text"] if r["text"] else "（沒有內容或失敗）", ""]
    (folder / "vision.md").write_text("\n".join(md), encoding="utf-8")
    print(f"[{name}] 完成：{len(ok)}/{len(results)} 張有內容，共 {tin + tout:,} token → {folder / 'vision.md'}")


if __name__ == "__main__":
    main()
