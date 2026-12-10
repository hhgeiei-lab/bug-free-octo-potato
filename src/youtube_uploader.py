from __future__ import annotations

import argparse
import os
import json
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


def generate_metadata_via_ai(video_topic: str) -> dict:
    load_dotenv(ROOT / ".env")
    from ai_router import configured_providers, generate_text
    
    prompt = (
        "أنت مدير قناة يوتيوب محترف لقناة 'ليالي الحكاية'. "
        "بناءً على موضوع الفيديو أو العنوان التالي، قم بتوليد:\n"
        "1. عنوان جذاب ومثير (Title) بالعربية لا يتجاوز 70 حرفاً.\n"
        "2. وصف سينمائي مشوق (Description) بالعربية من أسطر قليلة يتضمن دعوة للمشاهدة.\n"
        "3. كلمات مفتاحية (Tags) مفصولة بفواصل.\n\n"
        "أجب بتنسيق JSON حصراً بالمفاتيح التالية: title, description, tags\n\n"
        f"الموضوع:\n{video_topic}"
    )
    
    title = f"ملخص حصري ومثير - ليالي الحكاية"
    description = "قصة سينمائية مشوقة وأحداث غامضة في ملخص حصري جديد على قناة ليالي الحكاية. لا تنسوا الإعجاب والاشتراك."
    tags = "ليالي الحكاية, ملخص فيلم, ملخص مسلسل, أفلام, مسلسلات, تشويق وغموض"
    
    try:
        if configured_providers():
            res = generate_text(prompt, max_tokens=600)
            text = res["text"]
            if "{" in text and "}" in text:
                start = text.find("{")
                end = text.rfind("}") + 1
                data = json.loads(text[start:end])
                title = data.get("title", title)
                description = data.get("description", description)
                tags = data.get("tags", tags)
    except Exception as e:
        print(f"[YouTubeUploader] AI metadata generation warning: {e}. Using defaults.")
        
    return {
        "title": title,
        "description": description,
        "tags": [t.strip() for t in tags.split(",") if t.strip()]
    }


def upload_video(video_path: str, title: str | None = None, description: str | None = None, tags: list[str] | None = None, privacy: str | None = None) -> dict:
    load_dotenv(ROOT / ".env")
    
    vid_path = Path(video_path)
    if not vid_path.is_absolute():
        vid_path = ROOT / vid_path
        
    if not vid_path.exists():
        raise FileNotFoundError(f"Video file not found: {vid_path}")
        
    if privacy is None:
        privacy = os.getenv("YOUTUBE_PRIVACY_STATUS", "unlisted")
        
    topic_name = vid_path.stem
    meta = generate_metadata_via_ai(topic_name)
    
    final_title = title or meta["title"]
    final_description = description or meta["description"]
    final_tags = tags or meta["tags"]
    
    from oauth_env import get_secret_path, get_token_path
    secret = get_secret_path()
    token = get_token_path("oauth/token.json")
        
    output_dir = ROOT / "output"
    output_dir.mkdir(parents=True, exist_ok=True)
    meta_record = {
        "title": final_title,
        "description": final_description,
        "tags": final_tags,
        "privacy": privacy,
        "video_path": str(vid_path)
    }
    
    if not secret.exists() or build is None:
        print(f"[YouTubeUploader] client_secret.json not found or Google API client missing. Saving video and metadata locally in output/ without error.")
        meta_file = output_dir / f"upload-meta-{vid_path.stem}.json"
        meta_file.write_text(json.dumps(meta_record, ensure_ascii=False, indent=2), encoding="utf-8")
        return {
            "status": "saved_locally",
            "reason": "client_secret.json not found or API client unavailable",
            "output_path": str(vid_path),
            "metadata": meta_record
        }
        
    credentials = None
    if token.exists():
        try:
            credentials = Credentials.from_authorized_user_file(str(token), SCOPES)
        except Exception:
            pass
            
    if not credentials or not credentials.valid:
        if credentials and credentials.expired and credentials.refresh_token:
            try:
                credentials.refresh(Request())
            except Exception:
                credentials = None
        if not credentials:
            try:
                flow = InstalledAppFlow.from_client_secrets_file(str(secret), SCOPES)
                flow.redirect_uri = 'urn:ietf:wg:oauth:2.0:oob'
                auth_url, _ = flow.authorization_url(prompt='consent')
                print(f'Please visit this URL to authorize this application: {auth_url}')
                code = input('Enter the authorization code: ')
                flow.fetch_token(code=code)
                credentials = flow.credentials
            except Exception as e:
                print(f"[YouTubeUploader] OAuth flow warning: {e}. Saving locally.")
                return {
                    "status": "saved_locally",
                    "reason": f"OAuth authentication failed: {e}",
                    "output_path": str(vid_path),
                    "metadata": meta_record
                }
        token.parent.mkdir(parents=True, exist_ok=True)
        token.write_text(credentials.to_json(), encoding="utf-8")
        
    try:
        youtube = build("youtube", "v3", credentials=credentials)
        body = {
            "snippet": {
                "title": final_title,
                "description": final_description,
                "tags": final_tags,
                "categoryId": "24",
                "defaultLanguage": "ar",
            },
            "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False},
        }
        request = youtube.videos().insert(
            part="snippet,status",
            body=body,
            media_body=MediaFileUpload(str(vid_path), mimetype="video/mp4", resumable=True),
        )
        response = request.execute()
        res_info = {
            "status": "uploaded",
            "video_id": response["id"],
            "url": f"https://youtu.be/{response['id']}",
            "privacy": privacy,
            "metadata": meta_record
        }
        print(f"[YouTubeUploader] Successfully uploaded to YouTube! URL: {res_info['url']}")
        return res_info
    except Exception as e:
        print(f"[YouTubeUploader] Upload error: {e}. Saving locally in output/.")
        meta_file = output_dir / f"upload-meta-{vid_path.stem}.json"
        meta_file.write_text(json.dumps(meta_record, ensure_ascii=False, indent=2), encoding="utf-8")
        return {
            "status": "saved_locally",
            "reason": str(e),
            "output_path": str(vid_path),
            "metadata": meta_record
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Upload video to YouTube or save metadata locally.")
    parser.add_argument("--video", required=True)
    parser.add_argument("--title", default=None)
    parser.add_argument("--description", default=None)
    parser.add_argument("--privacy", default=None)
    args = parser.parse_args()
    res = upload_video(args.video, title=args.title, description=args.description, privacy=args.privacy)
    print(json.dumps(res, ensure_ascii=False, indent=2))
