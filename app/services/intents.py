import re
from typing import Optional

ORDER_KEYWORDS = [
    "order",
    "tracking",
    "shipment",
    "shipping status",
    "where is my",
    "deliver",
]


def detect_order_intent(text: str) -> bool:
    lowered = text.lower()
    return any(keyword in lowered for keyword in ORDER_KEYWORDS)


def extract_order_id(text: str) -> Optional[str]:
    match = re.search(r"(#?\d{4,})", text)
    if match:
        return match.group(1)
    return None