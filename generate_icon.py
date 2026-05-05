"""
Claude Scheduler ikonunu üretir: assets/app.ico (multi-resolution).
Design: deep purple → blue gradient daire, ortada beyaz "C" + ince saat ibresi.
Çalıştır: python generate_icon.py
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import math

ASSETS = Path(__file__).parent / "assets"
ASSETS.mkdir(exist_ok=True)


def make_icon(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Radial-ish gradient via concentric rings (purple center → blue edge)
    cx, cy = size / 2, size / 2
    rmax = size / 2 - 1
    for i in range(int(rmax), 0, -1):
        ratio = i / rmax
        # Top: deep blue (#1E1B4B), bottom: purple (#7C3AED)
        # Mix colors from center to edge
        r = int(124 * (1 - ratio) + 30 * ratio)
        g = int(58 * (1 - ratio) + 27 * ratio)
        b = int(237 * (1 - ratio) + 75 * ratio)
        draw.ellipse(
            (cx - i, cy - i, cx + i, cy + i),
            fill=(r, g, b, 255),
        )

    # Subtle white "C" arc — orange accent at the open end
    pad = size * 0.28
    arc_box = (pad, pad, size - pad, size - pad)
    arc_w = max(2, int(size * 0.09))

    # Main "C" body in white
    draw.arc(arc_box, start=40, end=320, fill=(255, 255, 255, 240), width=arc_w)

    # Orange accent dot where the C opens (Claude vibe)
    dot_r = max(2, int(size * 0.08))
    angle_deg = 0  # right side of the circle
    ax = cx + (size / 2 - pad) * math.cos(math.radians(angle_deg))
    ay = cy + (size / 2 - pad) * math.sin(math.radians(angle_deg))
    draw.ellipse(
        (ax - dot_r, ay - dot_r, ax + dot_r, ay + dot_r),
        fill=(217, 119, 87, 255),
    )

    return img


def main():
    sizes = [16, 24, 32, 48, 64, 128, 256]
    # Önce her boyutta yüksek kaliteli ayrı icon üret, en büyüğünü base al,
    # PIL ICO save'in sizes parametresi ile downsample etmesin diye.
    big = make_icon(256)
    ico_path = ASSETS / "app.ico"
    big.save(
        ico_path,
        format="ICO",
        sizes=[(s, s) for s in sizes],
    )
    print(f"Icon written: {ico_path} ({ico_path.stat().st_size} bytes)")
    # GUI içinde de kullanabilelim diye PNG kopyaları:
    big.save(ASSETS / "app.png", format="PNG")
    make_icon(64).save(ASSETS / "app_64.png", format="PNG")
    make_icon(32).save(ASSETS / "app_32.png", format="PNG")


if __name__ == "__main__":
    main()
