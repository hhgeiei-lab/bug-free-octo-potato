from __future__ import annotations

from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def recommend_best_slots(timezone_name: str = "UTC") -> list[str]:
    try:
        tz = ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError:
        tz = timezone.utc
    # Start with viewer-available evening bands; analytics can replace these heuristically.
    now = datetime.now(tz)
    candidates = [18, 19, 20, 21]
    return [now.replace(hour=h, minute=30, second=0, microsecond=0).isoformat() for h in candidates]

