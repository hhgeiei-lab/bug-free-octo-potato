from __future__ import annotations

import asyncio
import json
import math
import subprocess
from datetime import datetime
from pathlib import Path

import cv2
import edge_tts
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output"
WIDTH = 720
HEIGHT = 1280
FPS = 30

STORY = {
    "title": "المظلة الحمراء: لغز أول مطر",
    "description": "في ليلة ممطرة، يجد يزن مظلة حمراء تحمل خاتماً قديماً، فتبدأ مطاردة غامضة تقوده إلى مريم وحقيقة اختفت منذ سنوات.",
    "script": (
        "كانت الليلة الأولى للمطر، والمقاهي تغلق أبوابها قبل الموعد المعتاد. "
        "وجد يزن مظلة حمراء عند ركن الطريق، وعلى مقبضها ورقة كتبت بخط امرأة: لا تكسر العهد. "
        "تتبعه مريم عبر الشارع، وتقول إنها كانت تنتظر تلك المظلة منذ عشر سنين. "
        "اللغز كان بسيطا في ظاهره: خاتم مخبأ داخل المظلة. "
        "لكنه حمل وعدا لم يعرف يزن أنه كان آخر وصية لأمه. "
        "عند ضوء محطة القطار، سلم يزن الخاتم لمريم، وظهرت على خلفية النور صورتان قديمتان أخريان."
        "قالت مريم: اسمح لي أن أريك البيت الذي أنقذنا معا من النسيان."
        "ومع صافرة القطار، اكتشف يزن أن اللغز لم ينته، بل بدأ."
    ),
    "scenes": [
        {"seconds": 6, "title": "المظلة الحمراء", "line": "ليلة مطر بلا موعد", "dialogue": "يزن: هل هذه المظلة تنتظرني؟", "clip": "couple"},
        {"seconds": 6, "title": "الورقة المخبأة", "line": "لا تكسر العهد", "dialogue": "مريم: أعطني المظلة... الآن.", "clip": "couple"},
        {"seconds": 7, "title": "خاتم قديم", "line": "وخلفه وعد محفوظ", "dialogue": "يزن: هذه ساعة عابرة، لا حقيبة.", "clip": "urban"},
        {"seconds": 7, "title": "محطة القطار", "line": "السر يظهر عند الضوء", "dialogue": "مريم: إنها ليست قصة ماضٍ فقط.", "clip": "urban"},
        {"seconds": 7, "title": "الاعتراف", "line": "تعرف مريم عن الاسم القديم", "dialogue": "يزن: كيف تعرفين أمي؟", "clip": "couple"},
        {"seconds": 7, "title": "البداية الحقيقية", "line": "مع صافرة القطار لم ينته اللغز", "dialogue": "مريم: اغلق باب الماضي... واركب معي.", "clip": "urban"},
    ],
}


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    names = [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\tahoma.ttf"]
    if not bold:
        names = [r"C:\Windows\Fonts\segoeui.ttf"] + names
    for name in names:
        if Path(name).exists():
            return ImageFont.truetype(name, size)
    return ImageFont.load_default()


def center_text(draw: ImageDraw.ImageDraw, text: str, y: int, size: int, fill, outline=(5, 8, 24)):
    fnt = font(size, True)
    box = draw.textbbox((0, 0), text, font=fnt)
    x = (WIDTH - (box[2] - box[0])) // 2
    draw.text((x, y), text, font=fnt, fill=fill, stroke_width=3, stroke_fill=outline)


def zoom_crop(frame: np.ndarray, progress: float, direction: int) -> np.ndarray:
    h, w = frame.shape[:2]
    scale = 1.08 + progress * 0.12
    side = int(w * scale)
    if side >= w:
        side = w
    top = int((h - side * HEIGHT / WIDTH) * 0.45)
    top = max(0, min(top, h - int(side * HEIGHT / WIDTH)))
    crop_h = int(side * HEIGHT / WIDTH)
    crop_w = min(w, side)
    left = int((w - crop_w) * (0.25 + 0.50 * progress)) if direction > 0 else int((w - crop_w) * (0.75 - 0.50 * progress))
    left = max(0, min(left, w - crop_w))
    crop = frame[top:top + crop_h, left:left + crop_w]
    if crop.size == 0:
        return cv2.resize(frame, (WIDTH, HEIGHT))
    return cv2.resize(crop, (WIDTH, HEIGHT), interpolation=cv2.INTER_CUBIC)


def draw_scene(frame: np.ndarray, scene: dict, progress: float, scene_index: int) -> np.ndarray:
    rgb = cv2.cvtify(frame) if False else cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    image = Image.fromarray(rgb)
    draw = ImageDraw.Draw(image, "RGBA")

    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (8, 9, 28, 82))
    od = ImageDraw.Draw(overlay)
    od.rectangle((0, 0, WIDTH, 760), fill=(7, 10, 30, 56))
    od.rectangle((0, 760, WIDTH, HEIGHT), fill=(5, 8, 22, 145))
    image = Image.alpha_composite(image.convert("RGBA"), overlay)
    draw = ImageDraw.Draw(image, "RGBA")

    accent = [(241, 70, 88), (255, 177, 76), (80, 190, 180), (139, 117, 255)][scene_index % 4]
    draw.rounded_rectangle((50, 70, 670, 170), radius=28, fill=(10, 13, 34, 200), outline=accent, width=4)
    center_text(draw, scene["title"], 93, 48, (255, 255, 255))
    center_text(draw, scene["line"], 140, 30, accent)

    draw.rounded_rectangle((60, 1040, 660, 1160), radius=24, fill=(7, 9, 24, 215), outline=(235, 238, 255, 170), width=2)
    center_text(draw, scene["dialogue"], 1082, 32, (255, 255, 255))
    center_text(draw, f"فصل {scene_index + 1} من 6", 1195, 26, (210, 216, 235))

    bgr = cv2.cvtColor(np.array(image.convert("RGB")), cv2.COLOR_RGB2BGR)
    fade = min(1.0, progress * 5)
    fade_out = min(1.0, (1 - progress) * 5)
    return cv2.convertScaleAbs(bgr, alpha=min(fade, fade_out), beta=0)


