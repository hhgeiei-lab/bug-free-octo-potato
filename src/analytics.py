from __future__ import annotations

import csv
import json
from datetime import date, timedelta
from pathlib import Path


def _number(row: dict, *keys: str) -> float | None:
    for key in keys:
        value = row.get(key)
        if value in (None, ""):
            continue
        try:
            return float(str(value).replace("%", "").replace(",", ""))
        except ValueError:
            continue
    return None


def _ctr(row: dict) -> float | None:
    value = _number(row, "impressionsClickThroughRate", "CTR", "Impressions click-through rate")
    if value is not None and 0 <= value <= 1:
        return value * 100
    return value


def diagnose_performance(rows: list[dict]) -> dict:
    if not rows:
        return {
            "status": "insufficient_data",
            "summary": "No YouTube Analytics rows were available; a video-specific diagnosis is not possible yet.",
            "diagnoses": [],
            "caveat": "Import Analytics data after a video has enough impressions and watch history.",
        }

    ctr_values = [value for row in rows if (value := _ctr(row)) is not None]
    reach_values = [value for row in rows if (value := _number(
        row, "impressions", "Impressions"
    )) is not None]
    retention_values = [value for row in rows if (value := _number(
        row, "averageViewPercentage", "Average percentage viewed", "avg_view_percentage"
    )) is not None]
    median_ctr = sorted(ctr_values)[len(ctr_values) // 2] if ctr_values else None
    median_retention = sorted(retention_values)[len(retention_values) // 2] if retention_values else None
    diagnoses = []

    for row in rows:
        title = row.get("video") or row.get("Video title") or row.get("title") or row.get("videoId") or "Unknown video"
        views = _number(row, "views", "Views") or 0
        impressions = _number(row, "impressions", "Impressions")
        ctr = _ctr(row)
        retention = _number(row, "averageViewPercentage", "Average percentage viewed", "avg_view_percentage")
        concerns = []
        actions = []

        if impressions is not None and impressions >= 500 and ctr is not None and ctr < 3:
            concerns.append("click-through rate is low despite meaningful impressions")
            actions.append("Test a clearer, accurate title and a simpler high-contrast thumbnail.")
        if retention is not None and retention < 30:
            concerns.append("average viewed percentage is low")
            actions.append("Make the opening 5–15 seconds show the promised real-world reveal sooner; remove slow setup.")
        if impressions is not None and impressions < 500 and views < 100:
            concerns.append("reach/impressions are too low to judge packaging confidently")
            actions.append("Build a related follow-up topic and wait for more impressions before changing title/thumbnail.")
        if not concerns:
            concerns.append("no single weak metric is evident in the available data")
            actions.append("Compare against channel medians and review traffic sources before changing the format.")

        diagnoses.append({
            "video": title,
            "views": int(views),
            "impressions": int(impressions) if impressions is not None else None,
            "ctr_percent": round(ctr, 2) if ctr is not None else None,
            "average_viewed_percent": round(retention, 2) if retention is not None else None,
            "concerns": concerns,
            "actions": actions,
        })

    return {
        "status": "analyzed",
        "videos_analyzed": len(diagnoses),
        "channel_medians": {
            "ctr_percent": round(median_ctr, 2) if median_ctr is not None else None,
            "average_viewed_percent": round(median_retention, 2) if median_retention is not None else None,
        },
        "diagnoses": diagnoses,
        "caveat": "These are diagnostic signals, not proof of causation; review traffic sources and compare similar videos.",
    }


def import_youtube_csv(csv_path: str, state_path: Path) -> dict:
    csv_file = Path(csv_path)
    rows = []
    if csv_file.exists():
        with csv_file.open(newline="", encoding="utf-8-sig") as handle:
            rows = list(csv.DictReader(handle))
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    return diagnose_performance(rows)


def fetch_youtube_analytics(credentials, start_date: date | None = None) -> list[dict]:
    from googleapiclient.discovery import build

    end_date = date.today() - timedelta(days=1)
    start_date = start_date or end_date - timedelta(days=89)
    service = build("youtubeAnalytics", "v2", credentials=credentials)
    response = service.reports().query(
        ids="channel==MINE",
        startDate=start_date.isoformat(),
        endDate=end_date.isoformat(),
        metrics="views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained,impressions,impressionsClickThroughRate",
        dimensions="video",
        sort="-views",
        maxResults=200,
    ).execute()
    headers = [header["name"] for header in response.get("columnHeaders", [])]
    return [dict(zip(headers, values)) for values in response.get("rows", [])]
