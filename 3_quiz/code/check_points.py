"""檢查知識點。第一層用程式（不呼叫 Gemini）：修已知錯字，標出可能重複、放錯概念、例子缺數字的句子。
第二層 --review：Gemini 把每個知識點和老師原話對一次，判斷「對／改寫／換概念／刪除」。

    python 3_quiz/code/check_points.py mit_1806_l01 ntu_cs_12          # 只列出來，存成 knowledge_check.md
    python 3_quiz/code/check_points.py mit_1806_l01 --fix-typos        # 另外把錯字改進 knowledge.json / .md
    python 3_quiz/code/check_points.py mit_1806_l01 --review           # 加上 Gemini 審稿，建議存成 knowledge_review.json / .md
    python 3_quiz/code/check_points.py mit_1806_l01 --apply            # 套用：有把握的直接改，沒把握的標成待確認（先備份）
    python 3_quiz/code/check_points.py mit_1806_l01 --auto             # 審稿完直接套用，不停下來等人看

錯字表：3_quiz/typos.json，格式 {"聽錯的詞": "正確的詞"}，看到新的就加進去。
審稿也可能漏掉或改錯，語音辨識本身聽錯時更難發現，重要內容還是要人工抽查。
"""
import argparse
import json
import re
import shutil
import sys
from pathlib import Path

import numpy as np

from knowledge import ROOT, KnowledgeBase, as_int, chunk_text, is_chinese, key, load_chunks, mmss

SAME = 0.80       # 同一個概念底下，兩句相似度超過這個 → 可能重複
MOVE = 0.05       # 比起自己的概念，更像另一個概念的程度 → 可能放錯
REVIEW_MODEL = "gemini-3.5-flash"   # 比 Flash-Lite 慢，但較能看出意思寫錯
PER_CALL = 25     # 一次審幾個知識點
TOO_MANY = 0.2    # 建議刪除超過幾成 → 全部只列出來，不自動套用
TYPOS = ROOT / "3_quiz" / "typos.json"


REVIEW = """You are a strict fact checker. Someone summarised a lecture into facts. Compare EVERY fact with the lecture text
it cites. The lecture text is speech recognition: words may be misheard, so judge by the meaning.

The cited text may be cut in the middle of a sentence: read the texts before and after it as well before you decide that
the teacher did not say something.

For each fact return, in this order:
- "said": in one short sentence (Traditional Chinese), what the teacher actually says on this point, and about WHAT.
- "quote": 5-25 characters or words copied exactly from the lecture text that prove it.
- "problem": what is wrong with the fact, or "" if nothing. Look for:
  * wrong subject: the statement is true of a different thing than the fact (or its concept) says. When the teacher
    compares several things in one passage, check carefully which one each sentence is about;
  * wrong relation: cause, direction, "made of", "always / only / must" that the teacher did not say, or an example
    presented as a general rule;
  * a misheard word copied into the fact;
  * not understandable or not complete for a reader who has not seen the video (missing values, "the result");
  * too vague to ask an exam question about, or the same content as another fact in the list.
- "verdict": "ok", "fix" (rewrite it), "move" (correct, but belongs to another concept) or "delete" (vague, useless or a
  repeat of a better fact).
- "text": for "fix", the corrected fact: one complete sentence in Traditional Chinese (Taiwan), only what the lecture says.
  Otherwise "".
- "concept": the number of the concept the (corrected) fact belongs to. Keep the current one unless it is clearly wrong.

Most facts are fine: do not change wording just for style. "Notes" come from an automatic checker and may be wrong."""

INT, STR = {"type": "INTEGER"}, {"type": "STRING"}
_props = {"fact": INT, "said": STR, "quote": STR, "problem": STR,
          "verdict": {"type": "STRING", "enum": ["ok", "fix", "move", "delete"]}, "text": STR, "concept": INT}
SCHEMA = {"type": "OBJECT", "required": ["facts"], "properties": {"facts": {"type": "ARRAY", "items": {
    "type": "OBJECT", "required": list(_props), "propertyOrdering": list(_props), "properties": _props}}}}


def load_typos():
    return json.loads(TYPOS.read_text(encoding="utf-8")) if TYPOS.exists() else {}


def fix(text, typos):
    for wrong in sorted(typos, key=len, reverse=True):
        text = text.replace(wrong, typos[wrong])
    return text


