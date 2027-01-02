"""數字題：Gemini 只寫「題型」（題目、變數範圍、答案的算式），數字由程式抽、答案由程式算。

同一個題型可以一直換數字：
    from numeric import vary
    q2 = vary(q, seed=5)          # q 是 quiz["questions"] 裡 type 為 numeric 的題目
算式只能用這裡列出的運算和函式（不會執行任意程式碼），分數用精確值計算，不會有小數誤差。
"""
import ast
import operator
import random
import re
from fractions import Fraction

NAMES = "det(A) solve(A,b) rank(A) inv(A) transpose(A) row(A,i) col(A,i) entry(A,i,j) entry(v,i) dot(u,v) sum(v) len(v) abs(x) min(..) max(..)"

PROMPT = """You design calculation or tracing questions whose NUMBERS CHANGE every time. A program picks the numbers and computes
the answer, so you write templates, never final numbers.

Use an item only if working out a small case really tests its fact (for example: compute a combination of columns, solve
a small system, find the value of a variable after a function call, trace a loop). Skip items that are only definitions,
history or opinions. Test ONLY the method the item's lecture text explains: no determinants, inverses, eigenvalues or other
topics unless that text teaches them. Make at most {most} questions, each from a different item and each a different kind of task.

For each question:
- "question": complete on its own, Traditional Chinese (Taiwan). Write every changing value as {{{{expression}}}}, for example
  "矩陣 A = {{{{A}}}}，向量 b = {{{{b}}}}，求 Ax = b 的解 (x, y)。". Matrices are shown as [[1, 2], [3, 4]] (each inner group is a
  row). Short code is fine if the item is about programming; put it in ``` and keep {{{{ }}}} for values only.
  State every condition the answer depends on. Do not mention the lecture or the video.
- "variables": each has "name" (a letter), "kind" (int, vector or matrix), "low", "high" (keep numbers small, such as -4 to 5),
  "rows", "cols" (vector: rows = length, cols = 1; int: 1 and 1).
- "conditions": expressions that must be true, such as "det(A) != 0" or "a != b", so the question is meaningful and the wrong
  options differ from the right one.
- In the question, explanation and "why", write products the way a textbook does (Ax, AB), never with @ or *.
- "answer": ONE expression that computes the right answer from the variables. For an integer solution, prefer to choose the
  solution x as a variable and show b as {{{{A @ x}}}} in the question, with "answer": "x".
- "wrong": exactly 3 items with "value" (an expression) and "why" (the mistake a student makes to get it, in Chinese; it must describe exactly what "value" computes). Use real
  misunderstandings: using rows instead of columns, swapping coefficients, a sign error, thinking the original changed.
- "explanation": every step with its intermediate values (never only "by the formula the answer is"), in Chinese, also with {{{{expression}}}} for values.

Expressions may use: numbers, the variables, + - * / // % **, @ (matrix product or dot product), comparisons, and / or / not,
"x if condition else y", "text" in double quotes, [a, b] lists, and {names}. Positions start at 1 and are read with
entry, row or col, never with A[0]. Nothing else."""

INT, STR = {"type": "INTEGER"}, {"type": "STRING"}


def _obj(**props):
    return {"type": "OBJECT", "required": list(props), "properties": props}


def _list(item):
    return {"type": "ARRAY", "items": item}


SCHEMA = _obj(questions=_list(_obj(
    item=INT, question=STR,
    variables=_list(_obj(name=STR, kind={"type": "STRING", "enum": ["int", "vector", "matrix"]}, low=INT, high=INT, rows=INT, cols=INT)),
    conditions=_list(STR), answer=STR, wrong=_list(_obj(value=STR, why=STR)), explanation=STR)))


# ---------- 安全的算式計算 ----------
def is_vec(x):
    return isinstance(x, list) and all(not isinstance(i, list) for i in x)


def is_mat(x):
    return isinstance(x, list) and bool(x) and all(isinstance(i, list) for i in x)


def is_num(x):
    return isinstance(x, (int, Fraction)) and not isinstance(x, bool)


def _each(f, a, b):
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            raise ValueError("大小不同")
        return [_each(f, x, y) for x, y in zip(a, b)]
    if isinstance(a, list) or isinstance(b, list) or not (is_num(a) and is_num(b)):
        raise ValueError("不能相加減")
    return f(a, b)


