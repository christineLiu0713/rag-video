"""同一門課的多支影片一次做完：影片處理 → 分層 → 審稿 → 建立章節 → 統一用詞、連結概念 → 出題。
做過的步驟會跳過，所以中途失敗再執行一次就會接著做。

    python 3_quiz/code/course.py 線性代數 --lang en mit_1806_l01 mit_1806_l02=videos/mit_1806_l02.mp4 --count 15
    python 3_quiz/code/course.py 線性代數 --link-only          # 只重做「統一用詞、連結概念」

影片寫法：處理過的直接寫名稱；新的寫 名稱=影片路徑。影片要照上課順序寫。
概念關係  library/concepts.json：same 同一個概念、before 先備（先懂 A 才能學 B）、related 相關
統一用詞  library/wording.json：[{"use": 採用的詞, "instead_of": [換掉的詞], "english"}]；老師可以直接改 use，再跑 --link-only
給人看的  library/concepts_<章節>.md
"""
import argparse
import itertools
import json
import re
import shutil
import subprocess
import sys

from knowledge import ROOT, KnowledgeBase, as_int, key, mmss

LINKS, WORDING = ROOT / "library" / "concepts.json", ROOT / "library" / "wording.json"
NEAR, LOW = 5, 0.55        # 每個概念最多拿幾個最像的去比、相似度至少多少
KEEP = 2                   # 每個概念最多留幾個先備、幾個相關（太多等於沒有重點）
OPPOSITE = ["行列", "左右", "上下", "正負", "前後", "內外", "大小", "加減", "乘除"]

JUDGE = """You connect the concepts of ONE course whose lectures were analysed separately. Concepts are listed in teaching order with
their facts. Do two things.

1. "pairs": for EVERY numbered pair (A, B) decide the relation:
   - "same": a teacher would list both once in the course outline (only the wording differs);
   - "before": a student must understand A to follow B: B is defined with A, built from A, or is a step further on A;
   - "related": neither is needed for the other, but they are about the same idea seen from two sides, or are easily
     confused (row view / column view, invertible / singular);
   - "none": they only share a word.
   A special case and its general concept are not "same". Use "before" only for a DIRECT need: the teacher uses A by name in
   the explanation of B. General background (matrices, equations) that everything later rests on is "none". Use "related"
   only if a student would really mix them up or review them together; most pairs are "none".
2. "wording": the lectures were translated separately, so one English term may have several Chinese translations in the
   names and facts. List only real cases, where the variants mean exactly the same thing everywhere in this course:
   "english", "use" (the usual translation in Taiwanese university textbooks) and "instead_of" (the other variants, copied
   exactly from the text). Two different things never belong together (row / column, inverse / singular), and neither do
   a general and a more specific term. Keep the terms under "Fixed wording" as they are. Empty list if there is nothing."""
STR, INT = {"type": "STRING"}, {"type": "INTEGER"}


def _obj(**props):
    return {"type": "OBJECT", "required": list(props), "properties": props}


SCHEMA = _obj(pairs={"type": "ARRAY", "items": _obj(pair=INT, relation={"type": "STRING", "enum": ["same", "before", "related", "none"]})},
              wording={"type": "ARRAY", "items": _obj(english=STR, use=STR, instead_of={"type": "ARRAY", "items": STR})})