async def make_narration(script_path: Path, audio_path: Path) -> None:
    communicator = edge_tts.Communicate(STORY["script"], "ar-SA-HamedNeural")
    await communicator.save(str(audio_path))


def render_video(output_path: Path) -> dict:
    script_path = OUTPUT / "story-rain-envelope-script-ar.txt"
    script_path.write_text(STORY["script"] + "\n", encoding="utf-8")
    audio_path = OUTPUT / "story-rain-envelope-narration.mp3"
    asyncio.run(make_narration(script_path, audio_path))

    clips = {
        "couple": cv2.VideoCapture(str(ROOT / "footage" / "clips" / "young-couple-walking-in-rain-city-street-lights-nasa-GSFC_20120305_Landsat_m10715_Vegas_Wide.mp4")),
        "urban": cv2.VideoCapture(str(ROOT / "footage" / "clips" / "urban-public-space-architecture-nasa-GSFC_20120305_Landsat_m10715_Vegas_Wide.mp4")),
    }
    # Correct the actual couple clip filename if present.
    if not clips["couple"].isOpened():
        clips["couple"] = cv2.VideoCapture(str(ROOT / "footage" / "clips" / "young-couple-walking-in-rain-city-street-lights-nasa-GSFC_20120305_Landsat_m10715_Vegas_Wide.mp4"))
    if not clips["urban"].isOpened():
        clips["urban"] = cv2.VideoCapture(str(ROOT / "footage" / "clips" / "urban-public-space-architecture-nasa-GSFC_20120305_Landsat_m10715_Vegas_Wide.mp4"))

    silent_path = OUTPUT / "story-rain-envelope-silent.mp4"
    writer = cv2.VideoWriter(str(silent_path), cv2.VideoWriter_fourcc(*"mp4v"), FPS, (WIDTH, HEIGHT))
    if not writer.isOpened():
        raise RuntimeError("Could not open OpenCV video writer.")

    for scene_index, scene in enumerate(STORY["scenes"]):
        capture = clips[scene["clip"]]
        total_frames = capture.get(cv2.CAP_PROP_FRAME_COUNT)
        start_frame = int(total_frames * (0.08 + 0.06 * (scene_index % 3)))
        capture.set(cv2.CAP_PROP_POS_FRAMES, start_frame)
        frames = scene["seconds"] * FPS
        for frame_index in range(frames):
            ok, frame = capture.read()
            if not ok:
                capture.set(cv2.CAP_PROP_POS_FRAMES, start_frame)
                ok, frame = capture.read()
            if not ok:
                frame = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
            else:
                frame = zoom_crop(frame, frame_index / max(frames - 1, 1), 1 if scene_index % 2 == 0 else -1)
            frame = draw_scene(frame, scene, frame_index / max(frames - 1, 1), scene_index)
            writer.write(frame)
    writer.release()
    for capture in clips.values():
        capture.release()

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    command = [
        ffmpeg, "-y", "-i", str(silent_path), "-i", str(audio_path),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-t", "40", "-movflags", "+faststart", str(output_path),
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr[-3000:])

    silent_path.unlink(missing_ok=True)
    capture = cv2.VideoCapture(str(output_path))
    frames = capture.get(cv2.CAP_PROP_FRAME_COUNT)
    fps = capture.get(cv2.CAP_PROP_FPS)
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    capture.set(cv2.CAP_PROP_POS_MSEC, 3000)
    ok, frame = capture.read()
    capture.release()
    thumbnail = output_path.with_suffix(".jpg")
    if ok:
        cv2.imwrite(str(thumbnail), frame)
    return {
        "path": str(output_path),
        "title": STORY["title"],
        "description": STORY["description"],
        "duration_seconds": round(frames / fps, 2) if fps else 0,
        "width": width,
        "height": height,
        "fps": fps,
        "thumbnail": str(thumbnail),
        "script_path": str(script_path),
    }


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    print(json.dumps(render_video(OUTPUT / f"story-rain-envelope-{stamp}.mp4"), ensure_ascii=False, indent=2))
