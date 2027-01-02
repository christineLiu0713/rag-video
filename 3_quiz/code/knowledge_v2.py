"""知識分層 v2：程式負責切主題、算時間、控制名額；Gemini 負責看懂內容（取名、概念、知識點、哪些是核心）。

    python 3_quiz/code/knowledge_v2.py mit_1806_l01              # 建立，存成 knowledge_v2.json / .md（不動舊版）
    python 3_quiz/code/knowledge_v2.py mit_1806_l01 --topics     # 只看主題切在哪裡，不呼叫 Gemini
    python 3_quiz/code/knowledge_v2.py mit_1806_l01 --compare 3  # 新舊版各跑 3 次，比較穩定度（第一次新版存成 v2）
    python 3_quiz/code/knowledge_v2.py mit_1806_l01 --use        # 確定要用：換成正式的 knowledge.json（舊的備份成 knowledge_v1.json）

和 v1 的差別：
  主題    BGE-M3 向量切分：讓每個主題裡的片段意思最接近，平均約 5 分鐘一個；同一支影片每次結果相同
  重要度  全部概念整理好後，Gemini 一次看完整份清單挑核心與次要（各最多 30%）；
          核心 3、一般 2、次要 1，但次要的如果講得比一半的概念久，拉回 2
  合併    BGE-M3 找出名稱很像的概念，幾乎一樣的直接合併，其他由 Gemini 在同一次呼叫裡決定
  文字    程式修正常見錯字、統一用詞；混進外文字的句子在挑核心那次呼叫裡一起改寫
  Gemini  溫度 0、固定 seed；漏掉的片段集中成一次補問
"""
import argparse
import itertools
import json
import re
import shutil
import sys
from pathlib import Path

import numpy as np

import knowledge as v1
from knowledge import KINDS, LABELS, ROOT, KnowledgeBase, as_int, chunk_text, gaps, is_chinese, key, load_chunks, mmss

TOPIC_MIN = 5              # 平均幾分鐘一個主題
SHORT, LONG = 120, 600     # 主題盡量不短於 2 分鐘、不長於 10 分鐘
BATCH = 45                 # 一次最多給 Gemini 幾個片段（不會把一個主題切成兩半）
MERGE, MAYBE = 0.92, 0.80  # 概念名稱相似度：以上直接合併／以上交給 Gemini 判斷
QUOTA = 0.3                # 核心、次要各最多占幾成

SYSTEM = """You organise a lecture transcript into a knowledge structure. Use ONLY the numbered parts given.
The parts are already grouped into topics. Do not change the grouping.

Return JSON with:
- "labels": one entry for EVERY part: {"part": number, "label": one of teaching, class, admin, talk, uncertain}
  teaching = explains course content; class = interaction (asking students, exercises, student questions);
  admin = homework, exams, grading, course logistics, breaks; talk = small talk, off-topic; uncertain = cannot tell.
  Judge each part by what MOST of it is about. Do not label everything teaching without checking: a part that mainly
  introduces the course, the textbook, the web site or the schedule is admin, even at the very beginning.
- "topics": one entry for EVERY topic: "topic" (its number), "title" (short, specific, different from the other titles
  and not the same as a concept name) and "concepts" (1-4). A concept is something a student can be tested on. Each has
  "name", "original" (the term as used in the lecture language, "" if same) and "points". Each point is one fact the
  teacher actually states: "text" (one complete sentence that is true on its own: state the conditions, never write
  "this matrix" or "these numbers"), "parts" (numbers of the parts that state it), "kind":
  definition = a term is defined; example = worked numbers; derivation = steps or reasons; comparison = A versus B;
  application = when or how to use something.

Rules:
- No outside knowledge. Skip a fact if the parts do not state it. Do not use admin or talk parts for points.
- "Speech" is speech recognition: quietly correct obvious errors. "Screen"/"Slide" was read from the picture.
- A concept name is a specific term from the lecture (for example "call by value"), never a vague label such as
  "characteristics of X", "features" or "introduction". Put each point under the concept that the point itself is about.
- When the lecture contrasts two or more ideas (for example stack / queue, or supervised / unsupervised learning),
  each one is its OWN concept with its own points; do not put one of them under a more general concept.
- Taiwan terms, used the same way everywhere: matrix row = 列, matrix column = 行 (never 欄), row vector = 列向量,
  column vector = 行向量, picture = 圖像, function = 函式. Never mix in words from other languages except English terms.
- Cover the whole lecture: normally every teaching part supports at least one point.
- One concept has one name. Reuse the exact name from "Already found" when the same concept appears again.
- Write title, name and text in Traditional Chinese (Taiwan). Keep formulas and code as they are."""

