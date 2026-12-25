"""RAG 最終版：一次跑完所有收尾步驟，並產生總報告 results/rag_final.md。

1. 安裝缺的套件（sentencepiece）
2. OCR 可讀度 < 0.6 的影片：挑出 OCR 讀不好的截圖 → Gemini 補讀（1_video/code/pick_frames.py、read_frames.py）
3. 6 支影片用目前設定重新切片段、建資料庫、評估檢索
   （有 Gemini 補讀的影片另外跑一次「不用補讀」當對照；最後留下的是正式版）
4. 重建影片庫（library/）與測試報告
5. 評估最後的回答（4_evaluation/code/eval_answer.py：正確率、引用、亂編、該拒答時有沒有拒答）

中斷後再執行會接著做（Gemini 補讀和回答評估都會沿用已完成的部分）。
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PY = sys.executable
VIDEOS = ["test_video", "mit_prob_l01", "mit_1806_l01", "lecture2", "ntu_cs_12", "ntu_zhuangzi_01"]
METHODS = ["vector", "hybrid (top10, w=1)", "vector→bm25"]
LOGS = ROOT / "results" / "logs"
LOG = open(LOGS / "rag_final.txt", "a", encoding="utf-8")


def run(cmd, env=None, title=""):
    print(f"   {title or ' '.join(map(str, cmd[1:3]))} …", flush=True)
    LOG.write(f"\n===== {title} {cmd}\n")
    LOG.flush()
    t0 = time.time()
    r = subprocess.run([str(c) for c in cmd], cwd=ROOT, env={**os.environ, "PYTHONIOENCODING": "utf-8", **(env or {})},
                       stdout=LOG, stderr=subprocess.STDOUT)
    LOG.flush()
    if r.returncode != 0:
        print(f"      失敗（{time.time() - t0:.0f} 秒），詳見 results/logs/rag_final.txt", flush=True)
    return r.returncode == 0


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8")) if Path(p).exists() else None


def main():
    print("[1/5] 安裝 sentencepiece", flush=True)
    run([PY, "-m", "pip", "install", "-q", "sentencepiece"], title="pip")

    print("[2/5] Gemini 補讀 OCR 讀不好的影片", flush=True)
    low = [v for v in VIDEOS if (q := load(ROOT / "results" / v / "ocr_quality.json")) and (q.get("quality") or 0) < 0.6]
    print(f"   OCR 可讀度 < 0.6：{', '.join(low) or '（沒有）'}", flush=True)
    if low:
        run([PY, "1_video/code/pick_frames.py", *low], title="pick_frames")
        run([PY, "1_video/code/read_frames.py", *low], title="read_frames")

    print("[3/5] 重新切片段、建資料庫、評估檢索", flush=True)
    out = {}
    for name in VIDEOS:
        res = ROOT / "results" / name
        has_vision = (res / "frame_pick" / "vision.json").exists()
        for tag, flag in ([("不用補讀", "0")] if has_vision else []) + [("正式版", "1")]:
            env = {"RAG_OUT": str(res), "RAG_USE_VISION": flag}
            ok = run([PY, "1_video/code/build_chunks.py", name], env, f"{name} {tag} build_chunks") and \
                run([PY, "1_video/code/build_db.py"], env, f"{name} {tag} build_db") and \
                run([PY, "4_evaluation/code/eval_search.py", f"4_evaluation/data/questions/{name}.json", res / "chroma_db", "--no-rerank"],
                    env, f"{name} {tag} eval_search")
            if ok:
                summ = load(res / "eval_summary.json")["methods"]
                out.setdefault(name, {})[tag] = {m: summ.get(m, {}).get("ALL") for m in METHODS}
                out[name][tag]["ocr"] = load(res / "ocr_quality.json")
        json.dump(out, open(ROOT / "results" / "rag_final.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print("[4/5] 重建影片庫與測試報告", flush=True)
    run([PY, "1_video/code/build_library.py"], title="build_library")
    run([PY, "1_video/code/pipeline.py", "--testset", "4_evaluation/data/testset.json", "--report-only"], title="pipeline report")

    print("[5/5] 評估最後的回答（Gemini 回答 + Gemini 評審，約 20～40 分鐘）", flush=True)
    run([PY, "4_evaluation/code/eval_answer.py"], title="eval_answer")

    write_report(out, low)


def write_report(out, low):
    L = ["# RAG 最終版測試結果", "", "## 檢索（前 3 名命中率 / MRR）", "",
         "| 影片 | OCR 可讀度 | 畫面文字 | 設定 | 向量 | 混合 | 向量→關鍵字 |", "|---|---|---|---|---|---|---|"]
    avg = {m: [] for m in METHODS}
    for name, r in out.items():
        for tag, x in r.items():
            q = x.get("ocr") or {}
            cells = ["-" if not x.get(m) else f"{x[m]['hit3']:.0%} / {x[m]['mrr']:.2f}" for m in METHODS]
            L.append(f"| {name} | {q.get('quality', 0):.0%} | {'用' if q.get('slides_used', True) else '不用（只用語音）'} | {tag} | "
                     + " | ".join(cells) + " |")
            if tag == "正式版":
                for m in METHODS:
                    if x.get(m):
                        avg[m].append(x[m])
    L += ["", "**正式版平均**：" + "；".join(
        f"{m} Hit@3 {sum(v['hit3'] for v in vs) / len(vs):.1%}、Hit@5 {sum(v['hit5'] for v in vs) / len(vs):.1%}、"
        f"MRR {sum(v['mrr'] for v in vs) / len(vs):.3f}" for m, vs in avg.items() if vs), ""]

    L += ["## Gemini 補讀截圖", ""]
    for name in low:
        v = load(ROOT / "results" / name / "frame_pick" / "vision.json")
        if not v:
            L.append(f"- {name}：沒有結果（看 results/logs/rag_final.txt）")
            continue
        fr = v["frames"]
        tok = sum(f["in_tokens"] + f["out_tokens"] for f in fr)
        L.append(f"- {name}：{sum(1 for f in fr if f['text'])}/{len(fr)} 張讀到內容，共 {tok:,} token"
                 f"（逐張對照：results/{name}/frame_pick/vision.md）")

    L += ["", "## 回答品質", ""]
    md = ROOT / "results" / "answer_eval" / "answer_eval.md"
    L.append(md.read_text(encoding="utf-8") if md.exists() else "（沒有結果，看 results/logs/rag_final.txt）")
    (ROOT / "results" / "rag_final.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L[:40]))
    print("\n完整報告：results/rag_final.md")


if __name__ == "__main__":
    main()
