"""
assets/app_source.png'i (yüksek çözünürlüklü kaynak) okuyup app.ico (multi-res)
ve PNG variants (256/64/32) üretir. Build pipeline'ı (build.bat) bunu PyInstaller
çağrısından önce çalıştırır.

Yeni bir ikona geçmek istersen: yeni 256×256+ RGBA PNG'yi assets/app_source.png
olarak yaz, sonra `python generate_icon.py` veya `build.bat`.
"""
from pathlib import Path
from PIL import Image

ASSETS = Path(__file__).parent / "assets"
SOURCE = ASSETS / "app_source.png"

# Windows app icon için tipik size'lar — Explorer/taskbar/Alt-Tab/Start farklı
# çözünürlükler talep eder; multi-resolution ICO hepsini içerir.
ICO_SIZES = [16, 24, 32, 48, 64, 128, 256]

# Tray ve GUI içi referanslar için ekstra PNG variants
PNG_SIZES = {
    "app.png": 256,
    "app_64.png": 64,
    "app_32.png": 32,
}


def main():
    if not SOURCE.exists():
        raise SystemExit(
            f"Source image not found: {SOURCE}\n"
            "Place a 256x256+ RGBA PNG there and re-run."
        )

    src = Image.open(SOURCE).convert("RGBA")
    if src.size[0] < 256 or src.size[1] < 256:
        print(f"WARN: source is {src.size}, recommended >= 256x256 for crisp scaling.")

    ASSETS.mkdir(exist_ok=True)

    # Multi-resolution ICO — PIL Lanczos ile her boyut tek tek resample edilir,
    # downsample olduğu için kalite çok iyi.
    ico_path = ASSETS / "app.ico"
    src.save(
        ico_path,
        format="ICO",
        sizes=[(s, s) for s in ICO_SIZES],
    )
    print(f"Wrote {ico_path} ({ico_path.stat().st_size:,} bytes, sizes: {ICO_SIZES})")

    # PNG variants
    for filename, size in PNG_SIZES.items():
        out = ASSETS / filename
        if size == src.size[0] == src.size[1]:
            # Tam aynı boyut → kopya yeter
            src.save(out, format="PNG")
        else:
            scaled = src.resize((size, size), Image.Resampling.LANCZOS)
            scaled.save(out, format="PNG")
        print(f"Wrote {out} ({size}x{size})")


if __name__ == "__main__":
    main()
