"""簡易版出題：從知識分層挑知識點，出四選一選擇題，並自動檢查答案。

    python 3_quiz/code/quiz.py mit_1806_l01 --count 10            # 出 10 題
    python 3_quiz/code/quiz.py mit_1806_l01 --topic t_02          # 只考某個主題（--concept c_03 只考某個概念）
    python 3_quiz/code/quiz.py mit_1806_l01 --play                # 在命令列作答，看弱點

需要先跑 knowledge.py。輸出 results/<影片>/quiz.json、quiz.md（每次出題會覆蓋）。
檢查方式：出完題後 Gemini 檢查兩次。第一次看影片內容重做，答案要相同；第二次只看題目審題，
刪掉「看不懂在問什麼、不只一個答案、太簡單」的題目。刪掉的題目和原因會列在 quiz.md 最後。

程式內使用：
    from quiz import make_quiz, grade
    quiz = make_quiz("mit_1806_l01", count=5, topic="t_02")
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
- Test understanding, not wording: ask why, what happens if, compare, or work out a small case when the lecture
  text supports it. Do not make a question whose answer is obvious or only repeats the words of the question.
- "level": 記憶 (recall), 理解 (understand) or 應用 (apply), judged from the question you wrote.
- "correct" is the right answer. "wrong" is exactly 3 answers that are clearly wrong but plausible, similar in
  length and style to the correct one. No "all of the above" or "none of the above".
- "explanation": 1-2 sentences on why the answer is right, based on the lecture text.
- If an item is too trivial, unclear, or cannot give one clearly right answer, leave it out.
- Traditional Chinese (Taiwan). Keep formulas, code and original terms as they are."""

CHECK = """You check multiple-choice questions against lecture text. For each question, solve it yourself using the
lecture text, then return "answer": the index (0-3) of the right option, or -1 if no option is right, more than one
is right, the lecture text does not support an answer, or the question is unclear on its own."""

BLIND = """You are a strict exam reviewer. You see only the questions, like a student in an exam. For each question return:
- "right_options": the indexes (0-3) of EVERY option that is correct or could reasonably be defended as correct.
  Consider missing conditions: "the graph of one linear equation" is a line in 2D and a plane in 3D, so both count.
- "standalone": false if the question refers to something not shown (a certain example, matrix, picture or remark).
- "trivial": true if it can be answered without knowing the subject, or only asks about wording."""


def _obj(**props):
    return {"type": "OBJECT", "required": list(props), "properties": props}


INT, STR = {"type": "INTEGER"}, {"type": "STRING"}
MAKE_SCHEMA = _obj(questions={"type": "ARRAY", "items": _obj(
    item=INT, question=STR, correct=STR, wrong={"type": "ARRAY", "items": STR}, explanation=STR,
    level={"type": "STRING", "enum": LEVELS})})
BLIND_SCHEMA = _obj(reviews={"type": "ARRAY", "items": _obj(
    question=INT, right_options={"type": "ARRAY", "items": INT}, standalone={"type": "BOOLEAN"},
    trivial={"type": "BOOLEAN"})})
CHECK_SCHEMA = _obj(answers={"type": "ARRAY", "items": _obj(question=INT, answer=INT)})


def pick_points(kb, count, topic=None, concept=None, rng=random):
    """重要的概念優先，而且先讓每個概念各出一題，再出第二題。"""
    groups = {}
    for p in kb.points.values():
        if (topic and p["topic"] != topic) or (concept and p["concept"] != concept):
            continue
        groups.setdefault(p["concept"], []).append(p)
    for g in groups.values():
        rng.shuffle(g)
    order = list(groups)
    rng.shuffle(order)
    order.sort(key=lambda c: -kb.concepts[c]["importance"])
    out = []
    while len(out) < count and any(groups.values()):
        for c in order:
            if groups[c] and len(out) < count:
                out.append(groups[c].pop())
    return out


