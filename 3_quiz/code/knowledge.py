"""簡易版知識分層：一支影片 → 主題 → 概念 → 知識點（用 Gemini，一支影片約 1～4 次呼叫）。

    python 3_quiz/code/knowledge.py mit_1806_l01 ntu_cs_12        # 建立（已有就跳過，--force 重建）
    python 3_quiz/code/knowledge.py --list                        # 看已建立的主題與概念

輸入 results/<影片>/chunks.jsonl，輸出 results/<影片>/knowledge.json、knowledge.md。
片段先分類：teaching / class / admin / talk / uncertain；admin、talk 不進入分層，也不出題。

程式內使用：
    from knowledge import KnowledgeBase
    kb = KnowledgeBase.load("mit_1806_l01")
    kb.topic_tree()                 # 主題與概念樹
    kb.points_of_concept("c_01")    # 這個概念在哪幾分鐘
    kb.concepts_of_chunk("mit_1806_l01_004")
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(p) for p in ROOT.glob("*/code")]   # 各模組的程式可以互相 import
LABELS = ["teaching", "class", "admin", "talk", "uncertain"]
KINDS = ["definition", "example", "derivation", "comparison", "application"]
BATCH = 40            # 一次給 Gemini 幾個片段

SYSTEM = """You organise a lecture transcript into a knowledge structure. Use ONLY the numbered parts given.

Return JSON with:
- "labels": one entry for EVERY part: {"part": number, "label": one of teaching, class, admin, talk, uncertain}
  teaching = explains course content; class = interaction (asking students, exercises, student questions);
  admin = homework, exams, grading, course logistics, breaks; talk = small talk, off-topic; uncertain = cannot tell.
  Judge each part by what MOST of it is about. Do not label everything teaching without checking.
- "topics": consecutive stretches of the lecture about one thing, usually 3-15 minutes, in order. Each has
  "title", "first_part" (number of the part where it begins) and "concepts" (1-5 each). Topics do not overlap and
  together cover the whole lecture: do not skip the worked examples in the middle. A concept is something a student can be tested on. Each concept has
  "name", "original" (the term as used in the lecture language, "" if same), "importance" (3 = the few core ideas of the
  lecture, 2 = supporting, 1 = mentioned briefly) and "points".
  Each point is one fact the teacher actually states: "text" (one complete sentence that is true on its own: state the
  conditions, such as two or three unknowns, and never write "this matrix" or "these numbers"), "parts" (numbers of the
  parts that state it), "kind" (definition, example, derivation, comparison, application).
  "definition" only when a term is defined; worked numbers = example; steps or reasons = derivation;
  A versus B = comparison; when or how to use something = application.