def load(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def store(path, data):
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def opposite(a, b):
    """只差在相反的字（行／列、左／右、可逆／不可逆），一定不是同一個概念。"""
    if a == b:
        return False
    for x, y in OPPOSITE:
        if a.replace(x, "\0").replace(y, x).replace("\0", y) == b:
            return True
    short, long = sorted((a, b), key=len)
    return any(long.replace(n, "", 1) == short for n in ("不", "非", "無", "反"))


def candidates(kbs, items, embed):
    """不同影片之間，名稱或內容相近的概念。"""
    N = embed([c["name"] for _, c in items])
    T = embed([c["name"] + "：" + " ".join(p["text"] for p in kbs[v].points_of_concept(c["id"])[:4]) for v, c in items])
    A, B = N @ N.T, T @ T.T
    pairs = set()
    for i in range(len(items)):
        other = [j for j in range(len(items)) if items[j][0] != items[i][0]]
        for M in (A, B):                                   # 名稱、內容各自挑，不讓其中一個蓋過另一個
            for j in sorted(other, key=lambda j: -M[i, j])[:NEAR]:
                if M[i, j] >= LOW:
                    pairs.add((min(i, j), max(i, j)))
    return sorted(pairs), {(i, j): float(max(A[i, j], B[i, j])) for i, j in pairs}


def ask(kbs, items, pairs, fixed, llm):
    lines = ["Concepts:"]
    for n, (v, c) in enumerate(items, 1):
        lines.append(f"[{n}] {v} | {c['name']}（{'、'.join(c['aliases'])}）")
        lines += [f"    - {p['text']}" for p in kbs[v].points_of_concept(c["id"])]
    lines += ["", "Pairs:"] + [f"({n}) A=[{i + 1}] {items[i][1]['name']}  B=[{j + 1}] {items[j][1]['name']}"
                               for n, (i, j) in enumerate(pairs, 1)]
    lines += ["", "Fixed wording:"] + [f"- {w['use']} (not {'、'.join(w['instead_of'])})" for w in fixed]
    reply = llm.json(JUDGE, "\n".join(lines), SCHEMA)
    if "pairs" not in reply:
        raise RuntimeError("Gemini 的回覆不是正確的 JSON，請再執行一次")
    return reply


# ---------- 統一用詞 ----------
def check_wording(new, fixed, kbs):
    """只留下安全的：詞真的出現過、夠長、不是相反詞、不會誤傷別的概念。回傳 (採用, 不採用的原因)。"""
    text = "\n".join(t for kb in kbs.values() for t in [c["name"] for c in kb.data["concepts"]]
                     + [x["title"] for x in kb.data["topics"]] + [p["text"] for p in kb.data["points"]])
    names = {c["name"] for kb in kbs.values() for c in kb.data["concepts"]}
    taken = {x for w in fixed for x in [w["use"], *w["instead_of"]]}
    good, bad = [], []
    for w in new:
        use, keep = str(w.get("use", "")).strip(), []
        for x in dict.fromkeys(str(x).strip() for x in w.get("instead_of") or []):
            why = ("" if x and use and x != use else "空白")
            if not why and (len(x) < 3 or len(use) < 2):
                why = "太短，容易誤改"
            elif not why and x not in text:
                why = "沒有出現過"
            elif not why and (opposite(x, use) or x in use or use in x):
                why = "意思可能不同"
            elif not why and (x in taken or use in taken and use not in {f["use"] for f in fixed}):
                why = "和已經定好的用詞衝突"
            elif not why and any(x in n and n != x for n in names):
                why = f"是別的概念名稱的一部分（{next(n for n in names if x in n and n != x)}）"
            if why:
                bad.append(f"{x} → {use}：{why}")
            else:
                keep.append(x)
        if keep:
            good.append({"use": use, "instead_of": keep, "english": str(w.get("english", ""))})
    return good, bad


def apply_wording(video, words):
    """把一支影片的分層換成統一用詞；第一次會先備份成 knowledge_before_wording.json。回傳改了幾處。"""
    from knowledge_v2 import merge
    from scope import refresh
    table = {x: w["use"] for w in words for x in w["instead_of"] if x != w["use"]}
    if not table:
        return 0
    pattern = re.compile("|".join(re.escape(x) for x in sorted(table, key=len, reverse=True)))
    count = 0

    def fix(t):
        nonlocal count
        new = pattern.sub(lambda m: table[m[0]], t)
        # 「初等矩陣或稱基本矩陣」換完會變成重複，收成一個
        for use in set(table.values()):
            new = re.sub(rf"{re.escape(use)}(?:（{re.escape(use)}）|(?:或稱為?|或|、|也稱為?|又稱為?){re.escape(use)})", use, new)
        count += new != t
        return new

    kb = KnowledgeBase.load(video)
    data = kb.data
    for c in data["concepts"]:
        new = fix(c["name"])
        if new != c["name"]:
            c["aliases"] = [x for x in dict.fromkeys([*c["aliases"], c["name"]]) if x != new]
            c["name"] = new
    for t in data["topics"]:
        t["title"] = fix(t["title"])
    for p in data["points"]:
        p["text"] = fix(p["text"])
        if p.get("review", {}).get("text"):
            p["review"]["text"] = fix(p["review"]["text"])
    if not count:
        return 0
    concepts, first = {c["id"]: c for c in data["concepts"]}, {}
    for c in list(data["concepts"]):                       # 換完變成同名的概念合成一個
        a = first.setdefault(key(c["name"]), c["id"])
        if a != c["id"]:
            concepts[a]["importance"] = max(concepts[a]["importance"], c["importance"])
            merge(concepts, data["points"], a, c["id"])
    data["concepts"] = list(concepts.values())
    path = KnowledgeBase.path(video)
    backup = path.with_name("knowledge_before_wording.json")
    if not backup.exists():
        shutil.copy2(path, backup)
    refresh(data)
    KnowledgeBase(data).save()
    return count


# ---------- 連結概念 ----------
def member(kbs, v, c):
    ps = kbs[v].points_of_concept(c["id"])
    return {"video": v, "concept": c["id"], "name": c["name"], "start": min(p["start"] for p in ps), "time": mmss(min(p["start"] for p in ps))}


def trim(links, score):
    """只留最直接的：A→B→C 都有時拿掉 A→C，再各留最近教的 KEEP 個先備；相關的留最像的 KEEP 個。"""
    needs = {}
    for k, a, b, _, _ in links:
        if k == "before":
            needs.setdefault(b, set()).add(a)

    def reach(x, goal, seen):                              # goal 是不是 x 的（間接）先備
        for y in needs.get(x, ()):
            if y == goal or y not in seen and reach(y, goal, seen | {y}):
                return True
        return False

    direct = [x for x in links if x[0] == "before" and not any(m != x[1] and reach(m, x[1], {m}) for m in needs[x[2]])]
    out, count = [], {}
    for x in sorted(direct, key=lambda x: -x[3]):          # 編號照上課順序，越大越接近
        if count.get(x[2], 0) < KEEP:
            count[x[2]] = count.get(x[2], 0) + 1
            out.append(x)
    count = {}
    for x in sorted((x for x in links if x[0] == "related"), key=lambda x: -score.get((x[3], x[4]), 0)):
        if max(count.get(x[1], 0), count.get(x[2], 0)) < KEEP:
            for n in x[1:3]:
                count[n] = count.get(n, 0) + 1
            out.append(x)
    return sorted(out, key=lambda x: (x[0], x[3], x[4]))


def connect(kbs, items, pairs, relation, score):
    """items 照上課順序。回傳 same（一組一組）和 links（before／related）。"""
    group = list(range(len(items)))

    def root(k):
        while group[k] != k:
            k = group[k]
        return k

    for n, (i, j) in enumerate(pairs, 1):
        if relation.get(n) != "same" or opposite(items[i][1]["name"], items[j][1]["name"]):
            continue
        a, b = root(i), root(j)
        va, vb = ({items[k][0] for k in range(len(items)) if root(k) == r} for r in (a, b))
        if a != b and not va & vb:                         # 同一支影片裡的兩個概念不會是同一個
            group[max(a, b)] = min(a, b)
    groups = {}
    for k in range(len(items)):
        groups.setdefault(root(k), []).append(k)
    same = [{"name": items[ks[0]][1]["name"], "importance": max(items[k][1]["importance"] for k in ks),
             "members": [member(kbs, *items[k]) for k in ks]} for ks in groups.values() if len(ks) > 1]
    links, seen = [], set()
    for n, (i, j) in enumerate(pairs, 1):
        kind, a, b = relation.get(n), root(i), root(j)
        if kind == "same" and a != b:
            kind = "related"                               # 不能合併的，至少留著關係
        if kind not in ("before", "related") or a == b or (min(a, b), max(a, b)) in seen:
            continue
        seen.add((min(a, b), max(a, b)))
        links.append((kind, a, b, i, j))
    links = trim(links, score)
    return same, [{"type": k, "from": member(kbs, *items[i]), "to": member(kbs, *items[j])} for k, _, _, i, j in links]


def link(chapter, videos, embed, llm):
    def read():
        kbs = {v: KnowledgeBase.load(v) for v in videos}
        for kb in kbs.values():
            refresh(kb.data)
        items = [(v, c) for v, kb in kbs.items() for c in sorted(kb.data["concepts"], key=lambda c: min(p["start"] for p in kb.points_of_concept(c["id"])))]
        return kbs, items

    from scope import refresh
    words = load(WORDING)
    fixed = words.get(chapter, [])
    changed = {v: apply_wording(v, fixed) for v in videos}          # 之前定好的先套用，新影片也會一致
    kbs, items = read()
    pairs, score = candidates(kbs, items, embed)
    print(f"[{chapter}] {len(items)} 個概念，比對 {len(pairs)} 組 …", flush=True)
    reply = ask(kbs, items, pairs, fixed, llm)
    relation = {as_int(x.get("pair")): x.get("relation") for x in reply["pairs"]}
    good, bad = check_wording(reply.get("wording") or [], fixed, kbs)
    # 先用原本的概念編號連結，再換用詞（換用詞可能會合併概念，所以存檔前重新對一次編號）
    same, links = connect(kbs, items, pairs, relation, score)
    for w in good:
        old = next((f for f in fixed if f["use"] == w["use"]), None)
        if old:
            old["instead_of"] += w["instead_of"]
        else:
            fixed.append(w)
    words[chapter] = fixed
    store(WORDING, words)
    for v in videos:
        changed[v] += apply_wording(v, fixed)
    kbs, _ = read()
    table = {x: w["use"] for w in fixed for x in w["instead_of"]}

    def renew(m):
        kb = kbs[m["video"]]
        names = {key(x): c for c in kb.data["concepts"] for x in [*c["aliases"], c["name"]]}
        c = kb.concepts.get(m["concept"]) or names.get(key(table.get(m["name"], m["name"])))
        return member(kbs, m["video"], c) if c else None

    for g in same:
        g["members"] = [m for m in map(renew, g["members"]) if m]
        g["name"] = g["members"][0]["name"]
    links = [{**x, "from": renew(x["from"]), "to": renew(x["to"])} for x in links]
    links = [x for x in links if x["from"] and x["to"]]
    data = load(LINKS)
    old = data.get(chapter) or {}
    seen = {m["video"] for g in old.get("same", []) for m in g["members"]} | {x[k]["video"] for x in old.get("links", []) for k in ("from", "to")}
    if getattr(llm, "down", False) and seen == set(videos) and len(same) + len(links) < (len(old["same"]) + len(old["links"])) / 2:
        # 備用模型漏答很多時，不要蓋掉原本比較完整的結果
        print(f"[{chapter}] 這次用的是備用模型，只找到 {len(links)} 條關係（原本 {len(old['links'])} 條），所以保留原本的結果；晚點再跑一次就好", flush=True)
        return
    data[chapter] = {"same": same, "links": links}
    store(LINKS, data)

    def at(m):
        return f"{m['name']}（{m['video']} {m['time']}）"

    L = [f"# {chapter} 概念關係與用詞", "", f"{len(videos)} 支影片，{len(items)} 個概念", "", f"## 同一個概念（{len(same)}）", ""]
    L += ["- " + " ＝ ".join(at(m) for m in g["members"]) for g in same]
    for kind, title, sign in (("before", "先備：先懂左邊，才能學右邊", " → "), ("related", "相關、容易搞混", " ／ ")):
        xs = [x for x in links if x["type"] == kind]
        L += ["", f"## {title}（{len(xs)}）", ""] + ["- " + at(x["from"]) + sign + at(x["to"]) for x in xs]
    L += ["", f"## 統一用詞（{len(fixed)}）", ""] + [f"- **{w['use']}** ← {'、'.join(w['instead_of'])}（{w['english']}）" for w in fixed]
    if bad:
        L += ["", "沒有採用：", ""] + [f"- {x}" for x in bad]
    path = LINKS.with_name(f"concepts_{chapter}.md")
    path.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"[{chapter}] 相同 {len(same)} 組、先備 {sum(x['type'] == 'before' for x in links)}、相關 "
          f"{sum(x['type'] == 'related' for x in links)}；統一 {len(fixed)} 個用詞，改了 {sum(changed.values())} 處 → {path}", flush=True)