REVIEW = """You review the list of concepts found in ONE lecture. You see all of them at once, with how long each was taught
and the facts the teacher stated. Decide three things:
- "core": the numbers of the concepts a student must remember if they can remember only a few, most important first.
  Prefer ideas that the rest of the lecture is built on, even if they were explained briefly. Respect the given maximum.
- "minor": the numbers of the concepts that are side remarks, background or details. Respect the given maximum.
- "same": the numbers of the listed pairs whose two names mean the SAME concept. Opposites, siblings, or a part and its
  whole are NOT the same.
- "fixes": only for the facts listed under "Garbled" (they contain a wrong or foreign word): the same fact rewritten as
  a correct sentence in Traditional Chinese (Taiwan), changing nothing else."""

INT, STR = {"type": "INTEGER"}, {"type": "STRING"}


def _obj(**props):
    return {"type": "OBJECT", "required": list(props), "properties": props}


def _list(item):
    return {"type": "ARRAY", "items": item}


SCHEMA = _obj(
    labels=_list(_obj(part=INT, label={"type": "STRING", "enum": LABELS})),
    topics=_list(_obj(topic=INT, title=STR, concepts=_list(_obj(name=STR, original=STR, points=_list(
        _obj(text=STR, parts=_list(INT), kind={"type": "STRING", "enum": KINDS})))))))


REVIEW_SCHEMA = _obj(core=_list(INT), minor=_list(INT), same=_list(INT), fixes=_list(_obj(fact=INT, text=STR)))


# 中文裡不該出現的外文字母（英文、希臘字母和數學符號不算）
ODD = re.compile(r"[\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u024f\u0400-\u052f\u0e00-\u0e7f\u3040-\u30ff\uac00-\ud7af]")


def clean(x):
    """修正 Gemini 常見的錯字，並統一矩陣用詞（column 一律寫「行」）。"""
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items()}
    if isinstance(x, list):
        return [clean(v) for v in x]
    if not isinstance(x, str):
        return x
    x = re.sub(r"麵(?![包粉條食團店])", "面", x).replace("係統", "系統").replace("圖象", "圖像")
    x = x.replace("欄向量", "行向量")
    if "矩陣" in x or "向量" in x:
        x = re.sub(r"(第[一二三四五六七八九十\dn]+|每一|各|某一|這些|三個|兩個)欄(?!位)", r"\1行", x)
    return x


class KnowledgeV2(KnowledgeBase):
    @staticmethod
    def path(video):
        return ROOT / "results" / video / "knowledge_v2.json"

    def markdown(self):
        text = super().markdown()
        maybe = self.data.get("similar_concepts") or []
        if maybe:
            text += "\n## 名稱很像、判斷為不同的概念（可人工確認）\n\n" + "\n".join(
                f"- {a} ／ {b}（相似度 {s:.2f}）" for a, b, s in maybe) + "\n"
        return text


class Counter:
    """包住 Gemini：固定溫度與 seed，並計算呼叫次數。"""

    def __init__(self, llm, **fixed):
        self.llm, self.fixed, self.calls = llm, fixed, 0

    def json(self, system, user, schema=None):
        self.calls += 1
        return self.llm.json(system, user, schema, **self.fixed)


