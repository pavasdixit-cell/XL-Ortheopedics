from __future__ import annotations

import io
import json
import re
import subprocess
from pathlib import Path

import fitz
from PIL import Image, ImageOps, ImageDraw


ROOT = Path("/workspace/sites/xl-orthopaedics-store")
DIST = ROOT / "dist"
ASSETS = DIST / "assets" / "products"
IMPLANTS_PDF = Path("/workspace/scratch/de69c4abf538/upload/Product Catalogue Pt (1).pdf")
INSTRUMENTS_PDF = Path("/workspace/scratch/de69c4abf538/upload/Saket VARANASI.pdf")


def clean(value) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip().replace("–", "-").replace("—", "-")


def slug(value: str) -> str:
    value = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return value[:72]


def implant_category(page_no: int) -> str:
    if 2 <= page_no <= 18:
        return "Screws & Fasteners"
    if 19 <= page_no <= 21:
        return "Prosthesis"
    if 22 <= page_no <= 61:
        return "Plates & Fixation"
    if 62 <= page_no <= 76:
        return "Nails, Pins & Wires"
    return "Fixators & Accessories"


def page_title(page: fitz.Page) -> str:
    lines = [clean(x) for x in page.get_text("text", sort=True).splitlines() if clean(x)]
    for line in lines[:18]:
        folded = re.sub(r"\s+", "", line).upper()
        if folded in {"XLORTHOPAEDICS", "XLORTXLORTHOPAEDICS"}:
            continue
        if line.lower().startswith(("item code", "itemcode")):
            continue
        return line
    return "Product"


def table_rows(page: fitz.Page):
    rows = []
    tables = page.find_tables().tables
    for table in tables:
        data = table.extract()
        for row in data[1:]:
            values = [clean(x) for x in (row or [])[:3]]
            while len(values) < 3:
                values.append("")
            if any(values):
                rows.append({"code": values[0], "particular": values[1], "size": values[2]})
    return rows, tables


def spec_lines(page: fitz.Page, tables) -> list[str]:
    boxes = [fitz.Rect(t.bbox) for t in tables]
    words = page.get_text("words", sort=True)
    kept = []
    for word in words:
        x0, y0, x1, y1, text, *_ = word
        if y0 < 125:
            continue
        center = fitz.Point((x0 + x1) / 2, (y0 + y1) / 2)
        if any(rect.contains(center) for rect in boxes):
            continue
        if clean(text).upper() in {"XL", "ORTHOPAEDICS"}:
            continue
        kept.append(word)
    groups = []
    for word in kept:
        if not groups or abs(groups[-1][0] - word[1]) > 3:
            groups.append([word[1], [word]])
        else:
            groups[-1][1].append(word)
    return [clean(" ".join(w[4] for w in sorted(group, key=lambda x: x[0]))) for _, group in groups]


def save_implant_image(doc: fitz.Document, page: fitz.Page, output: Path):
    images = []
    seen = set()
    for item in page.get_images(full=True):
        xref = item[0]
        if xref in seen or xref in {9, 28}:
            continue
        seen.add(xref)
        info = doc.extract_image(xref)
        if info.get("width", 0) < 80 or info.get("height", 0) < 80:
            continue
        try:
            im = Image.open(io.BytesIO(info["image"])).convert("RGB")
            images.append(im)
        except Exception:
            pass
    canvas = Image.new("RGB", (920, 620), "white")
    if not images:
        draw = ImageDraw.Draw(canvas)
        draw.rectangle((330, 180, 590, 440), outline="#36A3A6", width=8)
        draw.text((428, 278), "XL", fill="#20283A")
    else:
        count = min(2, len(images))
        cell_w = 430 if count == 2 else 760
        for idx, image in enumerate(images[:2]):
            thumb = ImageOps.contain(image, (cell_w, 500), Image.Resampling.LANCZOS)
            x = (920 - cell_w * count) // 2 + idx * cell_w + (cell_w - thumb.width) // 2
            y = (620 - thumb.height) // 2
            canvas.paste(thumb, (x, y))
    canvas.save(output, "WEBP", quality=84, method=6)


