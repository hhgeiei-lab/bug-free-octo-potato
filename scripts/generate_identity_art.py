from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)

# Cinematic color palette
MATTE_BLACK = (18, 18, 24)
GOLD = (212, 175, 55)
GOLD_BRIGHT = (255, 215, 0)
ROYAL_PURPLE = (78, 38, 150)
ROYAL_PURPLE_LIGHT = (120, 70, 200)
CREAM = (245, 240, 230)


def _font(size: int) -> ImageFont.FreeTypeFont:
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def draw_film_aperture(draw: ImageDraw.ImageDraw, center_x: int, center_y: int, radius: int) -> None:
    """Draw an original cinema aperture emblem using triangle blades."""
    steps = 8
    angle_step = 360 / steps
    outer = radius
    inner = radius * 0.38
    blade_color = GOLD
    import math

    for i in range(steps):
        start_angle = math.radians(i * angle_step)
        end_angle = math.radians((i + 1) * angle_step)
        mid_angle = (start_angle + end_angle) / 2

        points = [
            (
                center_x + outer * math.cos(start_angle),
                center_y + outer * math.sin(start_angle),
            ),
            (
                center_x + inner * math.cos(mid_angle),
                center_y + inner * math.sin(mid_angle),
            ),
            (
                center_x + outer * math.cos(end_angle),
                center_y + outer * math.sin(end_angle),
            ),
        ]
        draw.polygon(points, fill=blade_color)

    # Center ring
    draw.ellipse(
        [center_x - inner * 0.35, center_y - inner * 0.35,
         center_x + inner * 0.35, center_y + inner * 0.35],
        fill=MATTE_BLACK,
    )
    draw.ellipse(
        [center_x - inner * 0.35, center_y - inner * 0.35,
         center_x + inner * 0.35, center_y + inner * 0.35],
        outline=ROYAL_PURPLE,
        width=3,
    )


def generate_avatar() -> Path:
    size = 1024
    img = Image.new("RGB", (size, size), MATTE_BLACK)
    draw = ImageDraw.Draw(img)

    # Outer gold ring
    draw.ellipse([0, 0, size - 1, size - 1], outline=GOLD, width=14)
    draw.ellipse([14, 14, size - 15, size - 15], outline=ROYAL_PURPLE, width=8)

    # Inner cream frame
    frame = int(size * 0.18)
    draw.rounded_rectangle(
        [frame, frame, size - frame, size - frame],
        radius=40,
        outline=CREAM,
        width=6,
    )

    # Aperture emblem at center
    cx = cy = size // 2
    draw_film_aperture(draw, cx, cy, int(size * 0.30))

    # Channel name text below emblem
    title_font = _font(64)
    text = "AI Cinema"
    bbox = draw.textbbox((0, 0), text, font=title_font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text(((size - tw) // 2, int(size * 0.72)), text, font=title_font, fill=GOLD_BRIGHT)

    subtitle_font = _font(40)
    text2 = "سينما الذكاء"
    bbox2 = draw.textbbox((0, 0), text2, font=subtitle_font)
    tw2 = bbox2[2] - bbox2[0]
    draw.text(((size - tw2) // 2, int(size * 0.82)), text2, font=subtitle_font, fill=ROYAL_PURPLE_LIGHT)

    # Subtle film grain
    noise = Image.effect_noise(img.size, 20).convert("L")
    noise = Image.blend(noise, Image.new("L", img.size, 128), 0.7)
    img = Image.composite(img, img, noise.point(lambda p: p if p > 200 else 0))

    path = ASSETS / "channel-avatar-ai-cinema.png"
    img.save(path, "PNG")
    print(f"Saved avatar: {path}")
    return path


def generate_banner() -> Path:
    width = 2560
    height = 1440
    img = Image.new("RGB", (width, height), MATTE_BLACK)
    draw = ImageDraw.Draw(img)

    # Gradient background from black to deep purple
    for y in range(height):
        t = y / height
        r = int(18 * (1 - t) + 40 * t)
        g = int(18 * (1 - t) + 30 * t)
        b = int(24 * (1 - t) + 60 * t)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # Decorative gold arc lines (cinematic film strip look)
    arc_y = int(height * 0.28)
    draw.arc([0, arc_y - 400, width, arc_y + 400], start=200, end=340, fill=GOLD, width=10)
    draw.arc([0, arc_y - 320, width, arc_y + 320], start=200, end=340, fill=ROYAL_PURPLE, width=6)

    # Central aperture emblem
    cx = width // 2
    cy = int(height * 0.42)
    draw_film_aperture(draw, cx, cy, int(height * 0.14))

    # Title text
    title_font = _font(120)
    title = "سينما الذكاء | AI Cinema Studio"
    bbox = draw.textbbox((0, 0), title, font=title_font)
    tw = bbox[2] - bbox[0]
    draw.text(((width - tw) // 2, int(height * 0.62)), title, font=title_font, fill=CREAM)

    # Subtitle
    sub_font = _font(60)
    subtitle = "أفلام قصيرة وقصص سينمائية واقعية بالذكاء الاصطناعي"
    bbox2 = draw.textbbox((0, 0), subtitle, font=sub_font)
    tw2 = bbox2[2] - bbox2[0]
    draw.text(((width - tw2) // 2, int(height * 0.74)), subtitle, font=sub_font, fill=GOLD)

    # Tagline
    tag_font = _font(44)
    tagline = "100% أصلية • خالية من حقوق الطبع والنشر • للجمهور العام"
    bbox3 = draw.textbbox((0, 0), tagline, font=tag_font)
    tw3 = bbox3[2] - bbox3[0]
    draw.text(((width - tw3) // 2, int(height * 0.82)), tagline, font=tag_font, fill=ROYAL_PURPLE_LIGHT)

    # Safe area indicator (TV safe zone rectangle)
    safe_w = int(width * 0.42)  # YouTube safe area width approx
    safe_h = int(height * 0.42)
    draw.rectangle(
        [(width - safe_w) // 2, (height - safe_h) // 2,
         (width + safe_w) // 2, (height + safe_h) // 2],
        outline=None,
    )

    path = ASSETS / "channel-banner-ai-cinema.png"
    img.save(path, "PNG")
    print(f"Saved banner: {path}")
    return path


if __name__ == "__main__":
    generate_avatar()
    generate_banner()
    print("Identity art generation complete.")