def _mul(a, b):
    if isinstance(a, list) and isinstance(b, list):
        raise ValueError("矩陣相乘要用 @")
    if isinstance(b, list):
        a, b = b, a
    if isinstance(a, list):
        return [_mul(x, b) for x in a]
    if not (is_num(a) and is_num(b)):
        raise ValueError("不能相乘")
    return a * b


def transpose(a):
    return [list(r) for r in zip(*a)]


def matmul(a, b):
    if is_vec(a) and is_vec(b):
        if len(a) != len(b):
            raise ValueError("大小不同")
        return sum(x * y for x, y in zip(a, b))
    if is_mat(a) and is_vec(b):
        return [matmul(r, b) for r in a]
    if is_vec(a) and is_mat(b):
        return [matmul(a, c) for c in transpose(b)]
    return [[matmul(r, c) for c in transpose(b)] for r in a]


def _reduce(rows):
    """高斯消去；回傳 (化簡後的列, 主元位置, 行列式倍數)。"""
    m, pivots, scale = [[Fraction(x) for x in r] for r in rows], [], Fraction(1)
    r = 0
    for c in range(len(m[0])):
        k = next((i for i in range(r, len(m)) if m[i][c] != 0), None)
        if k is None:
            continue
        if k != r:
            m[r], m[k], scale = m[k], m[r], -scale
        scale *= m[r][c]
        m[r] = [x / m[r][c] for x in m[r]]
        for i in range(len(m)):
            if i != r:
                m[i] = [x - m[i][c] * y for x, y in zip(m[i], m[r])]
        pivots.append(c)
        r += 1
        if r == len(m):
            break
    return m, pivots, scale


def rank(a):
    return len(_reduce(a)[1])


def det(a):
    if len(a) != len(a[0]):
        raise ValueError("不是方陣")
    _, pivots, scale = _reduce(a)
    return scale if len(pivots) == len(a) else Fraction(0)


def inv(a):
    n = len(a)
    if det(a) == 0:
        raise ValueError("不可逆")
    m, _, _ = _reduce([list(r) + [int(i == j) for j in range(n)] for i, r in enumerate(a)])
    return [r[n:] for r in m]


def solve(a, b):
    return matmul(inv(a), b)


def _at(seq, i):
    if not 1 <= i <= len(seq):
        raise ValueError("編號超出範圍")
    return seq[int(i) - 1]


FUNCS = {"det": det, "solve": solve, "rank": rank, "inv": inv, "transpose": transpose, "dot": matmul,
         "row": lambda a, i: list(_at(a, i)), "col": lambda a, i: list(_at(transpose(a), i)),
         "entry": lambda a, i, j=None: _at(a, i) if j is None or (j == 1 and is_vec(a)) else _at(_at(a, i), j), "sum": lambda v: sum(v), "len": len, "abs": abs, "min": min, "max": max}


def _div(a, b):
    if isinstance(a, list):
        return [_div(x, b) for x in a]
    return Fraction(a) / Fraction(b)


def _pow(a, b):
    if not is_num(a) or not isinstance(b, int) or not 0 <= b <= 8:
        raise ValueError("次方太大")
    return a ** b


BIN = {ast.Add: lambda a, b: _each(operator.add, a, b), ast.Sub: lambda a, b: _each(operator.sub, a, b), ast.Mult: _mul,
       ast.Div: _div, ast.FloorDiv: lambda a, b: a // b, ast.Mod: lambda a, b: a % b, ast.Pow: _pow, ast.MatMult: matmul}
CMP = {ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge}


def evaluate(text, values):
    """只認得列出來的語法，其他一律拒絕。"""
    if len(text) > 300:
        raise ValueError("算式太長")

    def go(n):
        if isinstance(n, ast.Expression):
            return go(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, str, bool)):
            return n.value
        if isinstance(n, ast.Constant) and isinstance(n.value, float):
            return Fraction(str(n.value))
        if isinstance(n, ast.Name) and n.id in values:
            return values[n.id]
        if isinstance(n, (ast.List, ast.Tuple)):
            return [go(x) for x in n.elts]
        if isinstance(n, ast.BinOp) and type(n.op) in BIN:
            return BIN[type(n.op)](go(n.left), go(n.right))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            return _mul(go(n.operand), -1)
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.UAdd):
            return go(n.operand)
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Not):
            return not go(n.operand)
        if isinstance(n, ast.BoolOp):
            return (all if isinstance(n.op, ast.And) else any)(go(x) for x in n.values)
        if isinstance(n, ast.Compare):
            left = go(n.left)
            for op, right in zip(n.ops, n.comparators):
                right = go(right)
                if type(op) not in CMP or not CMP[type(op)](left, right):
                    if type(op) not in CMP:
                        raise ValueError("不支援的比較")
                    return False
                left = right
            return True
        if isinstance(n, ast.IfExp):
            return go(n.body) if go(n.test) else go(n.orelse)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in FUNCS and not n.keywords:
            return FUNCS[n.func.id](*[go(x) for x in n.args])
        raise ValueError(f"不支援的寫法：{ast.dump(n)[:60]}")

    return go(ast.parse(text.strip(), mode="eval"))


