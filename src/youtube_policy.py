from __future__ import annotations

YOUTUBE_REQUIREMENTS = {
    "container": "MP4 (H.264)",
    "resolution": "1920x1080 or better",
    "frame_rate": "24-60 fps",
    "audio": "Optional; exported videos are silent unless a cleared audio track is added",
    "aspect_ratio": "16:9",
    "rights": "100% original or properly licensed assets",
    "audience": "General audience; no made-for-kids designation unless genuinely applicable",
    "safety": "No misleading metadata, spam, sexual, hateful, violent, or policy-evading content",
}


def validate_output(video_path: str, width: int, height: int, fps: int) -> dict:
    issues = []
    if (width, height) != (1920, 1080):
        issues.append("Output must be 1920x1080.")
    if not 24 <= fps <= 60:
        issues.append("Frame rate must be between 24 and 60 fps.")
    if not video_path.lower().endswith(".mp4"):
        issues.append("Output must use MP4.")
    return {
        "requirements": YOUTUBE_REQUIREMENTS,
        "issues": issues,
        "compliant": not issues,
        "copyright_review_required": True,
        "monetization_note": "Monetization depends on YouTube's policies, channel review, and YPP eligibility.",
    }

