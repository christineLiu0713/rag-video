"""
比較「畫面文字要過濾到什麼程度」對檢索的影響（不重做 OCR，只重新切片段、建資料庫、評估）。

設定：
    baseline       : 一段畫面文字的可讀度 < 0.3 就丟掉（目前預設）
    block0.5       : 可讀度 < 0.5 就丟掉（過濾更嚴）
    gate0.6        : 整支影片的可讀度 < 0.6 時完全不用畫面文字（只用語音）
最後一個跑 baseline，跑完資料庫會回到目前預設的狀態。
結果：results/ocr_threshold_experiment.md / .json
"""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PY = sys.executable
VIDEOS = ["test_video", "mit_prob_l01", "mit_1806_l01", "lecture2", "ntu_cs_12", "ntu_zhuangzi_01"]
VARIANTS = [("block0.5", "0.5", "0"), ("gate0.6", "0.3", "0.6"), ("baseline", "0.3", "0")]
METHODS = ["vector", "hybrid (top10, w=1)", "vector→bm25"]


def run(cmd, env, log):
    r = subprocess.run([str(c) for c in cmd], cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
    return r.returncode == 0


def main():
    out = {}
    logs = ROOT / "results" / "logs"
    with open(logs / "ocr_threshold_experiment.txt", "w", encoding="utf-8") as log:
        for tag, block, video_min in VARIANTS:
            for name in VIDEOS:
                res = ROOT / "results" / name
                env = {**os.environ, "RAG_OUT": str(res), "PYTHONIOENCODING": "utf-8",
                       "RAG_MIN_OCR_QUALITY": block, "RAG_OCR_VIDEO_MIN_QUALITY": video_min}
                print(f"[{tag}] {name}", flush=True)
                log.write(f"\n===== [{tag}] {name}\n")
                log.flush()
                ok = run([PY, "1_video/code/build_chunks.py", name], env, log) and run([PY, "1_video/code/build_db.py"], env, log) \
                    and run([PY, "4_evaluation/code/eval_search.py", f"4_evaluation/data/questions/{name}.json",
                             res / "chroma_db", "--no-rerank"], env, log)
                if not ok:
                    print("   failed, see results/logs/ocr_threshold_experiment.txt", flush=True)
                    continue
                summ = json.load(open(res / "eval_summary.json", encoding="utf-8"))["methods"]
                q = json.load(open(res / "ocr_quality.json", encoding="utf-8"))
                chunks = sum(1 for _ in open(res / "chunks.jsonl", encoding="utf-8"))
                out.setdefault(name, {})[tag] = {
                    "chunks": chunks, "slides_kept": q["kept"], "ocr_quality": q["quality"],
                    "slides_used": q.get("slides_used", True),
                    **{m: summ.get(m, {}).get("ALL") for m in METHODS}}
                json.dump(out, open(ROOT / "results" / "ocr_threshold_experiment.json", "w", encoding="utf-8"),
                          ensure_ascii=False, indent=1)
    write_md(out)


def write_md(out):
    lines = ["# 畫面文字過濾程度 vs 檢索", "",
             "每格：前 3 名命中率 / MRR（向量 ｜ 混合 ｜ 向量→關鍵字）", "",
             "| 影片 | 可讀度 | " + " | ".join(t for t, _, _ in VARIANTS) + " |",
             "|---|---|" + "---|" * len(VARIANTS)]
    avg = {t: {m: [] for m in METHODS} for t, _, _ in VARIANTS}
    for name, r in out.items():
        q = next(iter(r.values()))["ocr_quality"]
        cells = []
        for t, _, _ in VARIANTS:
            x = r.get(t)
            if not x:
                cells.append("-")
                continue
            parts = []
            for m in METHODS:
                v = x.get(m)
                parts.append("-" if not v else f"{v['hit3']:.0%}/{v['mrr']:.2f}")
                if v:
                    avg[t][m].append(v)
            cells.append(" ｜ ".join(parts) + f"（{x['chunks']} 段{'' if x['slides_used'] else '，只用語音'}）")
        lines.append(f"| {name} | {'-' if q is None else f'{q:.0%}'} | " + " | ".join(cells) + " |")
    lines += ["", "## 平均", "", "| 設定 | " + " | ".join(METHODS) + " |", "|---|" + "---|" * len(METHODS)]
    for t, _, _ in VARIANTS:
        row = []
        for m in METHODS:
            vs = avg[t][m]
            row.append("-" if not vs else f"Hit@3 {sum(v['hit3'] for v in vs) / len(vs):.1%}，"
                                          f"Hit@5 {sum(v['hit5'] for v in vs) / len(vs):.1%}，"
                                          f"MRR {sum(v['mrr'] for v in vs) / len(vs):.3f}")
        lines.append(f"| {t} | " + " | ".join(row) + " |")
    (ROOT / "results" / "ocr_threshold_experiment.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
