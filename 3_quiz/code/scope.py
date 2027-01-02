"""考試範圍：章節 → 影片 → 主題 → 概念，可以複選、可以跨影片；沒把握的知識點先不出題，但會列給老師看。

    python 3_quiz/code/scope.py                                   # 列出可以選的範圍和各自能出幾題
    python 3_quiz/code/scope.py --chapter 第一章 影片A 影片B        # 建立或更新章節
    python 3_quiz/code/scope.py --pending                         # 列出重要、但待確認所以沒出題的內容（--all 全部）
    python 3_quiz/code/scope.py --decide ntu_cs_12 p_044 accept   # 老師決定：accept 照建議改、use 沒錯直接用、skip 不用考

程式內使用：
    tree()                                             範圍選單（給網頁用）
    select([{"chapter": "第一章"}, {"video": "ntu_cs_12", "topic": "t_05"}])      範圍內可以出題的知識點
    pick(scope, 20)                                    挑 20 個：每個主題平均分配，重要的概念優先
    pending(scope)                                     這個範圍裡要提醒老師的
    decide("ntu_cs_12", "p_044", "fix", text="老師改過的句子")
    set_chapter("第一章", ["影片A", "影片B"])
範圍可以是 {"chapter"}、{"video"}、{"video", "topic"}、{"video", "concept"}，放進 list 就是複選。
知識點的 status：沒有或 ok = 可出題、pending = 待確認、off = 老師說不用考。
"""
import argparse
import json
import random

from knowledge import ROOT, KnowledgeBase, mmss

CHAPTERS = ROOT / "library" / "chapters.json"


def usable(p):
    return p.get("status", "ok") == "ok"


def videos():
    return sorted(p.parent.name for p in (ROOT / "results").glob("*/knowledge.json"))


def chapters():
    """[{"name", "videos"}]，順序就是顯示順序。"""
    return json.loads(CHAPTERS.read_text(encoding="utf-8")) if CHAPTERS.exists() else []


def set_chapter(name, names):
    """建立或更新章節；一支影片只屬於一章，names 給空的就是刪除章節。"""
    unknown = [v for v in names if not (ROOT / "results" / v).is_dir()]
    if unknown:
        raise ValueError(f"沒有這些影片：{'、'.join(unknown)}")
    names, data = list(dict.fromkeys(names)), chapters()
    for c in data:
        if c["name"] != name:
            c["videos"] = [v for v in c["videos"] if v not in names]
    old = next((c for c in data if c["name"] == name), None)
    if old:
        old["videos"] = names
    else:
        data.append({"name": name, "videos": names})
    data = [c for c in data if c["videos"]]
    CHAPTERS.parent.mkdir(exist_ok=True)
    CHAPTERS.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return data


def tree():
    """[{"name", "videos": [{"video", "topics": [{"id", "title", "start", "time", "usable", "pending", "concepts"}]}]}]"""
    def count(points):
        return {"usable": sum(map(usable, points)), "pending": sum(p.get("status") == "pending" for p in points)}

    def one(v):
        kb = KnowledgeBase.load(v)
        topics = []
        for t in kb.topic_tree():
            points = [p for c in t["concepts"] for p in c["points"]]
            topics.append({"id": t["id"], "title": t["title"], "start": t["start"], "end": t["end"],
                           "time": mmss(t["start"]), **count(points),
                           "concepts": [{"id": c["id"], "name": c["name"], "importance": c["importance"], **count(c["points"])}
                                        for c in t["concepts"]]})
        return {"video": v, **count(kb.points.values()), "topics": topics}

    have = videos()
    out = [{"name": c["name"], "videos": [one(v) for v in c["videos"] if v in have]} for c in chapters()]
    used = {v["video"] for c in out for v in c["videos"]}
    rest = [one(v) for v in have if v not in used]
    return out + ([{"name": "未分章節", "videos": rest}] if rest else [])