def check(data, embed, typos):
    """回傳 [{point, kind, note}]，不修改 data。"""
    points, concepts = data["points"], data["concepts"]
    n, col = len(points), {c["id"]: k for k, c in enumerate(concepts)}
    A = embed([p["text"] for p in points])
    names = embed([c["name"] + "（" + "、".join(c["aliases"]) + "）" for c in concepts])
    S, N = A @ A.T, A @ names.T
    own = [col[p["concept"]] for p in points]
    out = []

    def add(i, kind, note):
        out.append({"point": points[i]["id"], "kind": kind, "note": note})

    for i, p in enumerate(points):
        for wrong in typos:
            if wrong in p["text"]:
                add(i, "錯字", f"「{wrong}」→「{typos[wrong]}」")
        for j in range(i):
            if own[i] == own[j] and S[i, j] >= SAME:
                add(i, "可能重複", f"和 {points[j]['id']}「{points[j]['text']}」很像")

        def score(k):                                  # 像不像概念 k：概念名稱＋該概念裡最像的一句
            others = [S[i, m] for m in range(n) if m != i and own[m] == k]
            return (N[i, k] + max(others)) / 2 if others else N[i, k]

        rest = [(score(k), k) for k in range(len(concepts)) if k != own[i]]
        if rest:
            s, k = max(rest)
            if s - score(own[i]) >= MOVE:
                add(i, "可能放錯概念", f"現在在「{concepts[own[i]]['name']}」，更像「{concepts[k]['name']}」")
        if p["kind"] == "example" and not re.search(r"\d|=|[A-Za-z]{2,}", p["text"]):
            add(i, "例子缺數字", "離開影片可能看不懂，請補上完整數字")
    return out


def supported(text, old, source):
    """改寫後的句子不能出現原話和原句都沒有的數字或英文詞。"""
    allowed = (old + " " + source).lower()
    digits = {"0": "零zero", "1": "一one", "2": "兩二two", "3": "三three", "4": "四four", "5": "五five",
              "6": "六six", "7": "七seven", "8": "八eight", "9": "九nine"}
    for w in re.findall(r"\d+|[a-zA-Z]{2,}", text):
        if w.lower() in allowed:
            continue
        if w in digits and any(d in allowed for d in re.findall(r"[\u4e00-\u9fff]|[a-z]+", digits[w])):
            continue
        return False
    return True


