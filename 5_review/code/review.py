"""
老師審核清單：找出逐字稿裡「可能聽錯」的地方，讓老師確認（或之後交給 AI 校正）。

找法（不用 AI）：
  1. 低信心：Whisper 對每個字都有信心分數（0～1），低於門檻的字所在的句子。
  2. 像術語：讀音（中文拼音）或拼法（英文）很像投影片／術語表上的詞，字卻不一樣。
     例：烈子 ≈ 列子、eigen valu ≈ eigenvalue
  3. 常出現的低信心字：同一個字多次被辨識得沒把握（例如「昆」出現 7 次都低信心），
     很可能是專有名詞聽錯，列給老師決定要不要加進術語表。

輸出（在影片的結果資料夾）：
  review.json  給前端「老師審核頁」用（格式見檔尾 write_outputs 的說明）
  review.md    給人看的版本

Usage:
    python 5_review/code/review.py ntu_zhuangzi_01           # 產生審核清單
    python 5_review/code/review.py ntu_zhuangzi_01 --ask     # 一個一個問，答完直接套用（run/run_review.bat）

給後端 API 用：
    from review import build_review, decide
    from apply_review import apply
    review = build_review("results/ntu_zhuangzi_01")                       # 給審核頁顯示
    decide("ntu_zhuangzi_01", accept=[("烈子", "列子")], reject=[("難民", "南冥")])   # 老師按對／不對，或自己輸入
    apply("ntu_zhuangzi_01")                                               # 更新逐字稿、片段、搜尋資料
術語表同一門課共用（5_review/courses.json 登記哪些影片是同一門課）。
"""
import argparse
import difflib
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(p) for p in ROOT.glob("*/code")]   # 各模組的程式可以互相 import

import terms as T  # noqa: E402

CJK = r"一-鿿"
PUNCT_RE = re.compile(r"^[\s\W_]+$")


def load(path, default=None):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return default


def word_items(seg):
    """[(字, 開始, 結束, 信心)]，去掉標點。"""
    out = []
    for w in seg.get("words") or []:
        text = w[0].strip()
        if text and not PUNCT_RE.match(text):
            out.append((text, w[1], w[2], w[3]))
    return out