def _points(scope):
    """範圍內全部的知識點（不管狀態）；重複勾選只算一次。每個都附上 video、主題和概念名稱。"""
    items = [scope] if isinstance(scope, dict) else list(scope or [{"video": v} for v in videos()])
    out, kbs = {}, {}
    for s in items:
        if s.get("chapter"):
            c = next((c for c in chapters() if c["name"] == s["chapter"]), None)
            if c is None:
                raise ValueError(f"沒有章節「{s['chapter']}」")
            names = [v for v in c["videos"] if v in videos()]
        else:
            names = [s["video"]]
        for v in names:
            kb = kbs.setdefault(v, KnowledgeBase.load(v))
            for k, known in (("topic", kb.topics), ("concept", kb.concepts)):
                if s.get(k) and s[k] not in known:
                    raise ValueError(f"{v} 沒有 {s[k]}")
            for p in kb.points.values():
                if (not s.get("topic") or p["topic"] == s["topic"]) and (not s.get("concept") or p["concept"] == s["concept"]):
                    c = kb.concepts[p["concept"]]
                    out.setdefault((v, p["id"]), {**p, "video": v, "topic_title": kb.topics[p["topic"]]["title"],
                                                  "concept_name": c["name"], "importance": c["importance"]})
    return list(out.values())


def select(scope=None):
    return [p for p in _points(scope) if usable(p)]


def pick(scope, count, rng=random):
    """主題輪流各拿一個；同一主題裡重要的概念優先，而且每個概念先各拿一個。"""
    groups = {}
    for p in select(scope):
        groups.setdefault((p["video"], p["topic"]), {}).setdefault(p["concept"], []).append(p)
    queues = []
    for g in groups.values():
        for ps in g.values():
            rng.shuffle(ps)
        order = list(g)
        rng.shuffle(order)
        order.sort(key=lambda c: -g[c][0]["importance"])
        queue = []
        while any(g.values()):
            queue += [g[c].pop() for c in order if g[c]]
        queues.append(queue)
    rng.shuffle(queues)
    queues.sort(key=lambda q: -q[0]["importance"])          # 題數比主題少時，有重點的主題先
    group, _ = relations()
    out, used = [], set()

    def same(p):
        return group.get((p["video"], p["concept"]))

    while len(out) < count and any(queues):
        for q in queues:
            if q and len(out) < count:
                # 別支影片已經考過同一個概念，就先換這個主題裡的其他概念
                k = next((k for k, p in enumerate(q) if same(p) is None or same(p) not in used), 0)
                out.append(q.pop(k))
                used.add(same(out[-1]))
    return out


def relations():
    """course.py 找出的概念關係：(同一個概念的組別, 每個概念的先備概念)。分層重做過、對不上的會略過。"""
    path = ROOT / "library" / "concepts.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    group, before, kbs = {}, {}, {}

    def valid(m):
        if m["video"] not in videos():
            return False
        kb = kbs.setdefault(m["video"], KnowledgeBase.load(m["video"]))
        return kb.concepts.get(m["concept"], {}).get("name") == m["name"]

    for chapter, d in data.items():
        if not isinstance(d, dict):
            continue
        for n, g in enumerate(d["same"]):
            for m in g["members"]:
                if valid(m):
                    group[m["video"], m["concept"]] = f"{chapter}/{n}"
        for x in d["links"]:
            if x["type"] == "before" and valid(x["from"]) and valid(x["to"]):
                before.setdefault((x["to"]["video"], x["to"]["concept"]), []).append(x["from"])
    return group, before


def pending(scope=None, everything=False):
    """沒出題、要讓老師知道的。預設只給重要的：重要度 3（重複或沒用、建議刪掉的不提醒），或整個主題都沒有題目可出。"""
    points = _points(scope)
    alive = {(p["video"], p["topic"]) for p in points if usable(p)}
    out = []
    for p in points:
        if p.get("status") != "pending":
            continue
        empty = (p["video"], p["topic"]) not in alive
        r = p.get("review") or {}
        if everything or empty or (p["importance"] == 3 and r.get("verdict") != "delete"):
            out.append({"video": p["video"], "point": p["id"], "topic": p["topic_title"], "concept": p["concept_name"],
                        "start": p["start"], "end": p["end"], "time": mmss(p["start"]), "text": p["text"],
                        "reason": r.get("reason", ""), "verdict": r.get("verdict", ""), "suggest": r.get("text", ""),
                        "move_to": r.get("concept_name", ""), "topic_empty": empty})
    return out