def make_quiz(video, count=10, topic=None, concept=None, llm=None, seed=None):
    kb = KnowledgeBase.load(video)
    if topic and topic not in kb.topics:
        raise ValueError(f"沒有主題 {topic}，可用：{', '.join(kb.topics)}")
    if concept and concept not in kb.concepts:
        raise ValueError(f"沒有概念 {concept}")
    rng = random.Random(seed)
    # 多挑一些，檢查時刪掉的才有得補
    points = pick_points(kb, count * 2, topic, concept, rng)
    if not points:
        raise ValueError("這個範圍沒有可以出題的知識點")
    if llm is None:
        from rag import Gemini, load_settings
        llm = Gemini(load_settings(ROOT / "settings.json")["gemini_model"])
    chunks = {c["id"]: c for c in load_chunks(video)}

    def source(p):
        return "\n".join(chunk_text(chunks[i]) for i in p["chunks"][:3] if i in chunks)

    body = "\n\n".join(f"[Item {n}]\nConcept: {kb.concepts[p['concept']]['name']}\nFact: {p['text']}\n"
                       f"Lecture text:\n{source(p)}" for n, p in enumerate(points, 1))
    questions, seen, rejected = [], set(), []
    for q in llm.json(MAKE, body, MAKE_SCHEMA).get("questions") or []:
        n = q.get("item")
        wrong = [str(w).strip() for w in q.get("wrong") or []]
        correct = str(q.get("correct", "")).strip()
        options = [correct] + wrong
        if not isinstance(n, int) or not 1 <= n <= len(points) or n in seen:
            continue
        if len(options) != 4 or len(set(options)) != 4 or not all(options) or not str(q.get("question", "")).strip():
            continue
        seen.add(n)
        rng.shuffle(options)
        p = points[n - 1]
        questions.append({"question": q["question"].strip(), "options": options, "answer": options.index(correct),
                          "explanation": str(q.get("explanation", "")).strip(), "level": q.get("level") if q.get("level") in LEVELS else "記憶",
                          "topic_id": p["topic"], "topic": kb.topics[p["topic"]]["title"],
                          "concept_id": p["concept"], "concept": kb.concepts[p["concept"]]["name"],
                          "point_id": p["id"], "chunk_ids": p["chunks"], "start": p["start"], "end": p["end"],
                          "time": f"{mmss(p['start'])}-{mmss(p['end'])}"})
    made = len(questions)
    if made:
        body = "\n\n".join(f"[Question {n}]\nLecture text:\n{source(kb.points[q['point_id']])}\n\n{q['question']}\n"
                           + "\n".join(f"{i}. {o}" for i, o in enumerate(q["options"]))
                           for n, q in enumerate(questions, 1))
        reply = llm.json(CHECK, body, CHECK_SCHEMA).get("answers") or []
        solved = {a.get("question"): a.get("answer") for a in reply}
        body = "\n\n".join(f"[Question {n}]\n{q['question']}\n" + "\n".join(f"{i}. {o}" for i, o in enumerate(q["options"]))
                           for n, q in enumerate(questions, 1))
        blind = {r.get("question"): r for r in llm.json(BLIND, body, BLIND_SCHEMA).get("reviews") or []}
        kept = []
        for n, q in enumerate(questions, 1):
            r = blind.get(n)
            why = ("看影片內容重做，答案不同" if solved.get(n) != q["answer"] else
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
    order = {p["id"]: i for i, p in enumerate(points)}          # 保留重要概念優先的順序
    questions.sort(key=lambda q: order[q["point_id"]])
    questions = sorted(questions[:count], key=lambda q: q["start"])
    questions = [{"id": f"q_{n:02d}", **q} for n, q in enumerate(questions, 1)]
    return {"video": video, "scope": {"topic": topic, "concept": concept}, "requested": count,
            "made": made, "passed_check": passed, "questions": questions, "rejected": rejected}


def grade(quiz, answers):
    """answers：{題號: 選的選項（0～3）}；沒作答算錯。"""
    detail, stat = [], {}
    for q in quiz["questions"]:
        ok = answers.get(q["id"]) == q["answer"]
        detail.append({"id": q["id"], "correct": ok, "chosen": answers.get(q["id"]), "answer": q["answer"]})
        s = stat.setdefault(q["concept_id"], {"concept_id": q["concept_id"], "concept": q["concept"],
                                              "topic": q["topic"], "total": 0, "wrong": 0, "review": []})
        s["total"] += 1
        if not ok:
            s["wrong"] += 1
            s["review"].append({"start": q["start"], "end": q["end"], "time": q["time"]})
    weak = sorted((s for s in stat.values() if s["wrong"]), key=lambda s: (-s["wrong"] / s["total"], -s["wrong"]))
    return {"video": quiz["video"], "score": sum(d["correct"] for d in detail), "total": len(detail),
            "detail": detail, "weak": weak}


def markdown(quiz):
    L = [f"# {quiz['video']} 測驗", "",
         f"要求 {quiz['requested']} 題；產生 {quiz['made']} 題，通過檢查 {quiz['passed_check']} 題，採用 {len(quiz['questions'])} 題", ""]
    for q in quiz["questions"]:
        L += [f"## {q['id']}（{q['level']}）{q['question']}", ""]
        L += [f"- {'ABCD'[i]}. {o}" + ("  ← 答案" if i == q["answer"] else "") for i, o in enumerate(q["options"])]
        L += ["", f"解析：{q['explanation']}", "", f"主題：{q['topic']}；概念：{q['concept']}；影片 {q['time']}", ""]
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
        print("答對了！" if answers.get(q["id"]) == q["answer"] else f"正確答案是 {'ABCD'[q['answer']]}。", q["explanation"])
    r = grade(quiz, answers)
    print(f"\n得分：{r['score']} / {r['total']}")
    for w in r["weak"]:
        print(f"   建議複習「{w['concept']}」：影片 {'、'.join(x['time'] for x in w['review'])}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("videos", nargs="+")
    ap.add_argument("--count", type=int, default=10)
    ap.add_argument("--topic")
    ap.add_argument("--concept")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--play", action="store_true", help="用已經出好的題目作答，不呼叫 Gemini")
    a = ap.parse_args()
    failed = False
    for v in a.videos:
        path = ROOT / "results" / v / "quiz.json"
        try:
            if a.play:
                if not path.exists():
                    raise FileNotFoundError("還沒有題目，請先出題")
                play(json.loads(path.read_text(encoding="utf-8")))
                continue
            print(f"[{v}] 出題中 …", flush=True)
            quiz = make_quiz(v, a.count, a.topic, a.concept, seed=a.seed)
            path.write_text(json.dumps(quiz, ensure_ascii=False, indent=1), encoding="utf-8")
            path.with_suffix(".md").write_text(markdown(quiz), encoding="utf-8")
            print(f"[{v}] 完成：產生 {quiz['made']} 題，通過檢查 {quiz['passed_check']} 題，採用 {len(quiz['questions'])} 題")
        except Exception as e:
            failed = True
            print(f"[{v}] 失敗：{e}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
