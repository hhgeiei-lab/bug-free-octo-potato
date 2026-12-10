from __future__ import annotations

import asyncio
import json
import math
import subprocess
from pathlib import Path

import cv2
import edge_tts
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output"
WIDTH = 720
HEIGHT = 1280
FPS = 30


DESIGN = {
    "title": "Gemini: من فكرة واحدة إلى صناعة محتوى متكامل",
    "description": "رحلة عملية توضح كيف يساعد Gemini في ربط الفكرة بالنص، وتخطيط المشاهد، وصناعة محتوى بصري متناسق بعقل إبداعي واضح.",
    "script": (
        "هل تساءلت يوما كيف تتحول فكرة عابرة في ذهنك إلى مشروع محتوى متكامل؟ "
        "Gemini يساعدك على فهم السياق وربط الفكرة بالنص والصور والأفكار بصورة مترابطة. "
        "تبدأ الرحلة بصياغة الفكرة وتقسيمها إلى خطوات منطقية وعناوين مناسبة للجمهور. "
        "ثم ينظم Gemini السرد والسيناريو ويحافظ على إيقاع مشوق من البداية إلى النهاية. "
        "وفي مرحلة التصور البصري، تساعد الأوصاف الدقيقة على إخراج مشاهد متناسقة بالإضاءة والألوان. "
        "وبالأخير، يتيح لك التعديل السريع تجربة زوايا ونسخ مختلفة؛ رؤيتك الإنسانية تبقى جوهر النجاح."
    ),
    "scenes": [
        {"seconds": 7, "title": "من فكرة عابرة", "line": "إلى مشروع محتوى متكامل", "accent": (82, 112, 255)},
        {"seconds": 7, "title": "Gemini يفهم السياق", "line": "ويربط الأفكار والنصوص", "accent": (73, 196, 183)},
        {"seconds": 7, "title": "صياغة ذكية", "line": "خطوات وعناوين تناسب جمهورك", "accent": (255, 166, 87)},
        {"seconds": 8, "title": "سرد متوازن", "line": "إيقاع مشوق وواضح", "accent": (190, 98, 255)},
        {"seconds": 8, "title": "تصور بصري متناسق", "line": "إضاءة وألوان ومشهد متكامل", "accent": (255, 104, 145)},
        {"seconds": 8, "title": "التجربة والتعديل", "line": "رؤيتك الإنسانية تصنع الفرق", "accent": (69, 180, 255)},
    ],
}


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\tahoma.ttf",
    ]
    if bold:
        candidates.insert(0, r"C:\Windows\Fonts\segoeuib.ttf")
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def draw_text(draw: ImageDraw.ImageDraw, text: str, center_y: int, size: int, fill, bold: bool = True):
    fnt = font(size, bold)
    box = draw.textbbox((0, 0), text, font=fnt, stroke_width=2 if bold else 0)
    width = box[2] - box[0]
    draw.text(((WIDTH - width) // 2, center_y), text, font=fnt, fill=fill, stroke_width=2 if bold else 0, stroke_fill=(12, 16, 38))


def render_frame(scene_index: int, frame_index: int, scene_frames: int) -> Image.Image:
    scene = DESIGN["scenes"][scene_index]
    accent = scene["accent"]
    progress = frame_index / max(scene_frames - 1, 1)
    base = Image.new("RGB", (WIDTH, HEIGHT), (12, 16, 38))
    draw = ImageDraw.Draw(base)

    for y in range(HEIGHT):
        ratio = y / HEIGHT
        r = int(12 + (accent[0] - 12) * 0.10 * ratio)
        g = int(16 + (accent[1] - 16) * 0.10 * ratio)
        b = int(38 + (accent[2] - 38) * 0.10 * ratio)
        draw.line((0, y, WIDTH, y), fill=(r, g, b))

    cx = int(WIDTH * (0.30 + 0.40 * math.sin(progress * math.pi)))
    cy = int(HEIGHT * 0.34)
    glow = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow)
    for radius in range(220, 35, -22):
        alpha = max(5, int(18 * (1 - radius / 220)))
        glow_draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=(accent[0], accent[1], accent[2], alpha))
    base = Image.alpha_composite(base.convert("RGBA"), glow).convert("RGB")

    draw = ImageDraw.Draw(base)
    for i in range(18):
        angle = i * 2 * math.pi / 18 + progress * 0.8
        radius = 210 + (i % 4) * 85
        x = cx + int(math.cos(angle) * radius)
        y = cy + int(math.sin(angle) * radius)
        draw.ellipse((x - 10, y - 10, x + 10, y + 10), fill=accent)
        draw.line((cx, cy, x, y), fill=(accent[0], accent[1], accent[2], 180), width=3)

    draw.rounded_rectangle((65, 820, 655, 1030), radius=32, fill=(8, 12, 28, 226), outline=accent, width=4)
    draw_text(draw, "Gemini", 852, 52, (255, 255, 255), True)
    draw_text(draw, scene["title"], 915, 38, accent, True)
    draw_text(draw, scene["line"], 970, 31, (235, 238, 255), False)

    draw_text(draw, "صناعة المحتوى بالذكاء الاصطناعي", 1125, 26, (190, 198, 225), False)
    return base