def review(video, data, flags, llm):
    """回傳建議 [{point, verdict, text, concept, problem, said, quote, auto}]；auto=False 表示程式覺得不可靠，只給人看。"""
    from knowledge_v2 import ODD, clean
    chunks = {c["id"]: c for c in load_chunks(video)}
    points, concepts = data["points"], data["concepts"]
    col = {c["id"]: k for k, c in enumerate(concepts, 1)}
    listing = "\n".join(f"({k}) {c['name']}" + (f"（{'、'.join(c['aliases'])}）" if c["aliases"] else "")
                        for k, c in enumerate(concepts, 1))
    notes = {}
    for f in flags:
        notes.setdefault(f["point"], []).append(f"{f['kind']}：{f['note']}")
    out, n_call = [], max(1, -(-len(points) // PER_CALL))
    for b in range(n_call):
        ids = range(b * len(points) // n_call, (b + 1) * len(points) // n_call)
        used = list(dict.fromkeys(i for n in ids for i in points[n]["chunks"]))
        every = list(chunks)                            # 一句話常被切在兩段之間，前後各多看一段
        near = {every[k] for i in used for k in range(max(0, every.index(i) - 1), min(len(every), every.index(i) + 2))}
        order = [i for i in every if i in near]
        lecture = "\n\n".join(f"[Text {k} | {mmss(chunks[i]['start'])}]\n{chunk_text(chunks[i])}" for k, i in enumerate(order, 1))
        facts = "\n".join(f"<{n + 1}> {points[n]['text']} | concept ({col[points[n]['concept']]}) | cites Text "
                          + ", ".join(str(order.index(i) + 1) for i in points[n]["chunks"])
                          + (" | Notes: " + "；".join(notes[points[n]["id"]]) if points[n]["id"] in notes else "") for n in ids)
        print(f"[{video}] 審稿 {ids[0] + 1}～{ids[-1] + 1} / {len(points)} …", flush=True)
        reply = llm.json(REVIEW, f"Concepts:\n{listing}\n\nLecture text:\n\n{lecture}\n\nFacts to check:\n{facts}", SCHEMA,
                         temperature=0, seed=7)
        if "facts" not in reply:
            raise RuntimeError("Gemini 的回覆不是正確的 JSON，請再執行一次")
        done, spoken = set(), key(clean(lecture))       # 引用可以來自同一批的其他片段
        for x in clean(reply["facts"] or []):
            n, verdict = as_int(x.get("fact")) - 1, x.get("verdict")
            if n not in ids or n in done:
                continue
            done.add(n)
            p, text = points[n], str(x.get("text", "")).strip()
            k = as_int(x.get("concept"))
            target = concepts[k - 1]["id"] if 1 <= k <= len(concepts) else p["concept"]
            if verdict == "fix" and key(text) in ("", key(p["text"])):
                verdict = "ok"
            if verdict in ("ok", "move"):
                verdict = "move" if target != p["concept"] else "ok"
            if verdict not in ("fix", "move", "delete"):
                continue
            source = " ".join(chunk_text(chunks[i]) for i in p["chunks"])
            why = ["建議刪除的一律由人決定，避免誤刪"] if verdict == "delete" else []
            if len(key(str(x.get("quote", "")))) < 4 or key(str(x["quote"])) not in spoken:
                why.append("引用的原話對不上")
            if verdict == "fix":
                if not is_chinese(text) or ODD.search(text) or not 0.4 < len(text) / len(p["text"]) < 2.5:
                    why.append("改寫的句子不正常")
                if not supported(text, p["text"], source):
                    why.append("改寫多了原話沒有的數字或詞")
            out.append({"point": p["id"], "verdict": verdict, "text": text if verdict == "fix" else "",
                        "concept": target if verdict != "delete" else p["concept"], "problem": str(x.get("problem", "")),
                        "said": str(x.get("said", "")), "quote": str(x.get("quote", "")), "auto": not why, "why": "、".join(why)})
        if len(done) < len(ids):
            print(f"    有 {len(ids) - len(done)} 個沒有回覆，視為沒審到", flush=True)
    if sum(x["verdict"] == "delete" for x in out) > len(points) * TOO_MANY:
        for x in out:
            if x["verdict"] == "delete":
                x["auto"], x["why"] = False, "建議刪除的太多，請人工決定"
    return out


def review_report(video, data, changes):
    P, names = {p["id"]: p for p in data["points"]}, {c["id"]: c["name"] for c in data["concepts"]}
    word = {"fix": "改寫", "move": "換概念", "delete": "刪除"}
    L = [f"# {video} 審稿建議", "", f"{len(P)} 個知識點，建議修改 {len(changes)} 個。套用前請看過；不要的從 knowledge_review.json 刪掉。", ""]
    for x in changes:
        p = P[x["point"]]
        L += [f"## {p['id']} {word[x['verdict']]}（{mmss(p['start'])}，{names[p['concept']]}）", "", f"- 原本：{p['text']}"]
        if x["text"]:
            L.append(f"- 改成：{x['text']}")
        if x["concept"] != p["concept"]:
            L.append(f"- 移到：{names[x['concept']]}")
        L += [f"- 原因：{x['problem']}", f"- 老師說的：{x['said']}（「{x['quote']}」）"]
        if not x["auto"]:
            L.append(f"- ⚠️ 沒把握，套用時會標成待確認、先不出題：{x['why']}")
        L.append("")
    return "\n".join(L)


def apply(video):
    """有把握的（auto=true）直接套用；沒把握的標成待確認，先不出題，等老師決定（見 scope.py）。"""
    from scope import refresh
    path = KnowledgeBase.path(video)
    file = path.with_name("knowledge_review.json")
    if not file.exists():
        raise FileNotFoundError("還沒有審稿建議，請先執行 --review")
    saved, kb = json.loads(file.read_text(encoding="utf-8")), KnowledgeBase.load(video)
    if saved["texts"] != [p["text"] for p in kb.data["points"]]:
        raise RuntimeError("分層在審稿之後改過了，請重新 --review")
    change = {x["point"]: x for x in saved["changes"] if x["auto"]}
    unsure = {x["point"]: x for x in saved["changes"] if not x["auto"]}
    names = {c["id"]: c["name"] for c in kb.data["concepts"]}
    points = []
    for p in kb.data["points"]:
        x = change.get(p["id"])
        if x and x["verdict"] == "delete":
            continue
        if x:
            p["text"], p["concept"] = x["text"] or p["text"], x["concept"]
        if p["id"] in unsure:
            x = unsure[p["id"]]
            p["status"] = "pending"
            p["review"] = {"reason": x["problem"] or x["why"], "verdict": x["verdict"], "text": x["text"]}
            if x["concept"] != p["concept"]:
                p["review"].update(concept=x["concept"], concept_name=names[x["concept"]])
        points.append(p)
    data = {**kb.data, "points": points}
    refresh(data)
    for e in (".json", ".md"):
        if path.with_suffix(e).exists():
            shutil.copy2(path.with_suffix(e), path.with_name("knowledge_before_review" + e))
    KnowledgeBase(data).save()
    print(f"[{video}] 套用 {len(change)} 個建議，{len(unsure)} 個待確認，剩 {len(points)} 個知識點；原本的備份成 knowledge_before_review")


def report(video, data, flags):
    P = {p["id"]: p for p in data["points"]}
    names = {c["id"]: c["name"] for c in data["concepts"]}
    ids = list(dict.fromkeys(f["point"] for f in flags))
    L = [f"# {video} 程式檢查", "", f"{len(P)} 個知識點，標出 {len(ids)} 個請人工確認（不一定有錯）", ""]
    for i in sorted(ids):
        L += [f"- **{i}**（{mmss(P[i]['start'])}，{names[P[i]['concept']]}）{P[i]['text']}"]
        L += [f"    - {f['kind']}：{f['note']}" for f in flags if f["point"] == i]
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("videos", nargs="+")
    ap.add_argument("--fix-typos", action="store_true", help="把錯字表裡的錯字直接改掉")
    ap.add_argument("--review", action="store_true", help="加上 Gemini 審稿，只產生建議")
    ap.add_argument("--model", help="審稿用的 Gemini 模型（預設 settings.json 的 review_model，沒寫就用 gemini-3.5-flash）")
    ap.add_argument("--tag", default="", help="審稿結果檔名加註，用來比較不同模型")
    ap.add_argument("--auto", action="store_true", help="--review 之後直接 --apply")
    ap.add_argument("--apply", action="store_true", help="套用審稿建議")
    a = ap.parse_args()
    if a.apply:
        for v in a.videos:
            apply(v)
        return
    from knowledge_v2 import load_embedder
    embed, typos = load_embedder(), load_typos()
    for v in a.videos:
        kb = KnowledgeBase.load(v)
        flags = check(kb.data, embed, typos)
        out = KnowledgeBase.path(v).with_name("knowledge_check.md")
        out.write_text(report(v, kb.data, flags), encoding="utf-8")
        print(f"[{v}] {len(kb.points)} 個知識點，標出 {len({f['point'] for f in flags})} 個 → {out}")
        if a.review or a.auto:
            from rag import Gemini, load_settings
            from fallback import Fallback
            settings = load_settings(ROOT / "settings.json")
            llm = Fallback(Gemini(a.model or settings.get("review_model", REVIEW_MODEL)), Gemini(settings["gemini_model"]))
            try:
                changes = review(v, kb.data, flags, llm)
            except Exception as e:
                print(f"[{v}] 審稿失敗：{str(e)[:200]}")
                continue
            base = KnowledgeBase.path(v).with_name("knowledge_review" + a.tag)
            base.with_suffix(".json").write_text(json.dumps({"texts": [p["text"] for p in kb.data["points"]], "changes": changes},
                                                            ensure_ascii=False, indent=1), encoding="utf-8")
            base.with_suffix(".md").write_text(review_report(v, kb.data, changes), encoding="utf-8")
            print(f"[{v}] 審稿建議修改 {len(changes)} 個 → {base.with_suffix('.md')}")
            if a.auto and not a.tag:
                apply(v)
                continue
        if a.fix_typos:
            changed = 0
            for p in kb.data["points"]:
                new = fix(p["text"], typos)
                changed += new != p["text"]
                p["text"] = new
            if changed:
                kb.save()
            print(f"    修正錯字 {changed} 句")


if __name__ == "__main__":
    main()