def build_review(folder, glossary_path=None, threshold=0.3, lang=None, use_confidence=None):
    folder = Path(folder)
    meta = load(folder / "meta.json", {})
    lang = lang or meta.get("language") or "en"
    segs = load(folder / "whisper_raw.json") or load(folder / "whisper.json", [])
    ocr = load(folder / "ocr.json", [])
    glossary_path = glossary_path or T.glossary_path(folder.name)
    glossary = T.load_glossary(glossary_path)
    # 老師決定過的（對、不對）不再列出
    decided = {(w, right) for right, wrongs in glossary.items() for w in wrongs} | T.load_rejected(glossary_path)
    auto_terms = T.terms_from_ocr([o.get("text", "") for o in ocr], lang)
    has_words = any(s.get("words") for s in segs)

    # ---- 候選術語 ----
    if lang == "zh":
        pin = T._pinyin_func()
        zh_terms = [t for t in dict.fromkeys(list(glossary) + auto_terms)
                    if re.fullmatch(f"[{CJK}]{{2,4}}", t) and (t in glossary or len(t) >= 3)]
        term_keys = [(t, T._fuzzy_key(t, pin)) for t in zh_terms] if pin else []
    else:
        ocr_vocab = {w.lower() for o in ocr for w in re.findall(r"[A-Za-z]+", o.get("text", ""))}
        en_terms = [t for t in dict.fromkeys(list(glossary) + auto_terms) if t.isalpha() and len(t) >= 6]

    items, pair_count, pair_examples = [], Counter(), defaultdict(list)
    rare_low, low_examples, all_counter = Counter(), defaultdict(list), Counter()
    for idx, seg in enumerate(segs):
        text = T._s2t(seg["text"]) if lang == "zh" else seg["text"]
        reasons, suggestions = [], []

        # 1. 低信心的字
        # 實測：英文的錯字幾乎都是「很有把握地聽錯」，低信心只抓到 2～15% 的錯字，所以英文預設不用；
        # 中文門檻 0.3 可抓到 18/27 個已知錯字，再低就標太多句子
        conf_on = (lang == "zh") if use_confidence is None else use_confidence
        words_here = word_items(seg)
        for w, _, _, p in words_here:
            key_all = re.sub(r"[\W_]+", "", T._s2t(w) if lang == "zh" else w.lower())
            if not key_all:
                continue
            all_counter[key_all] += 1
            if p < 0.5:                                   # 「常沒把握的字」用較寬的門檻統計
                rare_low[key_all] += 1
                if len(low_examples[key_all]) < 2:
                    low_examples[key_all].append({"start": seg["start"], "text": text})
        low = [(w, p) for w, _, _, p in words_here if p < threshold] if conf_on else []
        if low:
            reasons.append("低信心：" + "、".join(f"{w}({p:.2f})" for w, p in low[:6]))


        # 2. 像術語、字不同
        if lang == "zh" and term_keys:
            for term, key in term_keys:
                n = len(term)
                for i in range(len(text) - n + 1):
                    win = text[i:i + n]
                    if win == term or not re.fullmatch(f"[{CJK}]+", win):
                        continue
                    if (win, term) not in decided and T._fuzzy_key(win, pin) == key:
                        suggestions.append({"from": win, "to": term})
        elif lang != "zh":
            for m in re.finditer(r"[A-Za-z]{6,}", text):
                w = m.group(0).lower()
                if w in ocr_vocab or w in T.EN_COMMON:
                    continue
                best = difflib.get_close_matches(w, en_terms, n=1, cutoff=0.8)
                # 共同字首很長（probabilistic / probability）只是詞性變化，不是拼錯
                if best and (w, best[0]) not in decided and len(os.path.commonprefix([w, best[0]])) < min(len(w), len(best[0])) - 3:
                    suggestions.append({"from": w, "to": best[0]})
        for s in suggestions:
            pair = (s["from"], s["to"])
            pair_count[pair] += 1
            if len(pair_examples[pair]) < 2:
                pair_examples[pair].append({"start": seg["start"], "text": text})
        if suggestions:
            reasons.append("像術語：" + "、".join(f"{s['from']}→{s['to']}" for s in suggestions[:4]))

        if reasons:
            items.append({"id": idx, "start": seg["start"], "end": seg["end"], "text": text,
                          "reasons": reasons, "suggestions": suggestions,
                          "min_confidence": min((p for _, p in low), default=None)})

    # 老師先看「像術語」的句子，再看信心最低的
    items.sort(key=lambda it: (not it["suggestions"], it["min_confidence"] if it["min_confidence"] is not None else 1))
    glossary_suggestions = [
        # auto：讀音像而且有字相同，系統會先自動改；老師按「不對」就不改
        {"from": a, "to": b, "count": c, "auto": lang == "zh" and bool(set(a) & set(b)),
         "examples": pair_examples[(a, b)]}
        for (a, b), c in pair_count.most_common()]
    frequent_low = [
        {"word": w, "count": c, "examples": low_examples[w]}
        # 只列「這個字多數時候都沒把握」的字（例如「昆」），不列只是常出現的「的、他」
        for w, c in rare_low.most_common() if c >= 3 and c / max(1, all_counter[w]) >= 0.5 and
        (re.search(f"[{CJK}]", w) and not set(w) <= T.ZH_FUNCTION_CHARS if lang == "zh"
         else (len(w) >= 4 and w not in T.EN_COMMON))][:30]

    total_chars = sum(len(s["text"]) for s in segs)
    flagged_ids = {it["id"] for it in items}
    with_context = {j for i in flagged_ids for j in (i - 1, i, i + 1) if 0 <= j < len(segs)}
    send_chars = sum(len(segs[j]["text"]) for j in with_context)
    stats = {"sentences": len(segs), "flagged": len(items), "has_word_confidence": has_words,
             "threshold": threshold, "total_chars": total_chars,
             "chars_to_send_with_context": send_chars,
             "share_to_send": round(send_chars / total_chars, 3) if total_chars else 0,
             "ocr_quality": (load(folder / "ocr_quality.json", {}) or {}).get("quality")}
    return {"video": folder.name, "language": lang, "stats": stats, "items": items,
            "glossary_suggestions": glossary_suggestions, "frequent_low_confidence": frequent_low}


