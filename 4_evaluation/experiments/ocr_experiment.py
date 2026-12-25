"""
OCR 改善實驗：保留程式碼符號／換行縮排、過濾讀不懂的畫面文字，並比較 OCR 模型。

對每支影片：
  1. 備份舊結果（ocr.json、chunks.jsonl、eval_summary.json → *_before.*）
  2. （選擇性）比較 OCR 模型：ocr_worker.py --compare，結果 results/<影片>/ocr_compare.md
  3. 用新規則重跑 OCR（沿用截圖，不重做語音辨識）
  4. 重新切片段、建資料庫、跑檢索評估
  5. 比較前後：符號數、程式碼行數、OCR 可讀度、檢索命中率
結果存在 results/ocr_experiment.md。

Usage（專案資料夾，用 venv 的 Python）:
    venv\\Scripts\\python.exe 4_evaluation\\experiments\\ocr_experiment.py
    venv\\Scripts\\python.exe 4_evaluation\\experiments\\ocr_experiment.py --only lecture2 --no-compare
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PY = sys.executable
OCR_PY = Path(sys.base_prefix) / "python.exe"          # OCR 用系統 Python（和 extract.py 一樣）
if not OCR_PY.exists():
    OCR_PY = Path(PY)

# (影片, 語言, 影片檔, 是否重跑 OCR)
VIDEOS = [
    ("lecture2", "en", "videos/lecture2.mp4", True),            # 程式碼投影片
    ("mit_prob_l01", "en", "videos/mit_prob_l01.mp4", True),    # 數學符號投影片
    ("mit_1806_l01", "en", "videos/mit_1806_l01.mp4", True),    # 黑板
    ("ntu_cs_12", "zh", "videos/ntu_cs_12_full.mp4", True),     # 教室錄影、英文投影片
    ("test_video", "en", "videos/test_video.mp4", False),       # 只重新切片段（套用可讀度過濾）
    ("ntu_zhuangzi_01", "zh", "videos/ntu_zhuangzi_01.mp4", False),
]
CODE_RE = re.compile(r"[=:()\[\]{}<>+*/≤≥≠×÷√∑∫]")


def run(cmd, env_out, log):
    env = {**os.environ, "RAG_OUT": str(env_out), "PYTHONIOENCODING": "utf-8"}
    print("   $", " ".join(str(c) for c in cmd), flush=True)
    r = subprocess.run([str(c) for c in cmd], cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
    if r.returncode != 0:
        print(f"   FAILED ({r.returncode}), see the log", flush=True)
    return r.returncode == 0


def ocr_stats(path):
    if not path.exists():
        return None
    blocks = json.load(open(path, encoding="utf-8"))
    text = "\n".join(b["text"] for b in blocks)
    lines = [l for b in blocks for l in b["text"].split("\n")]
    return {"blocks": len(blocks), "chars": len(text),
            "symbols": sum(c in "=()[]{}<>:;+-*/%≤≥≠×÷" for c in text),
            "code_lines": sum(1 for l in lines if CODE_RE.search(l)),
            "indented_lines": sum(1 for l in lines if l.startswith("  "))}


def summary(path):
    if not path.exists():
        return None
    data = json.load(open(path, encoding="utf-8"))["methods"]
    out = {}
    for name in ("vector", "hybrid (top10, w=1)", "vector→bm25"):
        m = data.get(name, {}).get("ALL")
        if m:
            out[name] = m
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--no-compare", action="store_true")
    ap.add_argument("--report-only", action="store_true", help="only refresh the report from saved files")
    args = ap.parse_args()
    if args.report_only:
        report = json.load(open(ROOT / "results" / "ocr_experiment.json", encoding="utf-8"))
        for name, r in report.items():
            res = ROOT / "results" / name
            r["search_after"] = summary(res / "eval_summary.json")
            r["ocr_after"] = ocr_stats(res / "ocr.json")
        json.dump(report, open(ROOT / "results" / "ocr_experiment.json", "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        write_md(report)
        return
    report = {}
    old = ROOT / "results" / "ocr_experiment.json"
    if args.only and old.exists():               # 只重跑幾支：保留其他影片的結果
        report = json.load(open(old, encoding="utf-8"))
    logs = ROOT / "results" / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    for name, lang, video, redo_ocr in VIDEOS:
        if args.only and name not in args.only.split(","):
            continue
        res = ROOT / "results" / name
        if not (res / "whisper.json").exists():
            print(f"skip {name}: no results")
            continue
        print(f"\n===== {name}", flush=True)
        for f in ("ocr.json", "chunks.jsonl", "eval_summary.json"):
            before = res / f.replace(".", "_before.", 1)
            if (res / f).exists() and not before.exists():
                shutil.copy(res / f, before)
        with open(logs / f"ocr_experiment_{name}.txt", "w", encoding="utf-8") as log:
            if redo_ocr and not args.no_compare:
                run([OCR_PY, "1_video/code/ocr_worker.py", "--compare", "8"], res, log)
            if redo_ocr:
                run([PY, "1_video/code/extract.py", video, "--ocr-only", "--lang", lang, "--out", str(res)], res, log)
            run([PY, "1_video/code/build_chunks.py", name], res, log)
            run([PY, "1_video/code/build_db.py"], res, log)
            run([PY, "4_evaluation/code/eval_search.py", f"4_evaluation/data/questions/{name}.json",
                 str(res / "chroma_db"), "--no-rerank"], res, log)
        q = json.load(open(res / "ocr_quality.json", encoding="utf-8")) if (res / "ocr_quality.json").exists() else {}
        report[name] = {"ocr_before": ocr_stats(res / "ocr_before.json"), "ocr_after": ocr_stats(res / "ocr.json"),
                        "ocr_quality": q.get("quality"), "dropped_blocks": len(q.get("dropped", [])),
                        "search_before": summary(res / "eval_summary_before.json"),
                        "search_after": summary(res / "eval_summary.json")}
        json.dump(report, open(ROOT / "results" / "ocr_experiment.json", "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
    run([PY, "1_video/code/build_library.py"], ROOT / "output", open(logs / "build_library.txt", "w", encoding="utf-8"))
    write_md(report)


def write_md(report):
    lines = ["# OCR 改善實驗", "", "## 畫面文字", "",
             "| 影片 | 符號數 前→後 | 程式碼／算式行 前→後 | 有縮排的行 前→後 | 可讀度 | 濾掉的畫面文字 |",
             "|---|---|---|---|---|---|"]
    for name, r in report.items():
        b, a = r["ocr_before"] or {}, r["ocr_after"] or {}
        q = "-" if r["ocr_quality"] is None else f"{r['ocr_quality']:.0%}"
        lines.append(f"| {name} | {b.get('symbols', '-')} → {a.get('symbols', '-')} | "
                     f"{b.get('code_lines', '-')} → {a.get('code_lines', '-')} | "
                     f"{b.get('indented_lines', '-')} → {a.get('indented_lines', '-')} | {q} | "
                     f"{r['dropped_blocks']} 段 |")
    lines += ["", "可讀度 = 畫面上的字有多少也出現在逐字稿裡（越高越可靠）。", "",
              "## 檢索（前 3 名命中率 / MRR）", "",
              "| 影片 | 向量 前→後 | 混合 前→後 | 向量→關鍵字（新） |", "|---|---|---|---|"]
    for name, r in report.items():
        b, a = r["search_before"] or {}, r["search_after"] or {}

        def cell(m, key):
            x = m.get(key)
            return "-" if not x else f"{x['hit3']:.0%} / {x['mrr']:.3f}"
        lines.append(f"| {name} | {cell(b, 'vector')} → {cell(a, 'vector')} | "
                     f"{cell(b, 'hybrid (top10, w=1)')} → {cell(a, 'hybrid (top10, w=1)')} | "
                     f"{cell(a, 'vector→bm25')} |")
    lines += ["", "OCR 模型比較：見各影片的 results/<影片>/ocr_compare.md"]
    (ROOT / "results" / "ocr_experiment.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
