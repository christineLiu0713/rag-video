"""簡易版出題：從知識分層挑知識點，出四選一選擇題，並自動檢查答案。

    python 3_quiz/code/quiz.py mit_1806_l01 --count 10            # 出 10 題
    python 3_quiz/code/quiz.py mit_1806_l01 --topic t_02          # 只考某個主題（--concept c_03 只考某個概念）
    python 3_quiz/code/quiz.py --scope 第一章 ntu_cs_12/t_05 --count 20  # 複選範圍、可跨影片（寫法見 scope.py）
    python 3_quiz/code/quiz.py mit_1806_l01 --play                # 在命令列作答，看弱點

需要先有知識分層。待確認的知識點不會拿來出題，會列在 quiz 的 "pending"。
用 --scope 出的題目存成 exports/quiz.json、quiz.md；其他輸出 results/<影片>/quiz.json、quiz.md（每次出題會覆蓋）。
題目有兩種：concept 觀念題，和 numeric 數字題（數字由程式抽、答案由程式算，可以用 numeric.vary 換數字）。
檢查方式：出完題後 Gemini 檢查兩次，審題用比較強的 review_model。第一次看影片內容重做，答案要相同；第二次只看題目審題，
刪掉「看不懂在問什麼、不只一個答案、太簡單」的題目。刪掉的題目和原因會列在 quiz.md 最後。

程式內使用：
    from quiz import make_quiz, grade
    quiz = make_quiz("mit_1806_l01", count=5, topic="t_02")
    quiz = make_quiz(scope=[{"chapter": "第一章"}, {"video": "ntu_cs_12", "topic": "t_05"}], count=20)
    grade(quiz, {"q_01": 2, "q_02": 0})     # 選項從 0 開始；回傳分數、每題對錯、弱點概念和該回看的時間
"""
import argparse
import json
import random
import sys
from pathlib import Path

from knowledge import KnowledgeBase, chunk_text, load_chunks, mmss

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(p) for p in ROOT.glob("*/code")]   # 各模組的程式可以互相 import
LEVELS = ["記憶", "理解", "應用"]

MAKE = """You write multiple-choice questions for students who watched a lecture. For each numbered item write ONE question.

- Test the item's fact, using ONLY its lecture text. The question must make sense without seeing the lecture:
  never say "the teacher said", "in this video", "the example matrix" or "these numbers"; include any numbers,
  matrices or code needed, and every condition the answer depends on (for example two or three unknowns).
- Write a NEW situation, comparison or small case instead of asking for the definition back. At least half of the
  questions must be 理解 or 應用 and at least a third 應用. Never copy the fact as the correct answer: say it in other words.
- Vary the form: which statement is right, which is wrong, what happens if, which concept fits this case, read this code.
- Test understanding, not wording: ask why, what happens if, compare, or work out a small case when the lecture
  text supports it. Do not make a question whose answer is obvious or only repeats the words of the question.
- "level": 記憶 (recall), 理解 (understand) or 應用 (apply), judged from the question you wrote.
- "correct" is the right answer. "wrong" is exactly 3 answers a student who half understood would pick: mix-ups
  with the "Nearby concepts" listed for that item (never from another subject), swapped roles, a missing condition. Each must still be definitely wrong,
  even for a careful expert, and similar in length and style to the correct one. No absurd or unrelated answers.
- "why_wrong": for each wrong answer, in the same order, one short sentence on the misunderstanding behind it. No "all of the above" or "none of the above".
- "explanation": 1-2 sentences on the reason the answer is right, not a repeat of the answer.
- If an item is too trivial, unclear, or cannot give one clearly right answer, leave it out.
- Traditional Chinese (Taiwan). Keep formulas, code and original terms as they are."""

CHECK = """You check multiple-choice questions against lecture text. For each question, solve it yourself using the
lecture text, then return "answer": the index (0-3) of the right option, or -1 if no option is right, more than one
is right, the lecture text does not support an answer, or the question is unclear on its own."""

BLIND = """You are a strict exam reviewer. You see only the questions, like a student in an exam. For each question return:
- "judge": go through options 0 to 3 one by one and say in a few words whether each is true and answers the question. An
  option that is another valid method or another true statement also counts as right, even if it is less direct.
- "right_options": the indexes (0-3) of EVERY option that is correct or could reasonably be defended as correct.
  Consider missing conditions: "the graph of one linear equation" is a line in 2D and a plane in 3D, so both count.
- "standalone": false if the question refers to something not shown (a certain example, matrix, picture or remark).
- "trivial": true if it can be answered without knowing the subject, only asks about wording, or if at least two of
  the wrong options are so absurd or unrelated that a student who never took the course would rule them out.
Work out every calculation yourself. Be strict: a question with a missing condition or two defensible answers must fail."""


