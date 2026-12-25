"""
錯字修正實驗：比較「原本」、「只做辨識後修正」、「提示術語（hotwords）」、「提示 + 修正」的語音辨識結果。

    英文影片（有官方字幕）：WER（字錯誤率）＋ 術語正確率（投影片上的術語，在官方字幕出現的地方有沒有辨識對）
    中文影片（沒有官方字幕）：術語表裡每個詞「正確寫法 / 錯誤寫法」出現的次數

Usage（專案資料夾）:
    venv\\Scripts\\python.exe 4_evaluation\\experiments\\asr_experiment.py
    venv\\Scripts\\python.exe 4_evaluation\\experiments\\asr_experiment.py --only mit_1806_l01 --skip-whisper

做法：把 results/<影片>/ 的 ocr.json、meta.json 複製到 work/asr/<影片>/<設定>/，
執行 extract.py --whisper-only（不重做截圖和 OCR），再計算指標。
結果存在 results/asr_experiment.md 與 .json。
"""
import argparse
import difflib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(p) for p in ROOT.glob("*/code")]   # 各模組的程式可以互相 import

import terms as T                                       # noqa: E402
from eval_transcript import error_rate, read_srt, tokens  # noqa: E402

PY = sys.executable
EXPERIMENTS = [
    # (影片, 語言, 影片檔, 官方字幕, 術語表設定)
    ("mit_prob_l01", "en", "videos/mit_prob_l01.mp4", "4_evaluation/data/references/mit_prob_l01.srt", [None]),
    ("mit_1806_l01", "en", "videos/mit_1806_l01.mp4", "4_evaluation/data/references/mit_1806_l01.srt", [None]),
    ("ntu_zhuangzi_01", "zh", "videos/ntu_zhuangzi_01.mp4", None,
     [None, "5_review/glossary/ntu_zhuangzi.txt"]),
]


def load_text(path):
    return " ".join(s["text"] for s in json.load(open(path, encoding="utf-8")))


def term_accuracy(ref_tokens, hyp_tokens, termset):
    """官方字幕中屬於術語的字，有多少在辨識結果裡對齊到一模一樣的字。"""
    sm = difflib.SequenceMatcher(None, ref_tokens, hyp_tokens, autojunk=False)
    ok = set()
    for a, b, n in sm.get_matching_blocks():
        ok.update(range(a, a + n))
    idx = [i for i, t in enumerate(ref_tokens) if t in termset]
    good = sum(1 for i in idx if i in ok)
    return good, len(idx)


def zh_term_counts(text, glossary):
    rows = {}
    for right, wrongs in glossary.items():
        rows[right] = {"right": text.count(right), "wrong": sum(text.count(w) for w in wrongs)}
    return rows


def run_whisper(name, lang, video, glossary, tag):
    work = ROOT / "work" / "asr" / name / tag
    work.mkdir(parents=True, exist_ok=True)
    for f in ("ocr.json", "meta.json"):
        shutil.copy(ROOT / "results" / name / f, work / f)
    cmd = [PY, "1_video/code/extract.py", video, "--lang", lang, "--whisper-only", "--out", str(work),
           "--glossary", glossary or "5_review/glossary/__none__.txt"]
    print(f"\n=== {name} [{tag}]: {' '.join(cmd[1:])}", flush=True)
    t = time.time()
    subprocess.run(cmd, cwd=ROOT, check=True)
    return work, round(time.time() - t)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--skip-whisper", action="store_true", help="reuse work/asr results")
    args = ap.parse_args()
    report = {}
    for name, lang, video, ref, glossaries in EXPERIMENTS:
        if args.only and name not in args.only.split(","):
            continue
        base_file = ROOT / "results" / name / "whisper.json"
        ocr_texts = [o["text"] for o in json.load(open(ROOT / "results" / name / "ocr.json", encoding="utf-8"))]
        auto_terms = T.terms_from_ocr(ocr_texts, lang)
        for g in glossaries:
            tag = "glossary" if g else "auto"
            glossary = T.load_glossary(ROOT / g) if g else {}
            # 原本 + 只做辨識後修正（不重跑 Whisper）
            corr = T.Corrector(glossary, auto_terms, lang)
            base = json.load(open(base_file, encoding="utf-8"))
            fixed = T.correct_segments(base, corr)
            variants = {"原本": " ".join(s["text"] for s in base),
                        "只做辨識後修正": " ".join(s["text"] for s in fixed)}
            sec = None
            work = ROOT / "work" / "asr" / name / tag
            if not args.skip_whisper:
                work, sec = run_whisper(name, lang, video, g, tag)
            if (work / "whisper_raw.json").exists():
                variants["提示術語"] = load_text(work / "whisper_raw.json")
                variants["提示術語 + 修正"] = load_text(work / "whisper.json")
            changes = json.load(open(work / "corrections.json", encoding="utf-8"))["changes"] \
                if (work / "corrections.json").exists() else {}

            res = {"glossary": g, "auto_terms": auto_terms[:30], "whisper_sec": sec,
                   "changes_offline": dict(corr.changes.most_common()), "changes_after_hotwords": changes,
                   "variants": {}}
            if ref:
                ref_tok = tokens(read_srt(ROOT / ref), lang)
                termset = {w.lower() for w in auto_terms} | {w.lower() for w in glossary}
                for k, text in variants.items():
                    hyp = tokens(text, lang)
                    er = error_rate(ref_tok, hyp)
                    good, total = term_accuracy(ref_tok, hyp, termset)
                    res["variants"][k] = {"wer": round(er["rate"], 4), "term_ok": good, "term_total": total}
            else:
                for k, text in variants.items():
                    res["variants"][k] = {"terms": zh_term_counts(text, T.load_glossary(ROOT / glossaries[-1]))}
            report[f"{name} [{tag}]"] = res
            json.dump(report, open(ROOT / "results" / "asr_experiment.json", "w", encoding="utf-8"),
                      ensure_ascii=False, indent=1)
    write_md(report)


def write_md(report):
    lines = ["# 錯字修正實驗", ""]
    for key, r in report.items():
        lines += [f"## {key}", ""]
        first = next(iter(r["variants"].values()), {})
        if "wer" in first:
            lines += ["| 設定 | WER | 術語辨識正確 |", "|---|---|---|"]
            for k, v in r["variants"].items():
                lines.append(f"| {k} | {v['wer']:.2%} | {v['term_ok']}/{v['term_total']} "
                             f"({v['term_ok'] / max(1, v['term_total']):.1%}) |")
        else:
            terms = list(first.get("terms", {}))
            lines += ["| 設定 | " + " | ".join(terms) + " | 正確合計 | 錯誤合計 |",
                      "|---" * (len(terms) + 3) + "|"]
            for k, v in r["variants"].items():
                cells = [f"{v['terms'][t]['right']}/{v['terms'][t]['wrong']}" for t in terms]
                tr = sum(v["terms"][t]["right"] for t in terms)
                tw = sum(v["terms"][t]["wrong"] for t in terms)
                lines.append(f"| {k} | " + " | ".join(cells) + f" | {tr} | {tw} |")
            lines.append("")
            lines.append("（每格 = 正確寫法次數/錯誤寫法次數）")
        lines += ["", f"- 自動術語（前 30）：{'、'.join(r['auto_terms'])}",
                  f"- 只做修正時改了：{r['changes_offline']}",
                  f"- 提示術語後再修正時改了：{r['changes_after_hotwords']}",
                  f"- Whisper 重跑時間：{r['whisper_sec']} 秒", ""]
    (ROOT / "results" / "asr_experiment.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