# ---------- 抽數字、組成題目 ----------
def show(x):
    if isinstance(x, bool):
        return "是" if x else "否"
    if is_mat(x):
        return "[" + ", ".join("[" + ", ".join(show(i) for i in r) + "]" for r in x) + "]"
    if isinstance(x, list):
        return "(" + ", ".join(show(i) for i in x) + ")"
    return str(x)


def fill(text, values):
    text = re.sub(r"\{\{(.+?)\}\}", lambda m: show(evaluate(m[1], values)), text)
    # 程式碼以外的算式寫得自然一點：4x + -3y → 4x - 3y、1z → z
    parts = re.split(r"(```.*?```|`[^`]*`)", text, flags=re.S)
    for i in range(0, len(parts), 2):
        parts[i] = re.sub(r"\+ -(?=\d)", "- ", parts[i])
        parts[i] = re.sub(r"(?<=[A-Za-z]) ?@ ?(?=[A-Za-z])", "", parts[i])
        parts[i] = re.sub(r"(?<=[\d)]) ?\* ?(?=[-\d(])", " × ", parts[i])
        parts[i] = re.sub(r"(?<=[-×] )(-\d+(?:/\d+)?)", r"(\1)", parts[i])
        parts[i] = re.sub(r"(?<![\w.])1 ?(?=[a-z](?![a-z]))", "", parts[i])
    return "".join(parts)


def numbers(x):
    return [n for i in x for n in numbers(i)] if isinstance(x, list) else [x] if is_num(x) else []


def draw(variables, rng):
    out = {}
    for v in variables:
        low, high = max(-99, min(v["low"], v["high"])), min(99, max(v["low"], v["high"]))
        rows, cols = min(max(v.get("rows") or 1, 1), 4), min(max(v.get("cols") or 1, 1), 4)
        one = lambda: rng.randint(low, high)
        n = rows if rows > 1 else cols
        out[v["name"]] = (one() if v["kind"] == "int" else [one() for _ in range(n)] if v["kind"] == "vector"
                          else [[one() for _ in range(cols)] for _ in range(rows)])
    return out


def build(template, rng, tries=400):
    """抽一組數字，回傳 question、options、answer、explanation、notes；抽不出合適的就丟出 ValueError。"""
    t, last = template, "找不到合適的數字"
    for _ in range(tries):
        try:
            values = draw(t["variables"], rng)
            if not all(evaluate(c, values) is True for c in t["conditions"] if c.strip()):
                continue
            right = evaluate(t["answer"], values)
            wrong = [(evaluate(w["value"], values), w["why"]) for w in t["wrong"]]
            options = [show(right)] + [show(w) for w, _ in wrong]
            nums = [Fraction(n) for x in [right] + [w for w, _ in wrong] for n in numbers(x)]
            if len(options) != 4 or len(set(options)) != 4 or any(abs(n) > 500 for n in nums):
                continue
            if any(Fraction(n).denominator != 1 for n in numbers(right)) or any(n.denominator > 6 for n in nums):
                continue
            notes = [""] + [fill(w, values) for _, w in wrong]
            text, why = fill(t["question"], values), fill(t["explanation"], values)
        except (ValueError, ZeroDivisionError, SyntaxError, TypeError, KeyError, IndexError, AttributeError, RecursionError) as e:
            last = str(e)
            continue
        order = list(range(4))
        rng.shuffle(order)
        return {"question": text, "options": [options[i] for i in order], "answer": order.index(0),
                "explanation": why, "notes": [notes[i] for i in order]}
    raise ValueError(last)


def vary(q, seed=None):
    """同一題換一組數字。"""
    if not q.get("template"):
        raise ValueError("這題不是數字題，不能換數字")
    rng = random.Random(seed)
    for _ in range(20):
        new = build(q["template"], rng)
        if new["question"] != q["question"]:
            break
    return {**q, **new}
