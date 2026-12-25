"""
關鍵字檢索用的翻譯：問題和影片不同語言時（例如用中文問英文課），
BM25 比對不到任何字，所以先把問題翻成影片的語言再比對。

後端（settings.json 的 translate_backend）：
    "auto"   : 先用 google，失敗（沒網路、被限流）就改用 marian（預設）
    "google" : deep-translator 套件呼叫 Google 翻譯網頁版，免費、不用金鑰，需要網路
               pip install deep-translator
               實測：短時間大量呼叫會被 Google 擋（TooManyRequests）
    "marian" : Helsinki-NLP 的 opus-mt 翻譯模型，在自己電腦跑（transformers 已安裝），
               免費、離線，第一次下載約 300 MB；需要 pip install sentencepiece
    "argos"  : Argos Translate，離線、免費，第一次會下載約 100 MB 的語言包
               pip install argostranslate
    "none"   : 不翻譯

翻過的句子會存在 cache/translations.json，同一個問題不會再翻第二次。
翻譯失敗（沒網路、套件沒裝）時回傳 None，檢索照常進行，只是少了翻譯。
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CJK_RE = re.compile(r"[一-鿿]")
LATIN_WORD_RE = re.compile(r"[A-Za-z]{2,}")


def text_lang(text):
    """粗略判斷語言：中文字數 >= 英文單字數 就算中文（zh），否則英文（en）。"""
    cjk = len(CJK_RE.findall(text))
    latin = len(LATIN_WORD_RE.findall(text))
    if cjk == 0 and latin == 0:
        return None
    return "zh" if cjk >= latin else "en"


class Translator:
    GOOGLE_CODES = {"zh": "zh-TW", "en": "en"}

    MARIAN = {("zh", "en"): "Helsinki-NLP/opus-mt-zh-en", ("en", "zh"): "Helsinki-NLP/opus-mt-en-zh"}

    def __init__(self, backend="auto", cache_path="cache/translations.json"):
        self.backend = backend
        self._google_failures = 0
        self._marian = {}
        self.cache_path = ROOT / cache_path
        self.cache = {}
        self.error = None            # 最近一次失敗的原因（給畫面顯示）
        self._argos_ready = set()
        if self.cache_path.exists():
            try:
                self.cache = json.load(open(self.cache_path, encoding="utf-8"))
            except Exception:
                self.cache = {}

    def _save(self):
        try:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            json.dump(self.cache, open(self.cache_path, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        except Exception:
            pass

    def translate(self, text, target):
        """把 text 翻成 target（"zh" 或 "en"）；失敗回傳 None。"""
        text = text.strip()
        if not text or self.backend == "none":
            return None
        key = f"{target}|{text}"
        if key in self.cache:
            return self.cache[key]
        backends = {"auto": ["google", "marian"]}.get(self.backend, [self.backend])
        out = None
        for b in backends:
            if b == "google" and self._google_failures >= 3:
                continue                          # 連續失敗（被擋）就先不用，省下等待時間
            try:
                out = {"google": self._google, "marian": self._marian_translate,
                       "argos": self._argos}[b](text, target)
                if b == "google":
                    self._google_failures = 0
                if out:
                    break
            except Exception as e:
                self.error = f"{b}: {type(e).__name__}: {str(e)[:120]}"
                if b == "google":
                    self._google_failures += 1
        if out:
            self.cache[key] = out
            self._save()
        return out

    def _google(self, text, target):
        from deep_translator import GoogleTranslator
        return GoogleTranslator(source="auto", target=self.GOOGLE_CODES[target]).translate(text)

    def _marian_translate(self, text, target):
        source = "en" if target == "zh" else "zh"
        pair = (source, target)
        if pair not in self._marian:
            import torch
            from transformers import MarianMTModel, MarianTokenizer
            device = "cuda" if torch.cuda.is_available() else "cpu"
            name = self.MARIAN[pair]
            self._marian[pair] = (MarianTokenizer.from_pretrained(name),
                                  MarianMTModel.from_pretrained(name).to(device).eval(), device)
        tok, model, device = self._marian[pair]
        import torch
        batch = tok([text], return_tensors="pt", truncation=True, max_length=256).to(device)
        with torch.no_grad():
            ids = model.generate(**batch, max_new_tokens=128, num_beams=4)
        return tok.decode(ids[0], skip_special_tokens=True)

    def _argos(self, text, target):
        import argostranslate.package
        import argostranslate.translate
        source = "en" if target == "zh" else "zh"
        pair = (source, target)
        if pair not in self._argos_ready:
            installed = {(p.from_code, p.to_code) for p in argostranslate.package.get_installed_packages()}
            if pair not in installed:          # 第一次使用：下載語言包
                argostranslate.package.update_package_index()
                pkg = next(p for p in argostranslate.package.get_available_packages()
                           if p.from_code == source and p.to_code == target)
                argostranslate.package.install_from_path(pkg.download())
            self._argos_ready.add(pair)
        return argostranslate.translate.translate(text, source, target)


def load_translator(settings):
    backend = settings.get("translate_backend", "auto")
    if backend in (None, "", "none"):
        return None
    return Translator(backend, settings.get("translate_cache", "cache/translations.json"))
