from __future__ import annotations

import csv
import os
from datetime import date
from pathlib import Path

from dotenv import load_dotenv
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

from analytics import fetch_youtube_analytics


ROOT = Path(__file__).resolve().parents[1]
SCOPES = ["https://www.googleapis.com/auth/yt-analytics.readonly"]


def main() -> None:
    load_dotenv(ROOT / ".env")
    from oauth_env import get_secret_path, get_token_path
    secret = get_secret_path()
    token = get_token_path("oauth/analytics_token.json")
    if not secret.is_file():
        raise FileNotFoundError(
            f"Missing OAuth client secret at {secret}. Owner must configure Google OAuth first."
        )

    credentials = None
    if token.is_file():
        credentials = Credentials.from_authorized_user_file(str(token), SCOPES)
    if not credentials or not credentials.valid or not credentials.has_scopes(SCOPES):
        if credentials and credentials.expired and credentials.refresh_token and credentials.has_scopes(SCOPES):
            credentials.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(secret), SCOPES)
            credentials = flow.run_local_server(port=0)
        token.parent.mkdir(parents=True, exist_ok=True)
        token.write_text(credentials.to_json(), encoding="utf-8")

    rows = fetch_youtube_analytics(credentials)
    destination = ROOT / "data" / "youtube_analytics.csv"
    destination.parent.mkdir(parents=True, exist_ok=True)
    headers = [
        "video", "views", "estimatedMinutesWatched", "averageViewDuration",
        "averageViewPercentage", "subscribersGained", "impressions",
        "impressionsClickThroughRate",
    ]
    with destination.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Fetched {len(rows)} video rows through YouTube Analytics API.")
    print(f"Saved: {destination}")


if __name__ == "__main__":
    main()
