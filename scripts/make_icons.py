from pathlib import Path
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parents[1] / "dist" / "assets"
root.mkdir(parents=True, exist_ok=True)

for size in (192, 512):
    image = Image.new("RGB", (size, size), "#20283A")
    draw = ImageDraw.Draw(image)
    margin = int(size * 0.18)
    draw.rectangle((margin, margin, size - margin, size - margin), fill="#36A3A6")
    inner = int(size * 0.35)
    width = max(5, int(size * 0.035))
    draw.rectangle((inner, inner, size - inner, size - inner), outline="#20283A", width=width)
    image.save(root / f"icon-{size}.png", "PNG")
