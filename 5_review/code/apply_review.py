"""把術語表套用到已經處理好的影片，不用重跑語音辨識。

    python 5_review/code/apply_review.py ntu_zhuangzi_01           # 更新一支
    python 5_review/code/apply_review.py ntu_zhuangzi_01 --course  # 同一門課的影片全部更新
    python 5_review/code/apply_review.py ntu_zhuangzi_01 --restore # 還原成沒有修正的逐字稿

步驟：原始逐字稿 whisper_raw.json → 修正 → whisper.json → 片段 → 向量資料庫 → 影片庫。
每次都從原始逐字稿重新修正，所以改術語表後再執行一次就會更新，不會越改越亂。
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(p) for p in ROOT.glob("*/code")]   # 各模組的程式可以互相 import

import terms as T  # noqa: E402

RESULTS = ROOT / "results"


def load(path, default=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def run(args, folder):
    env = {**os.environ, "RAG_OUT": str(folder), "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run([sys.executable, *args], cwd=ROOT, env=env, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode:
        raise RuntimeError(f"{args[0]} 失敗：\n{(r.stdout + r.stderr)[-800:]}")


def correct(video, restore=False):
    """重新修正一支影片的逐字稿。回傳 (有沒有改變, 修正紀錄)。"""
    folder = RESULTS / video
    settings = load(ROOT / "settings.json", {})
    raw, out = folder / "whisper_raw.json", folder / "whisper.json"
    if not raw.exists():                # 加入錯字修正之前處理的影片：現有的就是原始逐字稿
        shutil.copy(out, raw)
    segs = load(raw)
    lang = (load(folder / "meta.json", {}) or {}).get("language") or "en"
    changes = {}
    if not restore:
        path = T.glossary_path(video)
        ocr = [o.get("text", "") for o in load(folder / "ocr.json", [])]
        auto = T.terms_from_ocr(ocr, lang) if settings.get("auto_terms", True) else []
        c = T.Corrector(T.load_glossary(path), auto, lang, fuzzy_en=settings.get("asr_fuzzy_en", False),
                        rejected=T.load_rejected(path))
        segs = T.correct_segments(segs, c)
        changes = dict(c.changes.most_common())
        (folder / "corrections.json").write_text(json.dumps(
            {"glossary": path.relative_to(ROOT).as_posix() if path.exists() else None, "auto_terms": auto,
             "changes": changes}, ensure_ascii=False, indent=1), encoding="utf-8")
    changed = [s["text"] for s in segs] != [s["text"] for s in load(out)]
    if changed:
        out.write_text(json.dumps(segs, ensure_ascii=False, indent=1), encoding="utf-8")
    return changed, changes


def apply(video, course=False, restore=False):
    videos = [video]
    if course:
        cid = T.course_of(video)
        videos = [v for v in load(ROOT / "5_review" / "courses.json", {}).get(cid, {}).get("videos", [video])
                  if (RESULTS / v / "whisper.json").exists()]
    updated = []
    for v in videos:
        folder = RESULTS / v
        changed, changes = correct(v, restore)
        # 上次更新到一半失敗時，逐字稿比片段新，也要重建
        chunks = folder / "chunks.jsonl"
        stale = not chunks.exists() or chunks.stat().st_mtime < (folder / "whisper.json").stat().st_mtime \
            or (folder / "_rebuild").exists()
        if not changed and not stale:
            print(f"[{v}] 沒有需要更新的地方")
            continue
        (folder / "_rebuild").touch()
        print(f"[{v}] 修正 {sum(changes.values())} 處：" + "、".join(f"{k}({n})" for k, n in list(changes.items())[:12]), flush=True)
        run(["1_video/code/build_chunks.py", v], folder)
        run(["1_video/code/build_db.py"], folder)
        (folder / "_rebuild").unlink()
        updated.append(v)
        if (folder / "knowledge.json").exists():
            print(f"[{v}] 逐字稿改了，知識分層和題目要重新產生才會更新（3_quiz/run/run_quiz.bat）")
    if updated:
        run(["1_video/code/build_library.py"], ROOT / "output")
        print(f"完成：{'、'.join(updated)} 的逐字稿和搜尋資料都更新了")
    return updated


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--course", action="store_true")
    ap.add_argument("--restore", action="store_true")
    a = ap.parse_args()
    if not (RESULTS / a.video / "whisper.json").exists():
        sys.exit(f"找不到 {a.video} 的結果，請確認影片名稱")
    apply(a.video, a.course, a.restore)