def _obj(**props):
    return {"type": "OBJECT", "required": list(props), "properties": props}


INT, STR = {"type": "INTEGER"}, {"type": "STRING"}
MAKE_SCHEMA = _obj(questions={"type": "ARRAY", "items": _obj(
    item=INT, question=STR, correct=STR, wrong={"type": "ARRAY", "items": STR}, why_wrong={"type": "ARRAY", "items": STR}, explanation=STR,
    level={"type": "STRING", "enum": LEVELS})})
BLIND_SCHEMA = _obj(reviews={"type": "ARRAY", "items": _obj(
    question=INT, judge=STR, right_options={"type": "ARRAY", "items": INT}, standalone={"type": "BOOLEAN"},
    trivial={"type": "BOOLEAN"})})
CHECK_SCHEMA = _obj(answers={"type": "ARRAY", "items": _obj(question=INT, answer=INT)})


def balance(questions, rng):
    """把正確答案平均放在 A～D，不會集中在同一個位置。"""
    places = [i % 4 for i in range(len(questions))]
    rng.shuffle(places)
    out = []
    for q, to in zip(questions, places):
        options, notes = list(q["options"]), list(q["notes"])
        for x in (options, notes):
            x[q["answer"]], x[to] = x[to], x[q["answer"]]
        out.append({**q, "options": options, "notes": notes, "answer": to})
    return out