def load_embedder():
    import torch
    from sentence_transformers import SentenceTransformer
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"載入 BGE-M3（{device}）…", flush=True)
    model = SentenceTransformer("BAAI/bge-m3", device=device)
    return lambda texts: np.asarray(model.encode(texts, normalize_embeddings=True, show_progress_bar=False))


def split_topics(chunks, X):
    """動態規劃：切成固定數量的連續區段，讓每段內的向量最集中。回傳每個主題 [起, 迄)。"""
    n = len(chunks)
    start, end = [c["start"] for c in chunks], [c["end"] for c in chunks]
    k = min(n, max(1, round((end[-1] - start[0]) / 60 / TOPIC_MIN)))
    total = np.vstack([np.zeros(X.shape[1]), np.cumsum(np.asarray(X, dtype=np.float64), axis=0)])

    def cost(a, b):
        sec = end[b - 1] - start[a]
        return (b - a) - np.linalg.norm(total[b] - total[a]) + (3 if sec < SHORT else 0) + (3 if sec > LONG else 0)

    costs = {(a, b): cost(a, b) for a in range(n) for b in range(a + 1, n + 1)}
    best, back = [[float("inf")] * (n + 1) for _ in range(k + 1)], [[0] * (n + 1) for _ in range(k + 1)]
    best[0][0] = 0
    for j in range(1, k + 1):
        for b in range(j, n + 1):
            for a in range(j - 1, b):
                c = best[j - 1][a] + costs[a, b]
                if c < best[j][b] - 1e-9:
                    best[j][b], back[j][b] = c, a
    out, b = [], n
    for j in range(k, 0, -1):
        out.append((back[j][b], b))
        b = back[j][b]
    return out[::-1]


def batches(spans):
    """把相鄰的主題合成一批，每批不超過 BATCH 段。"""
    out = []
    for t, (a, b) in enumerate(spans):
        if out and b - spans[out[-1][0]][0] <= BATCH:
            out[-1].append(t)
        else:
            out.append([t])
    return out


def ask(llm, chunks, spans, groups, known):
    """groups：[(主題編號, [片段編號])]"""
    body, prev = [], None
    for t, ids in groups:
        body.append(f"=== Topic {t + 1} ===")
        for i in ids:
            body.append(f"[Part {i + 1} | {mmss(chunks[i]['start'])}]\n"
                        + chunk_text(chunks[i], chunks[i - 1] if prev == i - 1 else None))
            prev = i
    user = (f"Already found: {'、'.join(known) or '(none)'}\n\nLecture parts:\n\n" + "\n\n".join(body)
            + "\n\nRemember: title, name and text in Traditional Chinese (Taiwan), even when the lecture is in English.")
    for attempt in range(2):
        reply = clean(llm.json(SYSTEM, user + ("\nYour last answer was not in Traditional Chinese." if attempt else ""), SCHEMA))
        if "topics" not in reply:
            raise RuntimeError("Gemini 的回覆不是正確的 JSON，請再執行一次")
        texts = [str(p.get("text", "")) for t in reply["topics"] or [] for c in t.get("concepts") or []
                 for p in c.get("points") or []]
        if sum(not is_chinese(x) for x in texts) <= len(texts) * 0.2:
            break
    return reply


def contrast(a, b):
    """只換掉中間幾個字的名稱（列觀點／行觀點、程序導向／物件導向）通常是對照的兩個概念，不能合併。"""
    a, b = key(a), key(b)
    p = 0
    while p < min(len(a), len(b)) and a[p] == b[p]:
        p += 1
    s = 0
    while s < min(len(a), len(b)) - p and a[-1 - s] == b[-1 - s]:
        s += 1
    return p + s > 0 and len(a) > p + s and len(b) > p + s


