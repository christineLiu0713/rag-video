"""
減少語音辨識的錯字（不花錢的方法）

1. 術語表（glossary）
   - 自動：從投影片／畫面文字（OCR）挑出常出現的術語。投影片上的字通常拼對了，
     語音辨識卻常把專有名詞聽錯，所以拿投影片的字來提示和修正。
   - 手動：5_review/glossary/<課程>.txt（老師審核後自動寫入），每行一個詞；可以寫常見錯字：
         列子: 烈子, 劣子
         宋榮子
     「:」後面列出的錯字會直接換成正確的詞（單字詞例如「鯤: 昆」只用這種方式修正）。

2. 提示 Whisper（hotwords）：辨識前把術語告訴 Whisper，比較會選對字。

3. 辨識後修正（correct_text）：
   - 中文：簡體轉繁體（OpenCC）；手動錯字對照；
           讀音相同或相近（拼音比對，需 pypinyin）且至少有一個字相同的詞，換成術語表的寫法。
           例：烈子 → 列子（lie zi）、宋龍子 → 宋榮子（l/r 相近音）
   - 英文：手動錯字對照；被拆開的術語接回去（eigen vectors → eigenvectors）；
           （選用）拼法很接近術語的字改成術語。

所有修正都會記錄下來（corrections.json），可以檢查有沒有改錯。
"""
import difflib
import json
import re
from collections import Counter
from pathlib import Path

REVIEW_DIR = Path(__file__).resolve().parents[2] / "5_review"
CJK = r"一-鿿"
CJK_RUN_RE = re.compile(f"[{CJK}]+")
EN_WORD_RE = re.compile(r"[A-Za-z][A-Za-z\-]+")

# 中文術語不太會包含的虛詞、代名詞
ZH_FUNCTION_CHARS = set("的了是在我你他她它們這那就也都要會說個有和與及或而但很再又還被把讓給到對從以為之其所於上下來去一不人大小多少什麼怎樣如果因為所以可能已經沒")
EN_STOP = set("""a an the and or but if then than that this these those there here what which who whom whose
when where why how all any both each few more most other some such no nor not only own same so too very
can will just should now is are was were be been being have has had having do does did doing would could
of at by for with about against between into through during before after above below to from up down in
out on off over under again further once also into its it's i you he she it we they them their our your
my me him her us one two three four five six seven eight nine ten first second third next last example
because let lets okay right going thing things think know want really well like make made say said see
get got use used using called call way time times number numbers part parts case cases point points
lecture class today question questions answer answers problem problems slide slides course page""".split())

# 修正時不會被改掉的常見英文字（避免把一般單字改成術語）
EN_COMMON = EN_STOP | set("""events event probability value values function functions model models space spaces
outcome outcomes sample samples result results equation equations vector vectors matrix matrices column
columns combination combinations picture pictures system systems program programs string strings
variable variables condition conditions general specific different important possible simple""".split())

# 拼音相近音（台灣口音與語音辨識常混淆的聲母、韻母）
FUZZY_INITIALS = {"zh": "z", "ch": "c", "sh": "s", "n": "l", "r": "l", "f": "h"}
FUZZY_FINALS = {"ang": "an", "eng": "en", "ing": "in", "iang": "ian", "uang": "uan"}


# ------------------------------------------------------------------
# 術語表
# ------------------------------------------------------------------
def load_glossary(path):
    """回傳 {正確詞: [錯字, ...]}；檔案不存在回傳 {}。"""
    gl = {}
    if not path or not Path(path).exists():
        return gl
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        if ":" in line or "：" in line:
            right, wrongs = re.split(r"[:：]", line, maxsplit=1)
            gl[right.strip()] = [w.strip() for w in re.split(r"[,，、]", wrongs) if w.strip()]
        else:
            gl[line] = []
    return gl


def course_of(video):
    """影片屬於哪門課（5_review/courses.json）；沒登記的影片自己算一門課。"""
    f = REVIEW_DIR / "courses.json"
    courses = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    for cid, c in courses.items():
        if video in c.get("videos", []):
            return cid
    return video


