from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def run_daily_pipeline() -> None:
    print("[DailyRunner] Starting automated daily workflow for 'ليالي الحكاية'...")

    # Step 1: Find trending summary video via auto_finder
    from auto_finder import find_trending_summary_video, mark_video_processed
    target_url = find_trending_summary_video()
    if not target_url:
        print("[DailyRunner] No new trending videos found.")
        return

    print(f"[DailyRunner] Selected target video for remix: {target_url}")

    # Step 2: Remix video (transcript -> AI rewrite -> Edge-TTS -> FFmpeg transform)
    from video_remixer import remix_video
    remix_result = remix_video(target_url)
    if remix_result.get("status") != "success":
        raise RuntimeError(f"Video remix failed: {remix_result}")

    output_video = remix_result["output_path"]
    print(f"[DailyRunner] Remixed video successfully generated at: {output_video}")

    # Mark as processed in processed_videos.json
    mark_video_processed(target_url)

    # Step 3: Upload or save via youtube_uploader
    from youtube_uploader import upload_video
    privacy_status = os.getenv("YOUTUBE_PRIVACY_STATUS", "unlisted")
    print(f"[DailyRunner] Uploading/saving video with privacy status: {privacy_status}...")
    
    upload_result = upload_video(output_video, privacy=privacy_status)
    print(f"[DailyRunner] Daily workflow completed successfully! Result:")
    print(json.dumps(upload_result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run daily YouTube automation pipeline.")
    parser.parse_args()
    run_daily_pipeline()
