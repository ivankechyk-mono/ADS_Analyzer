import re

CATEGORY_LABELS = {
    "benefit": "Вигода (0%, безкоштовно)",
    "speed":   "Швидкість",
    "simple":  "Простота",
    "other":   "Інші",
}

CATEGORIES = {
    "benefit": [
        r"0%", r"безкоштовн", r"без комісі", r"вигідн", r"економ",
        r"знижк", r"кешбек", r"cashback", r"безплатн", r"free",
    ],
    "speed": [
        r"швидко", r"за хвилин", r"миттєво", r"одразу", r"за \d+ хв",
        r"за \d+ хвилин", r"за \d+ секунд", r"моментальн", r"зараз",
        r"today", r"instantly",
    ],
    "simple": [
        r"просто", r"легко", r"без зайв", r"в 1 клік", r"без паперів",
        r"без бюрократі", r"онлайн", r"автоматичн", r"просту",
    ],
}


def classify(text: str) -> str:
    text_lower = str(text).lower()
    for category, patterns in CATEGORIES.items():
        for pattern in patterns:
            if re.search(pattern, text_lower):
                return category
    return "other"
