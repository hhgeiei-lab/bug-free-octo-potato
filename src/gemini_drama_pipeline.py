from __future__ import annotations

import asyncio
import json
import subprocess
import random
from datetime import datetime
from pathlib import Path

import cv2
import edge_tts
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ai_router import generate_text


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output"
WIDTH = 720
HEIGHT = 1280
FPS = 30


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = (
        [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arial.ttf"]
        if bold
        else [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\tahoma.ttf"]
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def centered(draw: ImageDraw.ImageDraw, text: str, y: int, size: int, fill):
    fnt = font(size, True)
    box = draw.textbbox((0, 0), text, font=fnt)
    x = (WIDTH - (box[2] - box[0])) // 2
    draw.text((x, y), text, font=fnt, stroke_width=2, stroke_fill=(8, 9, 22), fill=fill)


def load_gemini_plan() -> dict:
    seed = random.choice([
        "قصة درامية في سوق قديم يكتشف فيه شابان بطاقة توصل إلى مكان مجهول",
        "لغز عائلي في محطة قطار مهجورة تظهر فيه حقيبة بلا اسم",
        "تحدي بطولي في مطعم ساحلي تحول فيه رسالة إلى اتفاق غير متوقع",
        "سر قديم داخل متجر ألعاب يختفي فيه صوت لطيف من الماضي",
        "أطفال عائدون إلى حارة قديمة ويجدون باباً لا يظهر إلا في المطر",
        "مراهقان يكتشفان جهاز راديو يرد على رسائل لم تُرسل بعد",
        "رجل شرطة متقاعد يطارد ظلاً على سطح مبنى مهجور",
        "فتاتان تغادران حفلة ويتبعان خريطة مرسومة بخط يد مفقود",
    ])
    ending = random.choice([
        "خاتمة مفتوحة تشجع مشاهدة الجزء الثاني",
        "قلبة تكشف أن الشخص المجهول كان قريباً طوال الوقت",
        "الرسالة الأخيرة تفتح لغزاً جديداً",
    ])
    prompt = """
أنت كاتب قصص قصيرة ومخرج سينمائي عربي. صغ قصة فيديو عمودي 9:16 ومدته 60 ثانية.
استند إلى فكرة البداية التالية واجعلها فريدة ولا تكرر قصة الظرف الأحمر:
""" + seed + """
قواعد الاختلاف الإلزامية:
- شخصيتان مختلفتان وملامح وأسماء جديدة.
- بيئة واحدة فقط لا تشبه بيئة القصة السابقة.
- ألوان وإضاءة وحوار ومطلوب بصري مختلف تماماً.
- النهاية: """ + ending + """
- اجعلها قابلة للمباشرة كحلقة قصيرة، لا شرحاً ولا رسائل تقنية.
- النبرة دارجة عربية وقصة مشوقة للعموم.

أجب JSON حصراً بالمفاتيح:
title, description, series_title, episode, part_label, hook, script_full,
scenes (كلها: seconds, visual_en, on_screen_ar, narration_ar).
لا شعرات ولا شعارات ولا أسماء أعمال محمية.
"""
    result = generate_text(prompt, max_tokens=1800)
    text = result["text"].strip()
    start = text.find("{")
    end = text.rfind("}") + 1
    if start < 0 or end <= start:
        raise RuntimeError("Gemini returned no JSON drama plan.")
    plan = json.loads(text[start:end])
    if not plan.get("title") or len(plan.get("scenes", [])) < 4:
        raise RuntimeError("Gemini drama plan is incomplete.")
    plan["_provider"] = result["provider"]
    plan["_model"] = result["model"]
    return plan


def frame_from_footage(frame: np.ndarray, progress: float, scene_index: int) -> np.ndarray:
    h, w = frame.shape[:2]
    zoom = 1.08 + progress * 0.16
    crop_w = int(w / zoom)
    crop_h = int(crop_w * HEIGHT / WIDTH)
    crop_h = min(crop_h, h)
    x = int((w - crop_w) * (0.15 + 0.70 * progress))
    y = int((h - crop_h) * (0.20 + 0.30 * progress))
    x = max(0, min(x, w - crop_w))
    y = max(0, min(y, h - crop_h))
    crop = frame[y:y + crop_h, x:x + crop_w]
    return cv2.resize(crop, (WIDTH, HEIGHT), interpolation=cv2.INTER_CUBIC)


def draw_scene(frame: np.ndarray, plan: dict, scene: dict, progress: float, scene_index: int) -> np.ndarray:
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    image = Image.fromarray(rgb).convert("RGBA")
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (4, 7, 24, 74))
    draw_overlay = ImageDraw.Draw(overlay)
    draw_overlay.rectangle((0, 860, WIDTH, HEIGHT), fill=(4, 6, 18, 185))
    image = Image.alpha_composite(image, overlay)
    draw = ImageDraw.Draw(image, "RGBA")

    accent = (220, 55, 82) if scene_index % 2 == 0 else (245, 177, 91)
    draw.rounded_rectangle((45, 70, 675, 170), radius=28, fill=(8, 10, 30, 220), outline=accent, width=4)
    centered(draw, f"{plan.get('series_title', 'ليالي الأسرار')} • الجزء {plan.get('episode', 1)}", 85, 34, (255, 255, 255))
    centered(draw, scene.get("on_screen_ar", ""), 125, 34, accent)

    narration = scene.get("narration_ar", "")
    words = narration.split()
    lines = []
    line = ""
    for word in words:
        candidate = (line + " " + word).strip()
        if len(candidate) > 42:
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    y = 940
    for text in lines[:4]:
        centered(draw, text, y, 29, (255, 255, 255))
        y += 58

    centered(draw, f"المشهد {scene_index + 1} من {len(plan['scenes'])}", 1190, 24, (207, 213, 230))
    return cv2.cvtColor(np.array(image.convert("RGB")), cv2.COLOR_RGB2BGR)


async def synthesize_narration(script_path: Path, audio_path: Path) -> None:
    text = script_path.read_text(encoding="utf-8").strip()
    await edge_tts.Communicate(text, "ar-SA-HamedNeural").save(str(audio_path))


def render(plan: dict) -> dict:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    script_path = OUTPUT / f"gemini-drama-script-{stamp}.txt"
    script_path.write_text(plan["script_full"].strip() + "\n", encoding="utf-8")
    audio_path = OUTPUT / f"gemini-drama-narration-{stamp}.mp3"
    asyncio.run(synthesize_narration(script_path, audio_path))

    captures = [
        cv2.VideoCapture(str(ROOT / "footage" / "clips" / "young-couple-walking-in-rain-city-street-lights-nasa-GSFC_20120305_Landsat_m10715_Vegas_Wide.mp4")),
        cv2.VideoCapture(str(ROOT / "footage" / "clips" / "urban-public-space-architecture-nasa-GSFC_20120305_Landsat_m10715_Vegas_Wide.mp4")),
    ]

    output_path = OUTPUT / f"gemini-drama-part1-{stamp}.mp4"
    silent_path = OUTPUT / f"gemini-drama-silent-{stamp}.mp4"
    writer = cv2.VideoWriter(str(silent_path), cv2.VideoWriter_fourcc(*"mp4v"), FPS, (WIDTH, HEIGHT))
    scenes = plan["scenes"]
    for scene_index, scene in enumerate(scenes):
        seconds_raw = scene.get("seconds", 15)
        if isinstance(seconds_raw, str) and "-" in seconds_raw:
            try:
                start, end = (int(value.strip()) for value in seconds_raw.split("-", 1))
                seconds = max(1, end - start)
            except ValueError:
                seconds = 15
        else:
            try:
                seconds = int(seconds_raw)
            except (TypeError, ValueError):
                seconds = 15
        capture = captures[scene_index % len(captures)]
        total = capture.get(cv2.CAP_PROP_FRAME_COUNT)
        capture.set(cv2.CAP_PROP_POS_FRAMES, int(total * (0.08 + scene_index * 0.05)))
        for frame_index in range(seconds * FPS):
            ok, frame = capture.read()
            if not ok:
                capture.set(cv2.CAP_PROP_POS_FRAMES, int(total * 0.1))
                ok, frame = capture.read()
            if not ok:
                progress = frame_index / max(seconds * FPS - 1, 1)
                y = np.linspace(0, 255, HEIGHT, dtype=np.uint16)
                frame = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
                accent = ((90, 35, 50), (35, 55, 90), (55, 65, 75))[scene_index % 3]
                frame[:, :, 0] = np.repeat(((accent[0] + y // 8)[:, None]), WIDTH, axis=1)
                frame[:, :, 1] = np.repeat(((accent[1] + y // 12)[:, None]), WIDTH, axis=1)
                frame[:, :, 2] = np.repeat(((accent[2] + y // 10)[:, None]), WIDTH, axis=1)
                cx = int(WIDTH * (0.25 + 0.50 * progress))
                cy = int(HEIGHT * 0.46)
                cv2.circle(frame, (cx, cy), 150 + scene_index * 18, (10, 12, 25), -1)
                cv2.circle(frame, (cx - 30, cy - 190), 54, (28, 25, 38), -1)
                cv2.ellipse(frame, (cx + 190, cy + 10), (110, 210), 10, 0, 360, (18, 20, 32), -1)
            else:
                frame = frame_from_footage(frame, frame_index / max(seconds * FPS - 1, 1), scene_index)
            frame = draw_scene(frame, plan, scene, frame_index / max(seconds * FPS - 1, 1), scene_index)
            writer.write(frame)
    writer.release()
    for capture in captures:
        capture.release()

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    command = [
        ffmpeg, "-y", "-i", str(silent_path), "-i", str(audio_path),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-t", "60", "-movflags", "+faststart", str(output_path),
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr[-3000:])
    silent_path.unlink(missing_ok=True)

    capture = cv2.VideoCapture(str(output_path))
    frames = capture.get(cv2.CAP_PROP_FRAME_COUNT)
    fps = capture.get(cv2.CAP_PROP_FPS)
    capture.set(cv2.CAP_PROP_POS_MSEC, 4000)
    ok, frame = capture.read()
    capture.release()
    thumb = output_path.with_suffix(".jpg")
    if ok:
        cv2.imwrite(str(thumb), frame)

    return {
        "path": str(output_path),
        "title": plan["title"],
        "description": plan["description"],
        "duration_seconds": round(frames / fps, 2) if fps else 0,
        "width": WIDTH,
        "height": HEIGHT,
        "thumbnail": str(thumb),
        "script_path": str(script_path),
        "gemini_provider": plan["_provider"],
        "gemini_model": plan["_model"],
    }


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    plan = load_gemini_plan()
    plan_path = OUTPUT / f"gemini-drama-plan-{datetime.now().strftime('%Y%m%d-%H%M%S')}.json"
    plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(render(plan), ensure_ascii=False, indent=2))