def merge(concepts, points, a, b):
    """把概念 b 併進 a。"""
    concepts[a]["aliases"] += [x for x in dict.fromkeys([concepts[b]["name"], *concepts[b]["aliases"]])
                               if x not in concepts[a]["aliases"] and x != concepts[a]["name"]]
    for p in points:
        if p["concept"] == b:
            p["concept"] = a
    del concepts[b]


def merge_same(concepts, points, embed):
    """名稱幾乎一樣的直接合併；回傳其他名稱很像、要再判斷的 [(概念, 概念, 相似度)]。"""
    ids = list(concepts)
    if len(ids) < 2:
        return []
    X = embed([concepts[c]["name"] for c in ids])
    sim, maybe = X @ X.T, []
    for s, i, j in sorted(((float(sim[i, j]), i, j) for i, j in itertools.combinations(range(len(ids)), 2)),
                          key=lambda x: (-x[0], x[1], x[2])):
        if s < MAYBE:
            break
        a, b = ids[i], ids[j]
        if a not in concepts or b not in concepts:
            continue
        if s >= MERGE and not contrast(concepts[a]["name"], concepts[b]["name"]):
            merge(concepts, points, a, b)
        else:
            maybe.append((a, b, round(s, 3)))
    return [x for x in maybe if x[0] in concepts and x[1] in concepts]


def measure(concepts, points, chunks):
    dur = {c["id"]: c["end"] - c["start"] for c in chunks}
    for c, con in concepts.items():
        mine = [p for p in points if p["concept"] == c]
        con["stats"] = {"seconds": round(sum(dur[i] for i in {i for p in mine for i in p["chunks"]})),
                        "points": len(mine), "topics": len({p["topic"] for p in mine})}