def glossary_path(video):
    """這支影片用的術語表：同一門課共用一份。"""
    return REVIEW_DIR / "glossary" / f"{course_of(video)}.txt"


def load_rejected(path):
    """老師說「不對」的建議 {(原字, 建議)}：不再列出，也不自動修正。"""
    f = Path(path).with_name(Path(path).stem + "_rejected.json") if path else None
    return {tuple(x) for x in json.loads(f.read_text(encoding="utf-8"))} if f and f.exists() else set()


def terms_from_ocr(texts, lang, limit=40):
    """從畫面文字挑出術語：在好幾張投影片出現、又不是常見字的詞。"""
    counts = Counter()
    if lang == "zh":
        texts = [_s2t(t) for t in texts]          # OCR 常是簡體字
        for t in texts:
            seen = set()
            for run in CJK_RUN_RE.findall(t):
                for n in (2, 3, 4):
                    for i in range(len(run) - n + 1):
                        g = run[i:i + n]
                        if not (set(g) & ZH_FUNCTION_CHARS):
                            seen.add(g)
            counts.update(seen)                    # 每張投影片只算一次
        cands = [(g, c) for g, c in counts.items() if c >= 3]
        # 長的詞涵蓋短的詞時（同樣次數），只留長的
        cands.sort(key=lambda x: (-x[1] * len(x[0]), -len(x[0])))
        picked = []
        for g, c in cands:
            if any(g in p and counts[p] >= c * 0.8 for p in picked):
                continue
            picked.append(g)
            if len(picked) >= limit:
                break
        # 中文課常用英文投影片（例如計算機概論）：英文術語也一起提示
        return picked + terms_from_ocr(texts, "en", limit=limit // 2)
    for t in texts:
        seen = {w.lower() for w in EN_WORD_RE.findall(t) if len(w) >= 5 and w.isalpha()}
        counts.update(seen - EN_STOP)
    picked = []
    for w, c in counts.most_common():
        if c < 3:
            break
        # OCR 辨識錯的變體（pictur、combinatien）通常比正確寫法少見：和已選的詞很像就跳過
        if any(difflib.SequenceMatcher(None, w, p).ratio() >= 0.8 for p in picked):
            continue
        picked.append(w)
        if len(picked) >= limit:
            break
    return picked


def hotword_string(terms, lang, max_chars=None):
    max_chars = max_chars or (100 if lang == "zh" else 400)
    out, n = [], 0
    for t in terms:
        if n + len(t) + 1 > max_chars:
            break
        out.append(t)
        n += len(t) + 1
    return ("、" if lang == "zh" else ", ").join(out)


# ------------------------------------------------------------------
# 修正
# ------------------------------------------------------------------
_S2T = None


def _s2t(text):
    global _S2T
    if _S2T is None:
        try:
            from opencc import OpenCC
            _S2T = OpenCC("s2t")
        except Exception:
            _S2T = False
    if not _S2T:
        return text
    # OpenCC 會把「萬里」轉成「萬裏」：數量、距離後面的改回「里」
    return re.sub(r"(?<=[一二三四五六七八九十百千萬公英])裏", "里", _S2T.convert(text))


def _pinyin_func():
    try:
        from pypinyin import lazy_pinyin, Style
        initials = lambda s: lazy_pinyin(s, style=Style.INITIALS, strict=False)  # noqa: E731
        finals = lambda s: lazy_pinyin(s, style=Style.FINALS, strict=False)      # noqa: E731
        return initials, finals
    except Exception:
        return None


_KEY_CACHE = {}


def _fuzzy_key(word, funcs):
    """每個字的（聲母, 韻母），相近音視為相同。逐字計算並快取（長逐字稿也很快）。"""
    ini, fin = funcs
    key = []
    for ch in word:
        k = _KEY_CACHE.get(ch)
        if k is None:
            i, f = ini(ch)[0], fin(ch)[0]
            k = _KEY_CACHE[ch] = (FUZZY_INITIALS.get(i, i), FUZZY_FINALS.get(f, f))
        key.append(k)
    return tuple(key)


class Corrector:
    def __init__(self, glossary, auto_terms, lang, fuzzy_en=False, rejected=()):
        self.lang = lang
        self.fuzzy_en = fuzzy_en
        self.rejected = set(rejected)
        self.mappings = []                          # (錯字, 正確詞)
        for right, wrongs in glossary.items():
            for w in wrongs:
                self.mappings.append((w, right))
        self.mappings.sort(key=lambda x: -len(x[0]))   # 長的先換
        self.terms = list(dict.fromkeys(list(glossary) + list(auto_terms)))
        self.pinyin = _pinyin_func() if lang == "zh" else None
        self.zh_terms = []
        if self.pinyin:
            # 手動術語（2 字以上）都比對；自動術語只用 3～4 字的，降低誤改
            for t in self.terms:
                if re.fullmatch(f"[{CJK}]{{2,4}}", t) and (t in glossary or len(t) >= 3):
                    self.zh_terms.append((t, _fuzzy_key(t, self.pinyin)))
        self.changes = Counter()

    def __call__(self, text):
        if self.lang == "zh":
            text = _s2t(text)
        for wrong, right in self.mappings:
            if self.lang == "zh":
                if wrong in text:
                    self.changes[f"{wrong}→{right}"] += text.count(wrong)
                    text = text.replace(wrong, right)
            else:
                pat = re.compile(rf"\b{re.escape(wrong)}\b", re.I)
                text, n = pat.subn(right, text)
                if n:
                    self.changes[f"{wrong}→{right}"] += n
        if self.lang == "zh" and self.zh_terms:
            text = self._fix_zh(text)
        if self.lang == "en":
            text = self._join_split_terms(text)
            if self.fuzzy_en:
                text = self._fix_en(text)
        return text

    def _fix_zh(self, text):
        chars = list(text)
        i = 0
        while i < len(chars):
            done = False
            for term, key in self.zh_terms:
                n = len(term)
                window = "".join(chars[i:i + n])
                if len(window) < n or window == term or not re.fullmatch(f"[{CJK}]+", window):
                    continue
                if (window, term) in self.rejected:
                    continue
                if not (set(window) & set(term)):      # 至少要有一個字相同
                    continue
                if _s2t(window) == term:                 # 只是簡繁不同，不算錯
                    continue
                if _fuzzy_key(window, self.pinyin) == key:
                    chars[i:i + n] = list(term)
                    self.changes[f"{window}→{term}"] += 1
                    i += n
                    done = True
                    break
            if not done:
                i += 1
        return "".join(chars)

    def _join_split_terms(self, text):
        for t in self.terms:
            if " " in t or len(t) < 8 or not t.isalpha():
                continue
            for cut in range(3, len(t) - 2):
                a, b = t[:cut], t[cut:]
                pat = re.compile(rf"\b{a}\s+{b}(s?)\b", re.I)
                text, n = pat.subn(lambda m: t + m.group(1), text)
                if n:
                    self.changes[f"{a} {b}→{t}"] += n
        return text

    def _fix_en(self, text):
        terms = [t for t in self.terms if t.isalpha() and len(t) >= 6]
        lower_terms = {t.lower() for t in terms}

        def fix(m):
            w = m.group(0)
            lw = w.lower()
            if len(lw) < 6 or lw in lower_terms or lw in EN_COMMON:
                return w
            best = difflib.get_close_matches(lw, list(lower_terms), n=1, cutoff=0.88)
            if not best:
                return w
            t = best[0]
            if t[:2] != lw[:2] or abs(len(t) - len(lw)) > 2 or t.startswith(lw) or lw.startswith(t):
                return w                                 # 複數、詞尾變化不算錯字
            self.changes[f"{w}→{t}"] += 1
            return t
        return EN_WORD_RE.sub(fix, text)


def correct_segments(segments, corrector):
    """修正 Whisper 的每一句，回傳新的 list（不改原本的）。"""
    return [{**s, "text": corrector(s["text"])} for s in segments]
