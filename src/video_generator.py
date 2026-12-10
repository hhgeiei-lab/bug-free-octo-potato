from __future__ import annotations

import json
import subprocess
from pathlib import Path

import cv2
import imageio_ffmpeg


WIDTH = 1080
HEIGHT = 1920
FPS = 30
MAX_SECONDS = 59
SUPPORTED_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm", ".ogv", ".avi"}


def load_cleared_footage(
    project_root: Path,
    content_mode: str | None = None,
    content_id: str | None = None,
) -> list[Path]:
    manifest_path = project_root / "footage" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    clips = manifest.get("clips", [])
    if content_mode is not None:
        clips = [clip for clip in clips if clip.get("content_mode") == content_mode]
    if content_id is not None:
        clips = [clip for clip in clips if clip.get("content_id") == content_id]
    if not clips:
        return []

    approved_paths = []
    unconfirmed_paths = []
    for clip in clips:
        if clip.get("rights_confirmed") is not True:
            unconfirmed_paths.append(clip.get("path", "<unknown>"))
            continue
        if clip.get("rights_basis") not in {"original", "licensed", "public-domain"}:
            raise ValueError(f"Footage must be original or licensed: {clip.get('path', '<unknown>')}")
        if not clip.get("attribution", "").strip():
            raise ValueError(f"Document attribution/ownership for footage: {clip.get('path', '<unknown>')}")

        path = (project_root / clip["path"]).resolve()
        footage_root = (project_root / "footage").resolve()
        if footage_root not in path.parents:
            raise ValueError("Footage paths must stay inside the project footage directory.")
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS or not path.is_file():
            raise ValueError(f"Unsupported or missing video footage: {path}")
        approved_paths.append(path)
    if not approved_paths and unconfirmed_paths:
        raise ValueError(f"Rights confirmation missing for footage: {unconfirmed_paths[0]}")
    return approved_paths


def _clip_duration(path: Path) -> float:
    capture = cv2.VideoCapture(str(path))
    try:
        if not capture.isOpened():
            raise ValueError(f"Could not read footage: {path}")
        frames = capture.get(cv2.CAP_PROP_FRAME_COUNT)
        fps = capture.get(cv2.CAP_PROP_FPS)
        if fps <= 0 or frames <= 0:
            raise ValueError(f"Footage has invalid duration metadata: {path}")
        return frames / fps
    finally:
        capture.release()


def make_video(output_path: Path, footage_paths: list[Path], audio_path: Path | None = None) -> dict:
    if not footage_paths:
        raise ValueError("No rights-cleared real-world video clips are available.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    inputs = []
    filters = []
    output_segments = []
    remaining = float(MAX_SECONDS)
    for index, path in enumerate(footage_paths):
        duration = min(_clip_duration(path), remaining)
        if duration < 1:
            continue
        inputs.extend(["-i", str(path)])
        filters.append(
            f"[{len(output_segments)}:v]"
            f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,"
            f"crop={WIDTH}:{HEIGHT},fps={FPS},setsar=1,"
            f"trim=duration={duration:.3f},setpts=PTS-STARTPTS[v{index}]"
        )
        output_segments.append(f"[v{index}]")
        remaining -= duration
        if remaining <= 0:
            break
    if not output_segments:
        raise ValueError("No footage clips contain at least one second of valid video.")

    filters.append(
        "".join(output_segments) + f"concat=n={len(output_segments)}:v=1:a=0[outv]"
    )
    command = [
        imageio_ffmpeg.get_ffmpeg_exe(), "-y", *inputs,
    ]
    if audio_path is not None:
        command.extend(["-i", str(audio_path)])
    command.extend([
        "-filter_complex", ";".join(filters),
        "-map", "[outv]", "-c:v", "libx264", "-preset", "medium",
        "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
    ])
    if audio_path is not None:
        command.extend(["-map", f"{len(output_segments)}:a:0", "-c:a", "aac", "-b:a", "192k", "-shortest"])
    else:
        command.append("-an")
    command.append(str(output_path))
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(f"FFmpeg failed to render real footage: {result.stderr[-3000:]}")

    duration_seconds = _clip_duration(output_path)
    thumbnail_path = output_path.with_suffix(".jpg")
    capture = cv2.VideoCapture(str(output_path))
    try:
        capture.set(cv2.CAP_PROP_POS_MSEC, 1000)
        success, frame = capture.read()
        if success:
            frame = cv2.resize(frame, (1080, 1920), interpolation=cv2.INTER_AREA)
            if not cv2.imwrite(str(thumbnail_path), frame, [cv2.IMWRITE_JPEG_QUALITY, 92]):
                raise RuntimeError(f"Failed to write thumbnail: {thumbnail_path}")
    finally:
        capture.release()

    return {
        "path": str(output_path),
        "thumbnail_path": str(thumbnail_path) if thumbnail_path.exists() else None,
        "width": WIDTH,
        "height": HEIGHT,
        "fps": FPS,
        "duration_seconds": round(duration_seconds, 2),
        "codec": "H.264",
        "container": "MP4",
        "audio": "Reviewed narration only" if audio_path is not None else "None (silent by design)",
        "source": "rights-cleared real-world footage",
        "source_clip_count": len(output_segments),
    }
