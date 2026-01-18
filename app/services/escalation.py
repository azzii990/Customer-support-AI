from typing import Iterable

ANGRY_KEYWORDS = [
    "angry",
    "furious",
    "upset",
    "frustrated",
    "disappointed",
    "terrible",
    "worst",
    "sucks",
    "unacceptable",
]

PAYMENT_KEYWORDS = [
    "chargeback",
    "charged twice",
    "double charged",
    "fraud",
    "dispute",
    "unauthorized",
    "stolen",
    "payment dispute",
]

LEGAL_KEYWORDS = [
    "legal",
    "lawsuit",
    "lawyer",
    "attorney",
    "police",
]


def _contains_any(text: str, keywords: Iterable[str]) -> bool:
    lowered = text.lower()
    return any(keyword in lowered for keyword in keywords)


def detect_payment_issue(text: str) -> bool:
    return _contains_any(text, PAYMENT_KEYWORDS)


def should_escalate(
    text: str,
    low_confidence: bool = False,
    order_not_found: bool = False,
    payment_issue: bool = False,
) -> bool:
    if low_confidence or order_not_found or payment_issue:
        return True
    if _contains_any(text, ANGRY_KEYWORDS):
        return True
    if _contains_any(text, LEGAL_KEYWORDS):
        return True
    return False