def review(llm, concepts, points, maybe, titles, source):
    """Gemini 一次看完全部概念，決定核心、次要、哪些其實是同一個；名額和時間由程式把關。"""
    ids = list(concepts)
    most = max(1, round(len(ids) * QUOTA))
    lines = [f"This lecture has {len(ids)} concepts. At most {most} core and at most {most} minor.", ""]
    for n, c in enumerate(ids, 1):
        con, mine = concepts[c], [p for p in points if p["concept"] == c]
        where = "、".join(dict.fromkeys(titles.get(int(p["topic"][2:]) - 1, "") for p in mine))
        alias = f"（{'、'.join(con['aliases'])}）" if con["aliases"] else ""
        lines.append(f"[{n}] {con['name']}{alias} | {con['stats']['seconds'] / 60:.1f} min | topics: {where}")
        lines += [f"    - {p['text']}" for p in mine]
    lines += ["", "Pairs:"] + [f"({n}) {concepts[a]['name']} / {concepts[b]['name']}" for n, (a, b, _) in enumerate(maybe, 1)]
    if not maybe:
        lines.append("(none)")
    garbled = [p for p in points if any(ch not in source for ch in ODD.findall(p["text"]))]
    if garbled:
        lines += ["", "Garbled:"] + [f"<{n}> {p['text']}" for n, p in enumerate(garbled, 1)]
    reply = llm.json(REVIEW, "\n".join(lines), REVIEW_SCHEMA)
    if "core" not in reply:
        raise RuntimeError("Gemini 沒有回傳重要度，請再執行一次")

    for x in reply.get("fixes") or []:
        n, text = as_int(x.get("fact")), clean(str(x.get("text", "")).strip())
        if 1 <= n <= len(garbled) and is_chinese(text) and not ODD.search(text) \
                and 0.5 < len(text) / len(garbled[n - 1]["text"]) < 1.6:
            garbled[n - 1]["text"] = text

    def pick(name):
        got = [as_int(x) for x in reply.get(name) or []]
        return list(dict.fromkeys(ids[n - 1] for n in got if 1 <= n <= len(ids)))

    core = pick("core")[:most]
    minor = [c for c in pick("minor") if c not in core][:most]
    middle = sorted(concepts[c]["stats"]["seconds"] for c in ids)[len(ids) // 2]
    for c in ids:
        long = concepts[c]["stats"]["seconds"] >= middle
        concepts[c]["importance"] = 3 if c in core else 1 if c in minor and not long else 2
    same = {as_int(x) for x in reply.get("same") or []}
    left = []
    for n, (a, b, s) in enumerate(maybe, 1):
        if a not in concepts or b not in concepts or a == b:
            continue
        if n in same:
            concepts[a]["importance"] = max(concepts[a]["importance"], concepts[b]["importance"])
            merge(concepts, points, a, b)
        else:
            left.append((a, b, s))
    return [[concepts[a]["name"], concepts[b]["name"], s] for a, b, s in left if a in concepts and b in concepts]


def build(video, llm, embed, quiet=False):
    chunks = load_chunks(video)
    spans = split_topics(chunks, embed([c["combined_text"] for c in chunks]))
    topic_of = {i: t for t, (a, b) in enumerate(spans) for i in range(a, b)}
    labels, titles, concepts, names, raw = {}, {}, {}, {}, []

    def collect(reply, allowed):
        for x in reply.get("labels") or []:
            n = as_int(x.get("part")) - 1
            if n in allowed and x.get("label") in LABELS:
                labels.setdefault(n, x["label"])
        for t in reply["topics"] or []:
            title = str(t.get("title", "")).strip()
            if title:
                titles.setdefault(as_int(t.get("topic")) - 1, title)
            for c in t.get("concepts") or []:
                name, alias = str(c.get("name", "")).strip(), str(c.get("original", "")).strip()
                valid = []
                for p in c.get("points") or []:
                    ns = sorted({n for n in (as_int(x) - 1 for x in p.get("parts") or [])
                                 if n in allowed and labels.get(n) not in ("admin", "talk")})
                    if ns and str(p.get("text", "")).strip():
                        valid.append((ns, p))
                if not key(name) or not valid:
                    continue
                cid = names.get(key(name)) or (names.get(key(alias)) if key(alias) else None)
                if cid is None:
                    cid = f"c_{len(concepts) + 1:02d}"
                    concepts[cid] = {"id": cid, "name": name, "aliases": [], "importance": 0,
                                     "source": "ai", "reviewed": False}
                for x in (name, alias):
                    if key(x) and key(x) not in names:
                        names[key(x)] = cid
                        if x != concepts[cid]["name"]:
                            concepts[cid]["aliases"].append(x)
                raw.extend((ns, cid, p) for ns, p in valid)

    def known():
        return [c["name"] for c in concepts.values()]

    for group in batches(spans):
        ids = [(t, list(range(*spans[t]))) for t in group]
        allowed = {i for _, x in ids for i in x}
        if not quiet:
            print(f"[{video}] 主題 {group[0] + 1}～{group[-1] + 1} / {len(spans)} …", flush=True)
        collect(ask(llm, chunks, spans, ids, known()), allowed)
    missed = [i for run in gaps(chunks, labels, {n for ns, _, _ in raw for n in ns}) for i in run]
    if missed:
        if not quiet:
            print(f"[{video}] 補漏掉的 {len(missed)} 個片段 …", flush=True)
        for k in range(0, len(missed), BATCH):
            part = missed[k:k + BATCH]
            ids = [(t, list(g)) for t, g in itertools.groupby(part, key=topic_of.get)]
            collect(ask(llm, chunks, spans, ids, known()), set(part))

    raw.sort(key=lambda x: x[0])
    points, seen = [], set()
    for ns, cid, p in raw:
        text = str(p["text"]).strip()
        if key(text) in seen:
            continue
        seen.add(key(text))
        points.append({"id": "", "concept": cid, "topic": f"t_{topic_of[ns[0]] + 1:02d}", "text": text,
                       "kind": p.get("kind") if p.get("kind") in KINDS else "definition",
                       "chunks": [chunks[n]["id"] for n in ns], "start": chunks[ns[0]]["start"], "end": chunks[ns[0]]["end"]})
    concepts = {c: x for c, x in concepts.items() if any(p["concept"] == c for p in points)}
    source = "".join(c["combined_text"] for c in chunks)
    maybe = merge_same(concepts, points, embed)
    measure(concepts, points, chunks)
    similar = review(llm, concepts, points, maybe, titles, source) if concepts else []
    measure(concepts, points, chunks)
    # 編號依出現順序重排
    new = {c: f"c_{i:02d}" for i, c in enumerate(dict.fromkeys(p["concept"] for p in points), 1)}
    concepts = {new[c]: {**concepts[c], "id": new[c]} for c in new}
    for i, p in enumerate(points, 1):
        p["id"], p["concept"] = f"p_{i:03d}", new[p["concept"]]
    topics = []
    for t, (a, b) in enumerate(spans):
        tid = f"t_{t + 1:02d}"
        ids = list(dict.fromkeys(p["concept"] for p in points if p["topic"] == tid))
        topics.append({"id": tid, "lecture": video, "title": titles.get(t) or "（未命名）", "start": chunks[a]["start"],
                       "end": chunks[b - 1]["end"], "chunks": [c["id"] for c in chunks[a:b]], "concepts": ids})
    return KnowledgeV2({"lecture": {"id": video, "chunks": len(chunks), "version": 2},
                        "segments": [{"chunk": c["id"], "start": c["start"], "end": c["end"],
                                      "label": labels.get(i, "uncertain"), "reviewed": False} for i, c in enumerate(chunks)],
                        "topics": topics, "concepts": list(concepts.values()), "points": points,
                        "similar_concepts": similar})


def average(values):
    values = list(values)
    return sum(values) / len(values) if values else 1.0


def stability(runs, embed):
    """每兩次之間的一致程度（1 = 完全相同）。"""
    def jaccard(a, b):
        return len(a & b) / len(a | b) if a | b else 1.0

    cuts = [{t["start"] for t in k.data["topics"]} for k in runs]
    names = [[c["name"] for c in k.data["concepts"]] for k in runs]
    vec = [embed(n) if n else None for n in names]
    imp = [{key(c["name"]): c["importance"] for c in k.data["concepts"]} for k in runs]
    pairs = list(itertools.combinations(range(len(runs)), 2))

    def meaning(i, j):
        if vec[i] is None or vec[j] is None:
            return 0.0
        s = vec[i] @ vec[j].T
        return float((s.max(axis=1).mean() + s.max(axis=0).mean()) / 2)

    same = [average(imp[i][n] == imp[j][n] for n in imp[i].keys() & imp[j].keys()) for i, j in pairs
            if imp[i].keys() & imp[j].keys()]
    return {"主題切點相同": average(jaccard(cuts[i], cuts[j]) for i, j in pairs),
            "概念名稱相同": average(jaccard({key(x) for x in names[i]}, {key(x) for x in names[j]}) for i, j in pairs),
            "概念意思相近": average(meaning(i, j) for i, j in pairs),
            "同名概念的重要度相同": average(same) if same else 0.0}


def compare(video, gemini, embed, times, new_only=False):
    save, KnowledgeBase.save = KnowledgeBase.save, lambda self: None      # 比較時不存檔，避免蓋掉正式結果
    rows = {}
    try:
        for name, fixed, make in (() if new_only else (("舊版", {}, lambda c: v1.build(video, c)),)) + (
                                  ("新版", {"temperature": 0, "seed": 7}, lambda c: build(video, c, embed)),):
            runs, calls = [], 0
            for n in range(times):
                print(f"— {name} 第 {n + 1} / {times} 次", flush=True)
                counter = Counter(gemini, **fixed)
                runs.append(make(counter))
                print("   " + "、".join(f"{c['name']}{c['importance']}" for c in runs[-1].data["concepts"]), flush=True)
                calls += counter.calls
            rows[name] = {**stability(runs, embed), "平均呼叫次數": calls / times,
                          "平均概念數": average(len(k.concepts) for k in runs),
                          "平均知識點數": average(len(k.points) for k in runs)}
    finally:
        KnowledgeBase.save = save
    runs[0].save()                                     # 新版第一次的結果存成 knowledge_v2，不用再跑一次
    lines = [f"# {video} 新舊版穩定度（各跑 {times} 次）", "", "| 項目 | " + " | ".join(rows) + " |", "|---" * (len(rows) + 1) + "|"]
    for k in rows["新版"]:
        f = (lambda x: f"{x:.1f}") if k.startswith("平均") else (lambda x: f"{x:.0%}")
        lines.append(f"| {k} | " + " | ".join(f(x[k]) for x in rows.values()) + " |")
    text = "\n".join(lines) + "\n"
    out = ROOT / "results" / video / ("knowledge_compare_new.md" if new_only else "knowledge_compare.md")
    out.write_text(text, encoding="utf-8")
    print("\n" + text + f"\n已存到 {out}")


def use(video):
    new, old = KnowledgeV2.path(video), KnowledgeBase.path(video)
    if not new.exists():
        raise FileNotFoundError("還沒有 v2 結果，請先建立")
    for ext in (".json", ".md"):
        backup = old.with_name("knowledge_v1" + ext)
        if old.with_suffix(ext).exists() and not backup.exists():
            shutil.copy2(old.with_suffix(ext), backup)
        shutil.copy2(new.with_suffix(ext), old.with_suffix(ext))
    print(f"[{video}] 已換成 v2。概念編號改變了，舊的 quiz.json 要重新出題")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("videos", nargs="+")
    ap.add_argument("--force", action="store_true", help="已經有也重建")
    ap.add_argument("--topics", action="store_true", help="只看主題切分，不呼叫 Gemini")
    ap.add_argument("--compare", type=int, metavar="次數", help="新舊版各跑幾次比較穩定度（至少 2）")
    ap.add_argument("--new-only", action="store_true", help="搭配 --compare：只跑新版")
    ap.add_argument("--use", action="store_true", help="把 v2 換成正式的 knowledge.json")
    a = ap.parse_args()
    if a.compare is not None and a.compare < 2:
        ap.error("--compare 至少要 2 次")
    embed = gemini = None
    failed = False
    for v in a.videos:
        try:
            if a.use:
                use(v)
                continue
            if not a.topics and not a.compare and KnowledgeV2.path(v).exists() and not a.force:
                print(f"[{v}] 已經有 v2 結果，跳過（--force 重建）")
                continue
            embed = embed or load_embedder()
            if a.topics:
                chunks = load_chunks(v)
                print(f"[{v}] 主題切分：")
                for n, (x, y) in enumerate(split_topics(chunks, embed([c["combined_text"] for c in chunks])), 1):
                    print(f"  t_{n:02d}  {mmss(chunks[x]['start'])}～{mmss(chunks[y - 1]['end'])}  （{y - x} 段）")
                continue
            if gemini is None:
                from rag import Gemini, load_settings
                gemini = Gemini(load_settings(ROOT / "settings.json")["gemini_model"])
            if a.compare:
                compare(v, gemini, embed, a.compare, a.new_only)
                continue
            counter = Counter(gemini, temperature=0, seed=7)
            kb = build(v, counter, embed)
            kb.save()
            print(f"[{v}] 完成：{len(kb.topics)} 個主題、{len(kb.concepts)} 個概念、{len(kb.points)} 個知識點，"
                  f"呼叫 Gemini {counter.calls} 次\n    {KnowledgeV2.path(v).with_suffix('.md')}")
        except Exception as e:
            failed = True
            print(f"[{v}] 失敗：{e}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
