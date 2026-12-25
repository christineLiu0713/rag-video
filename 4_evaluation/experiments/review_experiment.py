"""
驗證「信心分數 + 術語比對」能不能抓到語音辨識的錯字，以及送給 AI 能省多少。

  英文（有官方字幕）：把辨識結果和官方字幕對齊，標出真正辨識錯的字，再看：
      不同門檻下，被標成可疑的字抓到了幾成錯字（召回率）、標出來的有幾成真的是錯字（精確率）、
      要送出多少比例的文字。
  中文（莊子，沒有官方字幕）：用術語表裡已知的錯字（烈子、棚、中子…），看有幾個被標出來。

會先用逐字信心分數重跑 Whisper（work/review/<影片>/），再對每支影片產生 review.md。
結果：results/review_experiment.md

Usage: venv\\Scripts\\python.exe 4_evaluation\\experiments\\review_experiment.py [--skip-whisper]
"""
import argparse
import difflib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(p) for p in ROOT.glob("*/code")]   # 各模組的程式可以互相 import
import review as R                                        # noqa: E402
import terms as T                                         # noqa: E402
from eval_transcript import read_srt, tokens              # noqa: E402

PY = sys.executable
VIDEOS = [("mit_prob_l01", "en", "videos/mit_prob_l01.mp4", "4_evaluation/data/references/mit_prob_l01.srt"),
          ("mit_1806_l01", "en", "videos/mit_1806_l01.mp4", "4_evaluation/data/references/mit_1806_l01.srt"),
          ("ntu_zhuangzi_01", "zh", "videos/ntu_zhuangzi_01.mp4", None)]
GLOSSARY = {"ntu_zhuangzi_01": "5_review/glossary/ntu_zhuangzi.txt"}
THRESHOLDS = [0.3, 0.5, 0.7]


def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