async def generate_audio(script_path: Path, audio_path: Path) -> None:
    text = script_path.read_text(encoding="utf-8").strip()
    communicator = edge_tts.Communicate(text, "ar-SA-HamedNeural")
    await communicator.save(str(audio_path))


def render_video(output_path: Path) -> dict:
    script_path = OUTPUT / "gemini-real-script-ar.txt"
    script_path.write_text(DESIGN["script"] + "\n", encoding="utf-8")
    audio_path = OUTPUT / "gemini-real-narration.mp3"
    asyncio.run(generate_audio(script_path, audio_path))

    silent_path = OUTPUT / "gemini-real-silent.mp4"
    writer = cv2.VideoWriter(
        str(silent_path),
        cv2.VideoWriter_fourcc(*"mp4v"),
        FPS,
        (WIDTH, HEIGHT),
    )
    if not writer.isOpened():
        raise RuntimeError("Could not open OpenCV MP4 writer.")

    for scene_index, scene in enumerate(DESIGN["scenes"]):
        scene_frames = scene["seconds"] * FPS
        for frame_index in range(scene_frames):
            frame = render_frame(scene_index, frame_index, scene_frames)
            writer.write(cv2.cvtColor(__import__("numpy").array(frame), cv2.COLOR_RGB2BGR))
    writer.release()

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    command = [
        ffmpeg, "-y",
        "-i", str(silent_path),
        "-i", str(audio_path),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-t", str(sum(scene["seconds"] for scene in DESIGN["scenes"])),
        "-movflags", "+faststart", str(output_path),
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr[-3000:])

    capture = cv2.VideoCapture(str(output_path))
    frames = capture.get(cv2.CAP_PROP_FRAME_COUNT)
    fps = capture.get(cv2.CAP_PROP_FPS)
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    capture.set(cv2.CAP_PROP_POS_MSEC, 2000)
    ok, frame = capture.read()
    capture.release()
    thumbnail = output_path.with_suffix(".jpg")
    if ok:
        cv2.imwrite(str(thumbnail), frame)

    silent_path.unlink(missing_ok=True)
    return {
        "path": str(output_path),
        "title": DESIGN["title"],
        "description": DESIGN["description"],
        "script_path": str(script_path),
        "duration_seconds": round(frames / fps, 2) if fps else 0,
        "width": width,
        "height": height,
        "fps": fps,
        "thumbnail": str(thumbnail),
        "source": "Rendered from a Gemini-authored Arabic concept and scene plan",
    }


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    stamp = __import__("datetime").datetime.now().strftime("%Y%m%d-%H%M%S")
    print(json.dumps(render_video(OUTPUT / f"gemini-real-video-{stamp}.mp4"), ensure_ascii=False, indent=2))