def make_quiz(video=None, count=10, topic=None, concept=None, llm=None, seed=None, scope=None, numeric=0.4, reviewer=None):
    """numeric：數字題最多占幾成（0 = 不出）；範圍裡沒有適合計算的內容就會少出。"""
    import numeric as calc
    import scope as ranges
    scope = scope or [{"video": video, "topic": topic, "concept": concept}]
    rng = random.Random(seed)
    # 多挑一些，檢查時刪掉的才有得補
    points = ranges.pick(scope, count * 2, rng)
    waiting = ranges.pending(scope)
    if not points:
        raise ValueError("這個範圍沒有可以出題的知識點" + (f"，有 {len(waiting)} 個待確認" if waiting else ""))
    if llm is None:
        from fallback import Fallback
        from rag import Gemini, load_settings
        settings = load_settings(ROOT / "settings.json")
        llm = Gemini(settings["gemini_model"])
        reviewer = reviewer or Fallback(Gemini(settings.get("review_model", "gemini-3.5-flash")), llm)
    reviewer = reviewer or llm
    chunks = {(v, c["id"]): c for v in {p["video"] for p in points} for c in load_chunks(v)}

    def source(p):
        return "\n".join(chunk_text(chunks[p["video"], i]) for i in p["chunks"][:3] if (p["video"], i) in chunks)

    def items(chosen):
        return "\n\n".join(f"[Item {n}]\nConcept: {p['concept_name']}\nFact: {p['text']}\nLecture text:\n{source(p)}"
                           for n, p in chosen)

    def info(p):
        return {"topic_id": p["topic"], "topic": p["topic_title"], "concept_id": p["concept"], "concept": p["concept_name"],
                "point_id": p["id"], "chunk_ids": p["chunks"], "start": p["start"], "end": p["end"],
                "time": f"{mmss(p['start'])}-{mmss(p['end'])}"}

    questions, seen, rejected = [], set(), []
    numbered = list(enumerate(points, 1))
    # 1. 數字題：Gemini 寫題型，程式抽數字、算答案
    most = round(count * numeric)
    if most:
        prompt = calc.PROMPT.format(most=most * 2, names=calc.NAMES)
        for t in reviewer.json(prompt, items(numbered), calc.SCHEMA).get("questions") or []:
            n = t.get("item")
            if not isinstance(n, int) or not 1 <= n <= len(points) or n in seen:
                continue
            try:
                made_one = calc.build(t, rng)
            except ValueError as e:
                rejected.append({"question": str(t.get("question", "")), "options": [], "answer": None, "reason": f"數字題型不能用：{e}"})
                continue
            seen.add(n)
            keep = {k: t[k] for k in ("question", "variables", "conditions", "answer", "wrong", "explanation")}
            questions.append({"video": points[n - 1]["video"], "type": "numeric", **made_one, "level": "應用",
                              **info(points[n - 1]), "template": keep})
    # 2. 觀念題：其他知識點
    rest = [(n, p) for n, p in numbered if n not in seen]
    nearby = {}
    for p in ranges.select([{"video": v} for v in sorted({p["video"] for p in points})]):
        nearby.setdefault(p["video"], {}).setdefault(p["concept_name"], p["text"])
    body = "\n\n".join("Nearby concepts of items " + ", ".join(str(n) for n, p in rest if p["video"] == v) + ":\n"
                       + "\n".join(f"- {c}: {t}" for c, t in cs.items()) for v, cs in nearby.items()) + "\n\n" + items(rest)
    for q in (llm.json(MAKE, body, MAKE_SCHEMA).get("questions") or []) if rest else []:
        n = q.get("item")
        wrong = [str(w).strip() for w in q.get("wrong") or []]
        correct = str(q.get("correct", "")).strip()
        options = [correct] + wrong
        if not isinstance(n, int) or not 1 <= n <= len(points) or n in seen:
            continue
        if len(options) != 4 or len(set(options)) != 4 or not all(options) or not str(q.get("question", "")).strip():
            continue
        seen.add(n)
        notes = ([""] + [str(w).strip() for w in q.get("why_wrong") or []] + [""] * 3)[:4]
        order = list(range(4))
        rng.shuffle(order)
        questions.append({"video": points[n - 1]["video"], "type": "concept", "question": q["question"].strip(),
                          "options": [options[i] for i in order], "answer": order.index(0),
                          "explanation": str(q.get("explanation", "")).strip(), "notes": [notes[i] for i in order],
                          "level": q.get("level") if q.get("level") in LEVELS else "記憶", **info(points[n - 1])})
    made = len(questions)
    by_id = {(p["video"], p["id"]): p for p in points}
    if made:
        body = "\n\n".join(f"[Question {n}]\nLecture text:\n{source(by_id[q['video'], q['point_id']])}\n\n{q['question']}\n"
                           + "\n".join(f"{i}. {o}" for i, o in enumerate(q["options"]))
                           for n, q in enumerate(questions, 1))
        reply = llm.json(CHECK, body, CHECK_SCHEMA).get("answers") or []
        solved = {a.get("question"): a.get("answer") for a in reply}
        blind, numbered_q = {}, list(enumerate(questions, 1))
        for k in range(0, made, 12):                       # 一次審太多題會變得馬虎
            body = "\n\n".join(f"[Question {n}]\n{q['question']}\n" + "\n".join(f"{i}. {o}" for i, o in enumerate(q["options"]))
                               for n, q in numbered_q[k:k + 12])
            blind.update({r.get("question"): r for r in reviewer.json(BLIND, body, BLIND_SCHEMA).get("reviews") or []})
        kept = []
        for n, q in enumerate(questions, 1):
            r = blind.get(n)
            why = ("看影片內容重做，答案不同" if q["type"] == "concept" and solved.get(n) != q["answer"] else
                   "沒有審題結果" if not r else
                   "要看到影片才懂題目" if not r.get("standalone") else
                   "太簡單或只考字面" if r.get("trivial") else
                   "可能有其他正確答案" if r.get("right_options") != [q["answer"]] else "")
            if why:
                rejected.append({"question": q["question"], "options": q["options"], "answer": q["answer"], "reason": why})
            else:
                kept.append(q)
        questions = kept
    passed = len(questions)
    order = {k: i for i, k in enumerate(by_id)}                 # 保留各主題平均、重要概念優先的順序
    questions.sort(key=lambda q: order[q["video"], q["point_id"]])
    # 數字題不超過上限，其他用觀念題補
    kinds = {"numeric": [q for q in questions if q["type"] == "numeric"][:most]}
    kinds["concept"] = [q for q in questions if q["type"] == "concept"][:count - len(kinds["numeric"])]
    questions = balance(kinds["numeric"] + kinds["concept"], rng)
    questions = sorted(questions, key=lambda q: (q["video"], q["start"]))
    questions = [{"id": f"q_{n:02d}", **q} for n, q in enumerate(questions, 1)]
    return {"video": video, "scope": scope, "requested": count,
            "made": made, "passed_check": passed, "questions": questions, "rejected": rejected,
            "pending": waiting}


def grade(quiz, answers):
    """answers：{題號: 選的選項（0～3）}；沒作答算錯。"""
    detail, stat = [], {}
    for q in quiz["questions"]:
        ok = answers.get(q["id"]) == q["answer"]
        detail.append({"id": q["id"], "correct": ok, "chosen": answers.get(q["id"]), "answer": q["answer"]})
        s = stat.setdefault((q.get("video"), q["concept_id"]), {"video": q.get("video"), "concept_id": q["concept_id"], "concept": q["concept"],
                                              "topic": q["topic"], "total": 0, "wrong": 0, "review": []})
        s["total"] += 1
        if not ok:
            s["wrong"] += 1
            s["review"].append({"start": q["start"], "end": q["end"], "time": q["time"]})
    weak = sorted((s for s in stat.values() if s["wrong"]), key=lambda s: (-s["wrong"] / s["total"], -s["wrong"]))
    # 答錯的概念如果有先備概念，也建議回去看（最多 2 個，離得最近的優先）
    from scope import relations
    _, before = relations()
    for s in weak:
        s["before"] = before.get((s["video"] or quiz["video"], s["concept_id"]), [])[-2:]
    return {"video": quiz["video"], "score": sum(d["correct"] for d in detail), "total": len(detail),
            "detail": detail, "weak": weak}