def en_eval(segs, ref_tokens):
    """回傳每個門檻的 召回率／精確率／標記字比例／要送的句子比例。"""
    words = [(norm(w[0]), w[3], i) for i, s in enumerate(segs) for w in s.get("words") or []]
    words = [x for x in words if x[0]]
    hyp = [w for w, _, _ in words]
    wrong = [False] * len(hyp)
    sm = difflib.SequenceMatcher(None, ref_tokens, hyp, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag in ("replace", "insert"):
            for j in range(j1, j2):
                wrong[j] = True
    n_err = sum(wrong)
    rows = []
    for th in THRESHOLDS:
        flag = [p < th for _, p, _ in words]
        tp = sum(f and e for f, e in zip(flag, wrong))
        sents = {words[k][2] for k, f in enumerate(flag) if f}
        ctx = {j for i in sents for j in (i - 1, i, i + 1) if 0 <= j < len(segs)}
        chars = sum(len(segs[j]["text"]) for j in ctx) / max(1, sum(len(s["text"]) for s in segs))
        rows.append({"threshold": th, "recall": tp / max(1, n_err), "precision": tp / max(1, sum(flag)),
                     "flagged_words": sum(flag) / max(1, len(flag)), "send_share": chars})
    return {"words": len(hyp), "errors": n_err, "rows": rows}


def zh_eval(review, glossary):
    """術語表裡已知的錯字，在逐字稿出現幾次、其中幾次落在被標出的句子裡。"""
    flagged = {it["id"] for it in review["items"]}
    segs = review["_segs"]
    total = hit = 0
    detail = {}
    for right, wrongs in glossary.items():
        for w in wrongs:
            n = f = 0
            for i, s in enumerate(segs):
                c = T._s2t(s["text"]).count(w)
                n += c
                f += c if i in flagged else 0
            if n:
                detail[f"{w}→{right}"] = (f, n)
                total += n
                hit += f
    return {"known_errors": total, "flagged": hit, "detail": detail}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-whisper", action="store_true")
    args = ap.parse_args()
    report = {}
    for name, lang, video, ref in VIDEOS:
        work = ROOT / "work" / "review" / name
        work.mkdir(parents=True, exist_ok=True)
        for f in ("ocr.json", "meta.json", "ocr_quality.json"):
            if (ROOT / "results" / name / f).exists():
                shutil.copy(ROOT / "results" / name / f, work / f)
        if not args.skip_whisper and not (work / "whisper_raw.json").exists():   # 跑過的就沿用（可以中斷後續跑）
            print(f"\n=== {name}: Whisper with word confidence", flush=True)
            subprocess.run([PY, "1_video/code/extract.py", video, "--lang", lang, "--whisper-only", "--out", str(work),
                            "--glossary", GLOSSARY.get(name, "5_review/glossary/__none__.txt")], cwd=ROOT, check=True)
        gpath = ROOT / GLOSSARY[name] if name in GLOSSARY else None
        # 審核清單只用「自動」資訊（投影片術語 + 信心分數），不偷看手寫的錯字對照
        auto_gl = {k: [] for k in T.load_glossary(gpath)} if gpath else {}
        tmp_gl = work / "_glossary_terms_only.txt"
        tmp_gl.write_text("\n".join(auto_gl), encoding="utf-8")
        res = {}
        for th in THRESHOLDS:
            rv = R.build_review(work, tmp_gl if gpath else None, th, lang)
            res[th] = rv
        R.write_outputs(res[0.5], work)
        segs = R.load(work / "whisper_raw.json") or R.load(work / "whisper.json", [])
        entry = {"review_stats": {th: res[th]["stats"] for th in THRESHOLDS},
                 "glossary_suggestions": [f"{g['from']}→{g['to']}({g['count']})"
                                          for g in res[0.5]["glossary_suggestions"][:15]],
                 "frequent_low": [f"{f['word']}({f['count']})" for f in res[0.5]["frequent_low_confidence"][:15]]}
        if ref:
            entry["confidence"] = en_eval(segs, tokens(read_srt(ROOT / ref), lang))
        if gpath:
            for th in THRESHOLDS:
                res[th]["_segs"] = segs
                entry.setdefault("known", {})[th] = zh_eval(res[th], T.load_glossary(gpath))
        report[name] = entry
        json.dump(report, open(ROOT / "results" / "review_experiment.json", "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1, default=str)
    write_md(report)


def write_md(report):
    L = ["# 可疑句子篩選實驗（信心分數 + 術語比對）", ""]
    for name, e in report.items():
        L += [f"## {name}", ""]
        if "confidence" in e:
            c = e["confidence"]
            L += [f"辨識出 {c['words']} 個字，其中 {c['errors']} 個和官方字幕不同（錯字）。", "",
                  "| 信心門檻 | 標記的字 | 抓到的錯字（召回率） | 標記中真的錯（精確率） | 送給 AI 的文字 |",
                  "|---|---|---|---|---|"]
            for r in c["rows"]:
                L.append(f"| < {r['threshold']} | {r['flagged_words']:.1%} | {r['recall']:.1%} | "
                         f"{r['precision']:.1%} | {r['send_share']:.1%} |")
            L.append("")
        if "known" in e:
            L += ["| 信心門檻 | 已知錯字被標出 | 可疑句子 | 送給 AI 的文字 |", "|---|---|---|---|"]
            for th, k in e["known"].items():
                st = e["review_stats"][th]
                L.append(f"| < {th} | {k['flagged']}/{k['known_errors']} | {st['flagged']}/{st['sentences']} | "
                         f"{st['share_to_send']:.1%} |")
            L += ["", "各錯字（被標出/出現次數）：" + "、".join(f"{k} {v[0]}/{v[1]}"
                                                     for k, v in e["known"][0.5]["detail"].items()), ""]
        L += [f"- 建議術語：{'、'.join(e['glossary_suggestions']) or '無'}",
              f"- 常出現的低信心字：{'、'.join(e['frequent_low']) or '無'}", ""]
    (ROOT / "results" / "review_experiment.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