def decide(video, point, action, text=None):
    """accept 照建議、use 原句沒錯、fix 用老師寫的 text、skip 不用考。結果存回 knowledge.json。"""
    kb = KnowledgeBase.load(video)
    if point not in kb.points:
        raise ValueError(f"{video} 沒有 {point}")
    p = kb.points[point]
    r = p.get("review") or {}
    if action == "accept" and not r:
        raise ValueError("這個知識點沒有建議")
    if action == "fix" and not (text or "").strip():
        raise ValueError("要給改好的句子")
    before = {k: p[k] for k in ("text", "concept")}
    if action == "skip" or (action == "accept" and r.get("verdict") == "delete"):
        p["status"] = "off"
    elif action in ("accept", "use", "fix"):
        p["status"] = "ok"
        if action != "use":
            p["text"] = text.strip() if action == "fix" else r.get("text") or p["text"]
            if r.get("concept") in kb.concepts:
                p["concept"] = r["concept"]
    else:
        raise ValueError("action 要是 accept、use、fix 或 skip")
    p["decided"] = {"action": action, "before": before}
    p.pop("review", None)
    refresh(kb.data)
    KnowledgeBase(kb.data).save()
    return p


def refresh(data):
    """知識點換概念後，重算每個主題有哪些概念，並拿掉沒有知識點的概念。"""
    for t in data["topics"]:
        t["concepts"] = list(dict.fromkeys(p["concept"] for p in data["points"] if p["topic"] == t["id"]))
    left = {p["concept"] for p in data["points"]}
    data["concepts"] = [c for c in data["concepts"] if c["id"] in left]


def parse(text):
    """命令列寫法：影片、影片/t_02、影片/c_03 或章節名稱。"""
    name, _, part = text.partition("/")
    if name in videos():
        if not part:
            return {"video": name}
        return {"video": name, "concept" if part.startswith("c_") else "topic": part}
    return {"chapter": text}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*", help="--chapter 的影片，或 --pending 的範圍")
    ap.add_argument("--chapter", metavar="章節")
    ap.add_argument("--pending", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--decide", nargs=3, metavar=("影片", "知識點", "決定"))
    ap.add_argument("--text", help="--decide 影片 知識點 fix 時，改好的句子")
    a = ap.parse_args()
    try:
        if a.chapter:
            for c in set_chapter(a.chapter, a.names):
                print(f"{c['name']}：{'、'.join(c['videos'])}")
        elif a.decide:
            p = decide(*a.decide, text=a.text)
            print(f"{p['id']} → {p['status']}：{p['text']}")
        elif a.pending:
            items = pending([parse(x) for x in a.names] or None, a.all)
            print(f"{len(items)} 個待確認，還沒出題")
            for x in items:
                print(f"\n{x['video']} {x['point']}（{x['time']}，{x['concept']}）{x['text']}\n    原因：{x['reason']}")
                if x["suggest"]:
                    print(f"    建議：{x['suggest']}")
                if x["move_to"]:
                    print(f"    移到：{x['move_to']}")
                if x["verdict"] == "delete":
                    print("    建議：不用考")
        else:
            for c in tree():
                print(f"【{c['name']}】")
                for v in c["videos"]:
                    print(f"  {v['video']}  可用 {v['usable']}、待確認 {v['pending']}")
                    for t in v["topics"]:
                        print(f"    {t['id']} {t['title']}（{t['time']}）可用 {t['usable']}"
                              + (f"、待確認 {t['pending']}" if t["pending"] else ""))
    except (ValueError, FileNotFoundError) as e:
        raise SystemExit(f"失敗：{e}")


if __name__ == "__main__":
    main()