def instrument_title(page: fitz.Page) -> str:
    lines = [clean(x) for x in page.get_text("text", sort=True).splitlines() if clean(x)]
    for line in lines[:8]:
        folded = re.sub(r"\s+", "", line).upper()
        if folded in {"XLORTHOPAEDICS", "XLORTHOPAEDICS"}:
            continue
        if re.fullmatch(r"\(\d+\)", line):
            continue
        return line.title()
    return "Orthopaedic Instruments Set"


def instrument_sheet_number(page: fitz.Page, fallback: int) -> str:
    matches = re.findall(r"\((\d+)\)", page.get_text("text", sort=True))
    return matches[-1] if matches else str(fallback)


def save_instrument_sheet(page: fitz.Page, output: Path) -> str:
    clip = fitz.Rect(28, 112, 567, 792)
    pix = page.get_pixmap(matrix=fitz.Matrix(1.65, 1.65), clip=clip, alpha=False)
    image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    image.save(output, "WEBP", quality=82, method=6)
    temp = output.with_suffix(".png")
    image.save(temp, "PNG")
    try:
        proc = subprocess.run(
            ["tesseract", str(temp), "stdout", "--psm", "11"],
            capture_output=True,
            text=True,
            check=False,
        )
        text = clean(proc.stdout)
    finally:
        temp.unlink(missing_ok=True)
    return text


def main():
    ASSETS.mkdir(parents=True, exist_ok=True)
    products = []

    implants = fitz.open(IMPLANTS_PDF)
    for index in range(1, 84):
        page = implants[index]
        title = page_title(page)
        rows, tables = table_rows(page)
        specs = [x for x in spec_lines(page, tables) if x]
        product_id = f"implant-{index + 1:03d}-{slug(title)}"
        image_name = f"{product_id}.webp"
        save_implant_image(implants, page, ASSETS / image_name)
        products.append({
            "id": product_id,
            "type": "implant",
            "title": title,
            "category": implant_category(index + 1),
            "image": f"assets/products/{image_name}",
            "summary": specs[0] if specs else f"{len(rows)} available configuration{'s' if len(rows) != 1 else ''}",
            "specs": specs,
            "variants": rows,
            "sourcePage": index + 1,
        })
    implants.close()

    instruments = fitz.open(INSTRUMENTS_PDF)
    for index in range(1, len(instruments)):
        page = instruments[index]
        base_title = instrument_title(page)
        sheet = instrument_sheet_number(page, index + 1)
        title = f"{base_title} - Sheet {sheet}"
        product_id = f"instrument-{index + 1:03d}-{slug(base_title)}"
        image_name = f"{product_id}.webp"
        ocr = save_instrument_sheet(page, ASSETS / image_name)
        products.append({
            "id": product_id,
            "type": "instrument",
            "title": title,
            "category": "Instrument Sets",
            "image": f"assets/products/{image_name}",
            "summary": "Labelled orthopaedic instrument sheet",
            "specs": ["Original labelled instrument sheet", f"Catalogue sheet {sheet}"],
            "variants": [{"code": f"SHEET {sheet}", "particular": base_title, "size": "Order enquiry"}],
            "sourcePage": index + 1,
            "searchKeywords": ocr,
        })
    instruments.close()

    payload = {
        "brand": "XL Orthopaedics",
        "contactEmail": "unisaket@gmail.com",
        "secondaryEmail": "xlortho@yahoo.com",
        "address": "F 35 Sector A7 Pocket 2, Tronica City, Loni, Ghaziabad - 201103",
        "products": products,
    }
    (DIST / "products.json").write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"products={len(products)} variants={sum(len(p['variants']) for p in products)}")


if __name__ == "__main__":
    main()
