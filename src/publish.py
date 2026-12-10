from __future__ import annotations

import argparse
import os
from pathlib import Path

from dotenv import load_dotenv

try:
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
except ImportError:
    InstalledAppFlow = Credentials = Request = build = MediaFileUpload = None


SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
ROOT = Path(__file__).resolve().parents[1]


def publish(video: str, title: str, description: str, privacy: str = "private", approved: bool = False) -> dict:
    load_dotenv(ROOT / ".env")
    if os.getenv("PUBLISH", "false").lower() != "true":
        return {
            "status": "blocked",
            "reason": "Publishing is disabled.",
            "next": "Set PUBLISH=true only after you approve the channel and target video.",
        }
    automatic_private = os.getenv("AUTO_PUBLISH_PRIVATE", "false").lower() == "true"
    if privacy == "public" and not approved:
        return {
            "status": "blocked",
            "reason": "Public publishing requires per-video approval.",
            "next": "Use --approve-upload only after the exact public video is reviewed.",
        }
    if not approved and not (automatic_private and privacy == "private"):
        return {
            "status": "blocked",
            "reason": "Publishing requires one-time automatic-private opt-in or per-video approval.",
            "next": "Review the workflow; set AUTO_PUBLISH_PRIVATE=true only for private uploads, or use --approve-upload.",
        }
    if privacy not in {"private", "unlisted", "public"}:
        return {"status": "blocked", "reason": "Only private, unlisted, and public uploads are supported."}
    if build is None:
        return {"status": "blocked", "reason": "Google API packages are not installed"}
    from oauth_env import get_secret_path, get_token_path
    secret = get_secret_path()
    token = get_token_path("oauth/token.json")
    if not secret.exists():
        return {"status": "blocked", "reason": f"Missing OAuth client secret: {secret}", "next": "Place it at that path"}
    if automatic_private and not approved and not token.exists():
        return {
            "status": "blocked",
            "reason": "No owner-authorized YouTube OAuth token exists yet.",
            "next": "Complete OAuth once through an owner-initiated private upload before enabling the scheduled task.",
        }
    video_path = Path(video)
    if not video_path.is_absolute():
        video_path = ROOT / video_path
    if not video_path.exists():
        return {"status": "blocked", "reason": f"Video not found: {video_path}"}

    credentials = None
    if token.exists():
        credentials = Credentials.from_authorized_user_file(str(token), SCOPES)
    if not credentials or not credentials.valid:
        if credentials and credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(secret), SCOPES)
            credentials = flow.run_local_server(port=0)
        token.parent.mkdir(parents=True, exist_ok=True)
        token.write_text(credentials.to_json(), encoding="utf-8")

    youtube = build("youtube", "v3", credentials=credentials)
    body = {
        "snippet": {
            "title": title,
            "description": description,
            "categoryId": "27",
        },
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False},
    }
    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=MediaFileUpload(str(video_path), mimetype="video/mp4", resumable=True),
    )
    response = request.execute()
    return {
        "status": "published",
        "video_id": response["id"],
        "url": f"https://youtu.be/{response['id']}",
        "privacy": privacy,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", required=True)
    parser.add_argument("--title", default="Beyond the Frame")
    parser.add_argument("--description", default="Real-world visual documentary. General audience; not made for kids.")
    parser.add_argument("--privacy", choices=["private", "unlisted", "public"], default="private")
    parser.add_argument("--approve-upload", action="store_true")
    args = parser.parse_args()
    result = publish(args.video, args.title, args.description, args.privacy, args.approve_upload)
    print(result)
    if result["status"] != "published":
        raise SystemExit(2)