def write_outputs(review, folder):
    """review.json 格式：
    stats: 句數、可疑句數、要送給 AI 的字數比例…
    items: [{id, start, end, text, reasons: [..], suggestions: [{from, to}], min_confidence}]
    glossary_suggestions: [{from, to, count, auto, examples: [{start, text}]}]   ← 老師按對／不對 → decide()
    frequent_low_confidence: [{word, count, examples}]                     ← 可能是聽錯的專有名詞
    """
    folder = Path(folder)
    json.dump(review, open(folder / "review.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    s = review["stats"]
    mm = lambda t: f"{int(t) // 60:02d}:{int(t) % 60:02d}"  # noqa: E731
    lines = [f"# 審核清單：{review['video']}", "",
             f"- 可疑句子 {s['flagged']} / {s['sentences']} 句（低信心門檻 {s['threshold']}"
             f"{'' if s['has_word_confidence'] else '；這份逐字稿沒有逐字信心分數，只用術語比對'}）",
             f"- 若交給 AI 校正（含前後各一句）：送出 {s['share_to_send']:.0%} 的字",
             f"- 畫面文字可讀度：{s['ocr_quality']}", "",
             "## 建議加入術語表（老師勾選）", ""]
    for g in review["glossary_suggestions"][:40]:
        ex = g["examples"][0]
        lines.append(f"- [ ] {g['from']} → {g['to']}（{g['count']} 次）　{mm(ex['start'])} {ex['text'][:50]}")
    lines += ["", "## 常出現的低信心字（可能是聽錯的專有名詞）", ""]
    for f in review["frequent_low_confidence"]:
        lines.append(f"- {f['word']}（{f['count']} 次）　{mm(f['examples'][0]['start'])} "
                     f"{f['examples'][0]['text'][:50]}")
    lines += ["", "## 可疑句子（前 80 句）", ""]
    for it in review["items"][:80]:
        lines.append(f"- {mm(it['start'])} {it['text'][:70]}　← {'；'.join(it['reasons'])}")
    (folder / "review.md").write_text("\n".join(lines), encoding="utf-8")


def decide(video, accept=(), reject=()):
    """記下老師的決定。accept / reject：[(原字, 正確字)]。回傳每個接受的字會改到幾處，給老師確認。"""
    path = T.glossary_path(video)
    accept = [(w.strip(), r.strip()) for w, r in accept]
    for w, r in accept:
        if not w or not r or w == r or re.search(r"[:：,，、#=\n]", w + r):
            raise ValueError(f"格式不對：{w}={r}")
    gl = T.load_glossary(path)
    for w, r in accept:
        for wrongs in gl.values():                 # 同一個錯字只能對到一個正確字，以最新的為準
            if w in wrongs:
                wrongs.remove(w)
        gl.setdefault(r, []).append(w)
    path.parent.mkdir(parents=True, exist_ok=True)
    if accept:
        head = [x for x in (path.read_text(encoding="utf-8").splitlines() if path.exists() else [])
                if x.strip().startswith("#")]
        body = [f"{r}: {', '.join(w)}" if w else r for r, w in gl.items()]
        path.write_text("\n".join(head + body) + "\n", encoding="utf-8")
    rejected = (T.load_rejected(path) | {tuple(x) for x in reject}) - set(accept)
    if rejected or path.with_name(path.stem + "_rejected.json").exists():
        path.with_name(path.stem + "_rejected.json").write_text(
            json.dumps(sorted(rejected), ensure_ascii=False, indent=1), encoding="utf-8")
    return [{"from": w, "to": r, **find(video, w)} for w, r in accept]


def find(video, word, limit=3):
    """這個字在逐字稿出現幾次、前幾個例子（單一個字容易改到別的詞，例如「昆」和「昆蟲」）。"""
    folder = ROOT / "results" / video
    lang = load(folder / "meta.json", {}).get("language") or "en"
    count, examples = 0, []
    for s in load(folder / "whisper_raw.json") or load(folder / "whisper.json", []):
        text = T._s2t(s["text"]) if lang == "zh" else s["text"]
        n = text.count(word) if lang == "zh" else len(re.findall(rf"\b{re.escape(word)}\b", text, re.I))
        count += n
        if n and len(examples) < limit:
            examples.append({"start": s["start"], "text": text})
    return {"count": count, "examples": examples}


def ask(video, review):
    """命令列版的審核頁。"""
    mm = lambda t: f"{int(t) // 60:02d}:{int(t) % 60:02d}"  # noqa: E731
    accept, reject = [], []
    todo = review["glossary_suggestions"]
    print(f"\n{video}：有 {len(todo)} 個詞可能聽錯。輸入 y＝對、n＝不對，直接按 Enter＝先跳過\n")
    for k, g in enumerate(todo, 1):
        print(f"[{k}/{len(todo)}] {g['from']} → {g['to']}（{g['count']} 次）")
        for ex in g["examples"]:
            print(f"      {mm(ex['start'])} {ex['text'][:60]}")
        a = input("      對嗎？(y/n)：").strip().lower()
        if a == "y":
            accept.append((g["from"], g["to"]))
        elif a == "n":
            reject.append((g["from"], g["to"]))
    print("\n有漏掉的可以自己輸入，格式：聽錯的字=正確的字（例如 昆=鯤）。沒有就直接按 Enter。")
    while True:
        a = input("補充：").strip().replace("＝", "=")
        if not a:
            break
        if a.count("=") != 1 or not all(x.strip() for x in a.split("=")):
            print("      格式不對，請再輸入一次")
            continue
        w, r = [x.strip() for x in a.split("=")]
        hit = find(video, w)
        print(f"      會改 {hit['count']} 處：")
        for ex in hit["examples"]:
            print(f"      {mm(ex['start'])} {ex['text'][:60]}")
        if hit["count"] and input("      確定要改嗎？(y/n)：").strip().lower() == "y":
            accept.append((w, r))
    if not accept and not reject:
        print("沒有任何決定，資料沒有更動。")
        return
    decide(video, accept, reject)
    print(f"\n已記錄：{len(accept)} 個要改、{len(reject)} 個不改。開始更新影片資料…")
    from apply_review import apply
    apply(video)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("video", help="影片名稱（results/ 裡的資料夾名）")
    ap.add_argument("--threshold", type=float, default=0.3)
    ap.add_argument("--ask", action="store_true")
    a = ap.parse_args()
    folder = ROOT / "results" / a.video
    if not (folder / "whisper.json").exists():
        sys.exit(f"找不到 {a.video} 的結果，請確認影片名稱")
    r = build_review(folder, threshold=a.threshold)
    write_outputs(r, folder)
    print(f"可能聽錯的詞 {len(r['glossary_suggestions'])} 個，清單在 results/{a.video}/review.md")
    if a.ask:
        ask(a.video, r)
