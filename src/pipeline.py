from __future__ import annotations

import asyncio
import csv
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import sys

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from ai_router import configured_providers, generate_original_film_script
from analytics import diagnose_performance
from film_engine import build_story, story_package
from fetch_footage import fetch_one
from narration import synthesize
from schedule import recommend_best_slots
from video_generator import load_cleared_footage, make_video
from youtube_policy import validate_output


CONTENT_MODE = "fiction-film"


def _read_analytics(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def _selected_sources(manifest: dict, footage: list[Path]) -> list[dict]:
    selected_paths = {path.resolve() for path in footage}
    sources = []
    for clip in manifest.get("clips", []):
        clip_path = (ROOT / clip.get("path", "")).resolve()
        if clip_path not in selected_paths:
            continue
        sources.append({
            "title": clip.get("title") or clip_path.stem,
            "provider": clip.get("provider", ""),
            "creator": clip.get("creator", ""),
            "license": clip.get("license", ""),
            "license_url": clip.get("license_url", ""),
            "source_url": clip.get("source_url", ""),
            "attribution": clip.get("attribution", ""),
        })
    return sources


async def main() -> dict:
    load_dotenv(ROOT / ".env")
    output_dir = ROOT / "output"
    report_dir = ROOT / "reports"
    output_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)

    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%d-%H%M%S")
    identity_path = ROOT / os.getenv("CHANNEL_IDENTITY", "channel_identity.json")
    identity = json.loads(identity_path.read_text(encoding="utf-8"))
    story = build_story(now.date())
    providers = configured_providers()
    story_authoring = {
        "method": "original_local_story_seed",
        "provider": None,
        "model": None,
    }
    if os.getenv("AI_FILM_SCRIPT", "false").lower() == "true" and providers:
        result = generate_original_film_script(
            f"Title: {story['title']}\nGenre: {story['genre']}\n"
            f"Logline: {story['logline']}\nHook: {story['hook']}"
        )
        story["script"] = result["text"]
        story_authoring = {
            "method": "configured_text_model",
            "provider": result["provider"],
            "model": result["model"],
        }

    script_path = output_dir / f"film-script-{stamp}.txt"
    script_path.write_text(story["script"].strip() + "\n", encoding="utf-8")
    package_path = output_dir / f"film-package-{stamp}.json"
    package = story_package(story)
    package.update({
        "channel": identity["name"],
        "script_path": str(script_path),
        "story_authoring": story_authoring,
    })
    package_path.write_text(json.dumps(package, ensure_ascii=False, indent=2), encoding="utf-8")

    audio_path = await synthesize(
        script_path,
        output_dir / f"film-narration-{stamp}.mp3",
        os.getenv("EDGE_TTS_VOICE", "ar-SA-HamedNeural"),
    )
    narration_status = {
        "status": "generated",
        "voice": os.getenv("EDGE_TTS_VOICE", "ar-SA-HamedNeural"),
        "path": str(audio_path),
        "music": "not_added; no cleared score is available",
        "sound_effects": "not_added; no cleared effects are available",
    }

    manifest_path = ROOT / "footage" / "manifest.json"
    footage_issue = None
    footage_fetch = {"status": "not_needed"}
    footage = []
    if manifest_path.exists():
        try:
            footage = load_cleared_footage(
                ROOT,
                content_mode=CONTENT_MODE,
                content_id=story["id"],
            )
        except ValueError as error:
            footage_issue = str(error)

    if not footage and not footage_issue:
        try:
            footage_fetch = fetch_one(
                story["footage_query"],
                content_mode=CONTENT_MODE,
                content_id=story["id"],
            )
            footage = load_cleared_footage(
                ROOT,
                content_mode=CONTENT_MODE,
                content_id=story["id"],
            )
        except (requests.RequestException, RuntimeError, ValueError) as error:
            footage_fetch = {"status": "failed", "error": str(error)}
            footage_issue = str(error)

    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {"clips": []}
    source_attributions = _selected_sources(manifest, footage)
    video = None
    if footage and not footage_issue:
        video_path = output_dir / f"film-{story['id']}-{stamp}.mp4"
        video = make_video(video_path, footage, audio_path)
        video["source"] = "rights-cleared live-action source footage"
        video["visual_representation"] = (
            "Real sourced footage; the project does not currently generate video scenes with AI."
        )
        policy = validate_output(video["path"], video["width"], video["height"], video["fps"])
        policy["copyright_review_required"] = True
        policy["provenance_review_required_before_public_use"] = bool(source_attributions)
    else:
        policy = {
            "compliant": False,
            "issues": [
                "No matching rights-cleared film footage is available; screenplay and shot prompts are not a finished video."
            ],
            "copyright_review_required": True,
            "provenance_review_required_before_public_use": True,
            "monetization_note": "YouTube determines monetization eligibility; no copyright or revenue outcome is guaranteed.",
        }

    analytics_rows = _read_analytics(ROOT / "data" / "youtube_analytics.csv")
    performance = diagnose_performance(analytics_rows)
    if performance["status"] == "analyzed":
        improvement_plan = list(dict.fromkeys(
            action
            for diagnosis in performance["diagnoses"]
            for action in diagnosis["actions"]
        ))
    else:
        improvement_plan = [
            "Collect enough impressions and watch history before attributing low views to a title, thumbnail, or retention issue.",
            "Test a different original premise and opening hook; do not infer performance from story genre alone.",
        ]

    if source_attributions:
        next_actions = [
            "Review each source and its license/provenance before public reuse.",
            "Review the cut, voiceover, and attribution.",
        ]
    else:
        next_actions = [
            "Configure a licensed video-generation provider or add rights-cleared footage tagged for this story.",
            "Add a licensed score/effects track only after documenting its rights; no effects or music were invented as a fallback.",
        ]
    next_actions.extend([
        "Import YouTube Analytics after owner-authorized OAuth setup to diagnose CTR, retention, and reach.",
        "No channel rename, profile upload, or public upload is performed by this local pipeline.",
    ])

    ai_status = {
        "configured_providers": [provider.name for provider in providers],
        "story_authoring": story_authoring,
        "video_generation": "not_configured",
    }
    report = {
        "created_at": now.isoformat(),
        "project": str(ROOT),
        "channel_identity": identity["name"],
        "idea": {
            "title": story["title"],
            "angle": story["logline"],
            "audience": "General audience; not made for kids",
            "content_mode": CONTENT_MODE,
        },
        "story": {
            "package_path": str(package_path),
            "script_path": str(script_path),
            "story_id": story["id"],
            "genre": story["genre"],
            "hook": story["hook"],
            "story_authoring": story_authoring,
            "originality_note": package["originality_note"],
        },
        "production": {
            "status": "ready_for_review" if video else "storyboard_ready_video_blocked",
            "footage_fetch": footage_fetch,
            "footage_manifest": str(manifest_path),
            "footage_clip_count": len(footage),
            "visual_generation": ai_status["video_generation"],
            "visual_prompts_prepared": len(story["scenes"]),
            "visual_source_type": (
                "rights-cleared live-action footage" if video else "no final visuals generated"
            ),
            "blocker": footage_issue if footage_issue else (
                None if video else "No matching cleared film footage or configured video-generation service."
            ),
            "no_cartoon_or_child_directed_content": True,
        },
        "video": video,
        "narration": narration_status,
        "source_attributions": source_attributions,
        "ai_router": ai_status,
        "policy": policy,
        "performance_analysis": performance,
        "next_video_improvement_plan": improvement_plan,
        "analytics_data": str(ROOT / "data" / "youtube_analytics.csv"),
        "recommended_publish_slots": recommend_best_slots(os.getenv("AUDIENCE_TIMEZONE", "UTC")),
        "publish": {
            "status": "awaiting_owner_oauth_and_private_publish_opt_in",
            "automatically_publish": False,
            "privacy": "private",
            "note": "The project does not publish automatically; owner-authorized OAuth and an explicit private-upload approval are required.",
        },
        "next_actions": next_actions,
    }
    report_path = report_dir / f"report-{stamp}.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"\nFILM_PACKAGE={package_path}")
    print(f"READY_VIDEO={video['path'] if video else 'none'}")
    print(f"REPORT={report_path}")
    return report


if __name__ == "__main__":
    asyncio.run(main())
