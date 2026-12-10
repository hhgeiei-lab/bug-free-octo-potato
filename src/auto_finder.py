from __future__ import annotations

import json
import os
from pathlib import Path

import yt_dlp
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]


def get_processed_videos() -> list[str]:
    load_dotenv(ROOT / ".env")
    processed_path = ROOT / os.getenv("PROCESSED_VIDEOS_PATH", "processed_videos.json")
    if not processed_path.exists():
        return []
    try:
        data = json.loads(processed_path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return data
    except Exception:
        pass
    return []


def mark_video_processed(video_url_or_id: str) -> None:
    load_dotenv(ROOT / ".env")
    processed_path = ROOT / os.getenv("PROCESSED_VIDEOS_PATH", "processed_videos.json")
    processed = get_processed_videos()
    if video_url_or_id not in processed:
        processed.append(video_url_or_id)
        processed_path.write_text(json.dumps(processed, ensure_ascii=False, indent=2), encoding="utf-8")


def find_trending_summary_video(queries: list[str] | None = None) -> str:
    processed = set(get_processed_videos())
    if not queries:
        queries = ["ملخص فيلم", "ملخص مسلسل", "أفضل ملخص فيلم تشويقي"]

    ydl_opts = {
        'extract_flat': True,
        'max_downloads': 10,
        'quiet': True,
    }

    for query in queries:
        search_query = f"ytsearch10:{query}"
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                result = ydl.extract_info(search_query, download=False)
                entries = result.get('entries', []) if result else []
                for entry in entries:
                    url = entry.get('url') or f"https://www.youtube.com/watch?v={entry.get('id')}"
                    vid_id = entry.get('id') or url
                    if vid_id not in processed and url not in processed:
                        print(f"[AutoFinder] Found trending summary video: {url} ({entry.get('title', '')})")
                        return url
        except Exception as e:
            print(f"[AutoFinder] Search error for query '{query}': {e}")
            continue

    # Fallback default video if search didn't yield un-processed
    fallback = "https://youtu.be/w97fD1y5ens"
    if fallback not in processed:
        return fallback
    return fallback


if __name__ == "__main__":
    print(f"Selected video: {find_trending_summary_video()}")