Rules:
- No outside knowledge. Skip a fact if the parts do not state it. Do not use admin or talk parts for points.
- "Speech" is speech recognition: quietly correct obvious errors. "Screen"/"Slide" was read from the picture.
- One concept has one name. Reuse the exact name from "Already found" when the same concept appears again.
- Write title, name and text in Traditional Chinese (Taiwan). Keep formulas and code as they are."""

SCHEMA = {"type": "OBJECT", "required": ["labels", "topics"], "properties": {
    "labels": {"type": "ARRAY", "items": {"type": "OBJECT", "required": ["part", "label"], "properties": {
        "part": {"type": "INTEGER"}, "label": {"type": "STRING", "enum": LABELS}}}},
    "topics": {"type": "ARRAY", "items": {"type": "OBJECT", "required": ["title", "first_part", "concepts"], "properties": {
        "title": {"type": "STRING"}, "first_part": {"type": "INTEGER"},
        "concepts": {"type": "ARRAY", "items": {
            "type": "OBJECT", "required": ["name", "original", "importance", "points"], "properties": {
                "name": {"type": "STRING"}, "original": {"type": "STRING"}, "importance": {"type": "INTEGER"},
                "points": {"type": "ARRAY", "items": {
                    "type": "OBJECT", "required": ["text", "parts", "kind"], "properties": {
                        "text": {"type": "STRING"}, "parts": {"type": "ARRAY", "items": {"type": "INTEGER"}},
                        "kind": {"type": "STRING", "enum": KINDS}}}}}}}}}}}}


def mmss(t):
    return f"{int(t) // 60:02d}:{int(t) % 60:02d}"


def load_chunks(video):
    path = ROOT / "results" / video / "chunks.jsonl"
    if not path.exists():
        raise FileNotFoundError(f"找不到 {path}，請先用 pipeline.py 處理這支影片")
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def chunk_text(c, prev=None):
    """片段內容；畫面文字和前一段一樣時不重複送，省 token。"""
    out = [f"Speech: {c.get('speech_text', '')}"]
    for key, name in (("slide_text", "Slide"), ("vision_text", "Screen")):
        text = c.get(key) or ""
        if text and not (prev and prev.get(key) == text):
            out.append(f"{name}: {text[:800]}")
    return "\n".join(out)


def as_int(x, default=0):
    try:
        return int(x)
    except (TypeError, ValueError):
        return default


def key(name):
    """比對概念名稱用：忽略大小寫、空白和標點。"""
    return re.sub(r"[\W_]+", "", name.lower())


def is_chinese(text):
    return bool(re.search(r"[\u4e00-\u9fff]", text))


def ask(llm, chunks, batch, known, note=""):
    body = "\n\n".join(f"[Part {i + 1} | {mmss(chunks[i]['start'])}]\n"
                       + chunk_text(chunks[i], chunks[i - 1] if i > batch[0] else None) for i in batch)
    user = (f"Already found: {'、'.join(known) or '(none)'}\n\nLecture parts:\n\n{body}\n\n{note}"
            "Remember: title, name and text in Traditional Chinese (Taiwan), even when the lecture is in English.")
    for attempt in range(2):
        reply = llm.json(SYSTEM, user, SCHEMA)
        if "topics" not in reply:
            raise RuntimeError("Gemini 的回覆不是正確的 JSON，請再執行一次")
        texts = [str(p.get("text", "")) for t in reply["topics"] or [] for c in t.get("concepts") or []
                 for p in c.get("points") or []]
        if sum(not is_chinese(x) for x in texts) <= len(texts) * 0.2:
            break                                     # 寫成英文的太多就重問一次
    return reply


def gaps(chunks, labels, covered):
    """連續 4 段以上（約 3 分鐘）的講課內容完全沒有知識點 → 漏掉了。"""
    out, run = [], []
    for i in range(len(chunks) + 1):
        if i < len(chunks) and i not in covered and labels.get(i) not in ("admin", "talk"):
            run.append(i)
        else:
            if len(run) >= 4:
                out.append(run)
            run = []
    return out


def build(video, llm):
    chunks = load_chunks(video)
    labels, starts, concepts, names, raw = {}, {}, {}, {}, []

    def collect(reply, batch):
        for x in reply.get("labels") or []:
            n = as_int(x.get("part")) - 1
            if n in batch and x.get("label") in LABELS:
                labels[n] = x["label"]
        for t in reply["topics"] or []:
            got = []
            for c in t.get("concepts") or []:
                name, alias = str(c.get("name", "")).strip(), str(c.get("original", "")).strip()
                valid = []
                for p in c.get("points") or []:
                    # 只收這一批裡真的存在、而且不是行政或閒聊的片段
                    ns = sorted({n for n in (as_int(x) - 1 for x in p.get("parts") or [])
                                 if n in batch and labels.get(n) not in ("admin", "talk")})
                    if ns and str(p.get("text", "")).strip():
                        valid.append((ns, p))
                if not key(name) or not valid:
                    continue
                # 中文名或原文名相同就是同一個概念
                cid = names.get(key(name)) or (names.get(key(alias)) if key(alias) else None)
                if cid is None:
                    cid = f"c_{len(concepts) + 1:02d}"
                    concepts[cid] = {"id": cid, "name": name, "aliases": [], "importance": 0,
                                     "source": "ai", "reviewed": False}
                con = concepts[cid]
                for x in (name, alias):
                    if key(x):
                        if key(x) not in names:
                            if x != con["name"]:
                                con["aliases"].append(x)
                            names[key(x)] = cid
                con["importance"] = max(con["importance"], min(3, max(1, as_int(c.get("importance"), 1))))
                for ns, p in valid:
                    got.append(ns[0])
                    raw.append((ns, cid, p))
            if got:
                first = as_int(t.get("first_part")) - 1
                starts.setdefault(first if first in batch else min(got), str(t.get("title", "")).strip())

    n_batch = max(1, -(-len(chunks) // BATCH))          # 平均分批，避免最後一批只剩一兩段
    for b in range(n_batch):
        batch = range(b * len(chunks) // n_batch, (b + 1) * len(chunks) // n_batch)
        print(f"[{video}] 片段 {batch[0] + 1}～{batch[-1] + 1} / {len(chunks)} …", flush=True)
        collect(ask(llm, chunks, batch, [c["name"] for c in concepts.values()]), batch)
    for run in gaps(chunks, labels, {n for ns, _, _ in raw for n in ns}):
        print(f"[{video}] 補漏掉的片段 {run[0] + 1}～{run[-1] + 1} …", flush=True)
        collect(ask(llm, chunks, run, [c["name"] for c in concepts.values()]), run)

    # 主題由開始位置決定，不重疊；每個知識點歸到它所在時間的主題
    cuts = sorted(starts)
    raw.sort(key=lambda x: x[0])
    if raw:
        cuts[0] = min(cuts[0], raw[0][0][0])
    title = [starts[k] for k in sorted(starts)]
    topics, points, seen = [], [], set()
    for k, a in enumerate(cuts):
        b = cuts[k + 1] if k + 1 < len(cuts) else len(chunks)
        mine = [x for x in raw if a <= x[0][0] < b]
        if not mine:
            continue
        tid, ids = f"t_{len(topics) + 1:02d}", []
        for ns, cid, p in mine:
            text = p["text"].strip()
            if key(text) in seen:
                continue
            seen.add(key(text))
            if cid not in ids:
                ids.append(cid)
            points.append({"id": f"p_{len(points) + 1:03d}", "concept": cid, "topic": tid, "text": text,
                           "kind": p.get("kind") if p.get("kind") in KINDS else "definition",
                           "chunks": [chunks[n]["id"] for n in ns],
                           "start": chunks[ns[0]]["start"], "end": chunks[ns[0]]["end"]})
        if ids:
            topics.append({"id": tid, "lecture": video, "title": title[k], "start": chunks[a]["start"],
                           "end": chunks[b - 1]["end"], "chunks": [c["id"] for c in chunks[a:b]], "concepts": ids})
    data = {"lecture": {"id": video, "chunks": len(chunks)},
            "segments": [{"chunk": c["id"], "start": c["start"], "end": c["end"],
                          "label": labels.get(i, "uncertain"), "reviewed": False} for i, c in enumerate(chunks)],
            "topics": topics, "concepts": list(concepts.values()), "points": points}
    kb = KnowledgeBase(data)
    kb.save()
    return kb


class KnowledgeBase:
    def __init__(self, data):
        self.data = data
        self.video = data["lecture"]["id"]
        self.topics = {t["id"]: t for t in data["topics"]}
        self.concepts = {c["id"]: c for c in data["concepts"]}
        self.points = {p["id"]: p for p in data["points"]}

    @staticmethod
    def path(video):
        return ROOT / "results" / video / "knowledge.json"

    @classmethod
    def load(cls, video):
        p = cls.path(video)
        if not p.exists():
            raise FileNotFoundError(f"{video} 還沒有知識分層，請先執行 python 3_quiz/code/knowledge.py {video}")
        return cls(json.loads(p.read_text(encoding="utf-8")))

    def topic_tree(self):
        return [{**{k: t[k] for k in ("id", "title", "start", "end")},
                 "concepts": [{**self.concepts[c], "points": [p for p in self.points.values()
                                                              if p["concept"] == c and p["topic"] == t["id"]]}
                              for c in t["concepts"]]} for t in self.data["topics"]]

    def points_of_concept(self, concept_id):
        return [p for p in self.points.values() if p["concept"] == concept_id]

    def concepts_of_chunk(self, chunk_id):
        ids = dict.fromkeys(p["concept"] for p in self.points.values() if chunk_id in p["chunks"])
        return [self.concepts[i] for i in ids]

    def save(self):
        p = self.path(self.video)
        p.write_text(json.dumps(self.data, ensure_ascii=False, indent=1), encoding="utf-8")
        p.with_suffix(".md").write_text(self.markdown(), encoding="utf-8")

    def markdown(self):
        count = {k: sum(s["label"] == k for s in self.data["segments"]) for k in LABELS}
        L = [f"# {self.video} 知識分層", "", f"{len(self.topics)} 個主題、{len(self.concepts)} 個概念、{len(self.points)} 個知識點",
             "", "片段分類：" + "、".join(f"{k} {v}" for k, v in count.items()), ""]
        for t in self.topic_tree():
            L += [f"## {t['id']} {t['title']}（{mmss(t['start'])}～{mmss(t['end'])}）", ""]
            for c in t["concepts"]:
                alias = f"（{'、'.join(c['aliases'])}）" if c["aliases"] else ""
                L.append(f"- **{c['id']} {c['name']}**{alias} 重要度 {c['importance']}")
                mark = {"pending": "（待確認，先不出題）", "off": "（不用考）"}
                L += [f"    - {mmss(p['start'])} [{p['kind']}] {p['text']}{mark.get(p.get('status'), '')}" for p in c["points"]]
            L.append("")
        return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("videos", nargs="*")
    ap.add_argument("--force", action="store_true", help="已經有也重建（概念編號會改變，舊題目要重出）")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.list:
        for p in sorted((ROOT / "results").glob("*/knowledge.json")):
            print(KnowledgeBase.load(p.parent.name).markdown())
        return
    if not a.videos:
        ap.error("請給影片名稱，例如 mit_1806_l01")
    llm, failed = None, False
    for v in a.videos:
        if KnowledgeBase.path(v).exists() and not a.force:
            print(f"[{v}] 已經有知識分層，跳過")
            continue
        try:
            if llm is None:
                from rag import Gemini, load_settings
                llm = Gemini(load_settings(ROOT / "settings.json")["gemini_model"])
            kb = build(v, llm)
            print(f"[{v}] 完成：{len(kb.topics)} 個主題、{len(kb.concepts)} 個概念、{len(kb.points)} 個知識點")
        except Exception as e:
            failed = True
            print(f"[{v}] 失敗：{e}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
