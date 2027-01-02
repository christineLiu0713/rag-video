"""Gemini 忙線或額度用完時，自動改用備用模型，不會整個失敗。"""


class Fallback:
    def __init__(self, main, spare):
        self.main, self.spare, self.down = main, spare, False

    def json(self, system, user, schema=None, **kw):
        if not self.down:
            try:
                return self.main.json(system, user, schema, **{"retries": 2, **kw})
            except Exception as e:
                if not any(x in str(e) for x in ("503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED", "404", "504", "DEADLINE")):
                    raise
                self.down = True               # 這次執行接下來都用備用的，不再等
                print(f"    {self.main.model if hasattr(self.main, 'model') else '主要模型'} 忙線或不能用，改用備用模型", flush=True)
        return self.spare.json(system, user, schema, **kw)
