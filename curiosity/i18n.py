"""Language of a publication. Never translate or rewrite user-provided copy."""
LANGUAGES = ("zh-CN", "en")


def language(obj):
    value = obj.get("language", "zh-CN")
    if value not in LANGUAGES:
        raise ValueError("language must be zh-CN or en")
    return value


class Copy:
    def __init__(self, lang):
        self.lang = lang
        self.english = lang == "en"

    def __call__(self, zh, en):
        return en if self.english else zh

    def count(self, n, pad=False):
        label = f"{n:02}" if pad else str(n)
        return label + self(" 篇", " story" if n == 1 else " stories")

    def edition(self, day):
        return self(day + " 期", "Edition of " + day)

    def script(self, script):
        # This template is trusted source code. Substitutions never touch article data.
        if not self.english:
            return script
        for old, new in (
            ("★ 已收藏", "★ Saved"), ("☆ 收藏", "☆ Save"),
            ("total+' 篇'", "total+(total===1?' story':' stories')"),
            ("没有匹配的文章", "No matching stories"),
            ("浏览器未允许本地保存", "This browser blocked local storage"),
        ):
            script = script.replace(old, new)
        return script
