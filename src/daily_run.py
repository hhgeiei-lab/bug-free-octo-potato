from __future__ import annotations

import json
import os
import argparse
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare today's original short-film draft for review.")
    parser.add_argument(
        "--approve-upload",
        action="store_true",
        help="Approve upload of today's exact video as private (requires PUBLISH=true).",
    )
    args = parser.parse_args()
    subprocess.run([sys.executable, str(ROOT / "src" / "gemini_drama_pipeline.py")], check=True)
    recent_videos = sorted(
        (ROOT / "output").glob("gemini-drama-part1-*.mp4"),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )
    if not recent_videos:
        raise RuntimeError("Gemini pipeline completed without producing a video.")
    video_path = recent_videos[0]

    public_auto = os.getenv("YOUTUBE_PRIVACY_STATUS", "private").lower() == "public"
    private_auto = os.getenv("AUTO_PUBLISH_PRIVATE", "false").lower() == "true"
    if not args.approve_upload and not public_auto and not private_auto:
        print("Review required. No upload attempted; pass --approve-upload to approve this exact video.")
        return
    if os.getenv("PUBLISH", "false").lower() != "true":
        raise RuntimeError("Upload approval was provided, but PUBLISH is not enabled in .env.")

    privacy_status = "public" if public_auto else "private"
    publish_args = [
        sys.executable,
        str(ROOT / "src" / "publish.py"),
        "--video", str(video_path),
        "--title", "المفتاح المفقود | ليلى وعمر – الجزء الأول",
        "--description",
        "قصة درامية عربية مشوقة من سلسلة ليالي الأسرار. ماذا يخفي الظرف الأحمر ومفتاح البيت القديم؟ تابعوا الجزء الأول.",
        "--privacy", privacy_status,
    ]
    if args.approve_upload or public_auto:
        publish_args.append("--approve-upload")
    subprocess.run(publish_args, check=True)


if __name__ == "__main__":
    main()
