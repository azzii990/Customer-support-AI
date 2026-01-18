import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

import httpx


def log_event(log_path: Path, payload: Dict[str, Any]) -> Dict[str, Any]:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    record = dict(payload)
    record["timestamp"] = datetime.now(timezone.utc).isoformat()

    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=True) + "\n")

    return record


async def send_webhook(url: str, payload: Dict[str, Any], timeout_s: float) -> None:
    async with httpx.AsyncClient(timeout=timeout_s) as client:
        await client.post(url, json=payload)