def markdown(quiz):
    L = [f"# {quiz['video'] or '自選範圍'} 測驗", "",
         f"要求 {quiz['requested']} 題；產生 {quiz['made']} 題，通過檢查 {quiz['passed_check']} 題，採用 {len(quiz['questions'])} 題", ""]
    for q in quiz["questions"]:
        L += [f"## {q['id']}（{q['level']}{'，可換數字' if q.get('template') else ''}）{q['question']}", ""]
        L += [f"- {'ABCD'[i]}. {o}" + ("  ← 答案" if i == q["answer"] else "") for i, o in enumerate(q["options"])]
        L += ["", f"解析：{q['explanation']}", ""]
        L += [f"- {'ABCD'[i]} 錯在：{w}" for i, w in enumerate(q.get("notes") or []) if w]
        L += ["", f"主題：{q['topic']}；概念：{q['concept']}；影片 {q.get('video') or quiz['video']} {q['time']}", ""]
    if quiz.get("pending"):
        L += ["## 內容待確認，還沒出題的重點", ""]
        L += [f"- {x['video']} {x['time']}「{x['concept']}」{x['text']}（{x['reason']}）" for x in quiz["pending"]] + [""]
    if quiz.get("rejected"):
        L += ["## 檢查時刪掉的題目", ""] + [f"- {q['question']}（{q['reason']}）" for q in quiz["rejected"]]
    return "\n".join(L)


def play(quiz):
    answers = {}
    for q in quiz["questions"]:
        print(f"\n{q['id']}  {q['question']}")
        for i, o in enumerate(q["options"]):
            print(f"   {'ABCD'[i]}. {o}")
        a = input("你的答案（A～D，直接按 Enter 跳過）：").strip().upper()
        if len(a) == 1 and a in "ABCD":
            answers[q["id"]] = "ABCD".index(a)
        chosen = answers.get(q["id"])
        if chosen is not None and chosen != q["answer"] and q.get("notes"):
            print(q["notes"][chosen])
        print("答對了！" if answers.get(q["id"]) == q["answer"] else f"正確答案是 {'ABCD'[q['answer']]}。", q["explanation"])
    r = grade(quiz, answers)
    print(f"\n得分：{r['score']} / {r['total']}")
    for w in r["weak"]:
        print(f"   建議複習「{w['concept']}」：影片 {w['video'] or r['video']} {'、'.join(x['time'] for x in w['review'])}")
        for b in w["before"]:
            print(f"      還是不懂的話，先看「{b['name']}」：影片 {b['video']} {b['time']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("videos", nargs="*")
    ap.add_argument("--scope", nargs="+", metavar="範圍", help="複選：章節、影片、影片/t_02、影片/c_03")
    ap.add_argument("--count", type=int, default=10)
    ap.add_argument("--topic")
    ap.add_argument("--concept")
    ap.add_argument("--numeric", type=float, default=0.4, help="數字題最多占幾成，0 = 不出")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--play", action="store_true", help="用已經出好的題目作答，不呼叫 Gemini")
    a = ap.parse_args()
    if not a.videos and not a.scope:
        ap.error("要給影片名稱或 --scope")
    failed = False
    for v in ["自選範圍"] if a.scope else a.videos:
        path = ROOT / "exports" / "quiz.json" if a.scope else ROOT / "results" / v / "quiz.json"
        try:
            if a.play:
                if not path.exists():
                    raise FileNotFoundError("還沒有題目，請先出題")
                play(json.loads(path.read_text(encoding="utf-8")))
                continue
            print(f"[{v}] 出題中 …", flush=True)
            if a.scope:
                from scope import parse
                quiz = make_quiz(count=a.count, scope=[parse(x) for x in a.scope], seed=a.seed, numeric=a.numeric)
            else:
                quiz = make_quiz(v, a.count, a.topic, a.concept, seed=a.seed, numeric=a.numeric)
            path.parent.mkdir(exist_ok=True)
            path.write_text(json.dumps(quiz, ensure_ascii=False, indent=1), encoding="utf-8")
            path.with_suffix(".md").write_text(markdown(quiz), encoding="utf-8")
            print(f"[{v}] 完成：產生 {quiz['made']} 題，通過檢查 {quiz['passed_check']} 題，採用 {len(quiz['questions'])} 題")
            if quiz["pending"]:
                print(f"    有 {len(quiz['pending'])} 個重點因為內容不確定還沒出題，看 scope.py --pending")
        except Exception as e:
            failed = True
            print(f"[{v}] 失敗：{e}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