def run(*args):
    print("\n▶ " + " ".join(str(a) for a in args), flush=True)
    r = subprocess.run([sys.executable, *map(str, args)], cwd=ROOT)
    if r.returncode:
        raise SystemExit(f"這一步失敗了，修好後再執行一次就會從這裡接著做")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("chapter")
    ap.add_argument("videos", nargs="*")
    ap.add_argument("--lang", choices=["en", "zh"], default="zh")
    ap.add_argument("--count", type=int, default=10, help="最後出幾題，0 = 不出題")
    ap.add_argument("--link-only", action="store_true", help="只重做統一用詞、連結概念")
    a = ap.parse_intermixed_args()          # 選項可以寫在影片名稱的前面或中間
    import scope
    names = []
    for item in a.videos:
        name, _, path = item.partition("=")
        names.append(name)
        folder = ROOT / "results" / name
        if not (folder / "chunks.jsonl").exists():
            if not path or not (ROOT / path).exists():
                raise SystemExit(f"找不到 {name} 的影片：{path or '沒有寫影片路徑'}")
            run("1_video/code/pipeline.py", path, "--name", name, "--lang", a.lang)
            from pipeline import archive_output, update_library
            archive_output()                       # 結果從 output/ 移到 results/<名稱>/
            update_library()
        if not (folder / "knowledge.json").exists():
            if not (folder / "knowledge_v2.json").exists():
                run("3_quiz/code/knowledge_v2.py", name)
            run("3_quiz/code/knowledge_v2.py", name, "--use")
            run("3_quiz/code/check_points.py", name, "--auto")
    if not names:
        names = next((c["videos"] for c in scope.chapters() if c["name"] == a.chapter), [])
    if len(names) < 2:
        raise SystemExit("至少要兩支影片")
    scope.set_chapter(a.chapter, names)
    from fallback import Fallback
    from knowledge_v2 import load_embedder
    from rag import Gemini, load_settings
    settings = load_settings(ROOT / "settings.json")
    llm = Fallback(Gemini(settings.get("review_model", "gemini-3.5-flash")), Gemini(settings["gemini_model"]))
    link(a.chapter, names, load_embedder(), llm)
    if a.count and not a.link_only:
        run("3_quiz/code/quiz.py", "--scope", a.chapter, "--count", a.count)
    print("\n全部完成", flush=True)


if __name__ == "__main__":
    main()
