from __future__ import annotations

import argparse
import io
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from PIL import Image, ImageColor, ImageDraw, ImageEnhance, ImageFont, ImageOps

from poster_tools import DEFAULT_XLSX, OUTPUT_DIR, ROOT, load_inventory_rows


CANVAS_WIDTH = 1600
PADDING_X = 90
TOP_PADDING = 70
BOTTOM_PADDING = 70
TEXT_COLUMN_WIDTH = 700
IMAGE_COLUMN_WIDTH = 620
GUTTER = 34
ITEM_GAP = 26
SECTION_GAP = 20
DETAIL_LINE_GAP = 10

BG = "#fbf8f1"
GOLD = "#9d7728"
DARK = "#4c3b28"
LIGHT_GOLD = "#cfbb87"
MUTED = "#746450"


def font_candidates() -> dict[str, list[str]]:
    return {
        "title": [
            str(ROOT / "assets" / "fonts" / "NotoSerif-Regular.ttf"),
            "/System/Library/Fonts/Supplemental/Times New Roman.ttf",
            "/System/Library/Fonts/Times.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSerif-Regular.ttf",
        ],
        "body": [
            str(ROOT / "assets" / "fonts" / "NotoSans-Regular.ttf"),
            "/System/Library/Fonts/Supplemental/Georgia.ttf",
            "/System/Library/Fonts/STHeiti Light.ttc",
            "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
        ],
        "brand": [
            str(ROOT / "assets" / "fonts" / "NotoSerif-Bold.ttf"),
            "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf",
            "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSerif-Bold.ttf",
        ],
    }


def load_font(group: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in font_candidates()[group]:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


TITLE_FONT = load_font("title", 60)
BRAND_FONT = load_font("brand", 28)
NAME_FONT = load_font("body", 26)
BODY_FONT = load_font("body", 22)
PRICE_FONT = load_font("body", 24)
LOGO_FONT = load_font("brand", 40)


def text_height(font: ImageFont.ImageFont, text: str) -> int:
    bbox = font.getbbox(text or "A")
    return bbox[3] - bbox[1]


def wrap_text(text: str, font: ImageFont.ImageFont, max_width: int) -> list[str]:
    if not text:
        return [""]
    words = text.split()
    if not words:
        return [text]

    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        trial = f"{current} {word}"
        if font.getlength(trial) <= max_width:
            current = trial
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def draw_centered_text(draw: ImageDraw.ImageDraw, text: str, y: int, font: ImageFont.ImageFont, fill: str) -> int:
    width = int(font.getlength(text))
    x = (CANVAS_WIDTH - width) // 2
    draw.text((x, y), text, font=font, fill=fill)
    return y + text_height(font, text)


def draw_corner(draw: ImageDraw.ImageDraw, x: int, y: int, mirrored: bool = False) -> None:
    line_color = LIGHT_GOLD
    step = 26
    horizontal = [(0, 0), (step * 4, 0), (step * 4, step), (step * 5, step), (step * 5, 0), (step * 7, 0)]
    vertical = [(0, 0), (0, step * 7)]

    def tx(point: tuple[int, int]) -> tuple[int, int]:
        px, py = point
        return (x - px if mirrored else x + px, y + py)

    draw.line([tx(p) for p in horizontal], fill=line_color, width=3)
    draw.line([tx(p) for p in vertical], fill=line_color, width=3)
    for offset_x, offset_y in [(step, step), (step * 2, step * 2), (step * 3, step), (step * 1, step * 4), (step * 4, step * 3), (step * 6, step * 1)]:
        left = x - offset_x if mirrored else x + offset_x
        draw.rectangle((left, y + offset_y, left + step, y + offset_y + step), outline=line_color, width=3)


def draw_header(draw: ImageDraw.ImageDraw) -> int:
    draw_corner(draw, 70, 70, mirrored=False)
    draw_corner(draw, CANVAS_WIDTH - 70, 70, mirrored=True)

    flourish_y = 110
    draw.line((560, flourish_y, 1040, flourish_y), fill=GOLD, width=4)
    for i in range(5):
        offset = i * 22
        draw.arc((760 - offset, flourish_y - 38 - offset // 3, 840 + offset, flourish_y + 38 + offset // 3), 200, 340, fill=GOLD, width=3)
        draw.arc((760 - offset, flourish_y - 38 - offset // 3, 840 + offset, flourish_y + 38 + offset // 3), 20, 160, fill=GOLD, width=3)

    logo_y = 155
    draw_centered_text(draw, "Linna Luxury", logo_y, LOGO_FONT, DARK)
    title_y = 250
    title_y = draw_centered_text(draw, "NEW ARRIVAL LIST", title_y, TITLE_FONT, GOLD)
    draw.line((350, title_y + 20, 1250, title_y + 20), fill=LIGHT_GOLD, width=2)
    return title_y + 55


def item_height(row: dict[str, str]) -> int:
    title_lines = wrap_text(f"{row['款式名称']} ({row['颜色']})", NAME_FONT, TEXT_COLUMN_WIDTH - 10)
    details = detail_lines(row)
    detail_total = sum(text_height(BODY_FONT, line) for line in details) + max(0, len(details) - 1) * DETAIL_LINE_GAP
    text_total = len(title_lines) * (text_height(NAME_FONT, "A") + 6) + 10 + detail_total
    return max(text_total, 340) + ITEM_GAP


def detail_lines(row: dict[str, str]) -> list[str]:
    lines = [
        f"• Size: {row['Size']}",
        f"• Leather: {row['Leather / 材质']}",
        f"• Hardware: {row['扣件颜色']}",
        f"• Condition: {row['成色']}",
        f"• Set: {row['Set / 配件']}",
    ]
    if row["Serial / Stamp"]:
        lines.append(f"• Serial / Stamp: {row['Serial / Stamp']}")
    lines.append(f"• Price: {row['批发价']}")
    if row["备注"]:
        lines.append(f"• Notes: {row['备注']}")
    return lines


def crop_to_fill(image: Image.Image, width: int, height: int) -> Image.Image:
    image = ImageOps.exif_transpose(image)
    source_ratio = image.width / image.height
    target_ratio = width / height

    if source_ratio > target_ratio:
        new_height = height
        new_width = int(height * source_ratio)
    else:
        new_width = width
        new_height = int(width / source_ratio)

    resized = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
    left = max(0, (new_width - width) // 2)
    top = max(0, (new_height - height) // 2)
    cropped = resized.crop((left, top, left + width, top + height))
    cropped = ImageEnhance.Sharpness(cropped).enhance(1.3)
    return ImageEnhance.Contrast(cropped).enhance(1.03)


def resolve_image(path_str: str, base_dir: Path) -> Path | None:
    if not path_str:
        return None
    path = Path(path_str)
    if path.is_absolute() and path.exists():
        return path
    candidate = (base_dir / path).resolve()
    if candidate.exists():
        return candidate
    candidate = (Path.cwd() / path).resolve()
    if candidate.exists():
        return candidate
    return None


def is_remote_image(path_str: str) -> bool:
    parsed = urlparse(path_str)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def load_image_from_source(path_str: str, base_dir: Path) -> Image.Image | None:
    if not path_str:
        return None

    if is_remote_image(path_str):
        candidate_urls = [path_str]
        if "unsplash.com" in path_str and "w=" in path_str:
            candidate_urls.insert(0, path_str.replace("w=1200", "w=2400").replace("w=1080", "w=2400"))

        for candidate_url in candidate_urls:
            try:
                request = Request(candidate_url, headers={"User-Agent": "Mozilla/5.0"})
                with urlopen(request, timeout=20) as response:
                    return Image.open(io.BytesIO(response.read())).convert("RGB")
            except Exception:
                continue
        return None

    image_path = resolve_image(path_str, base_dir)
    if not image_path:
        return None
    return Image.open(image_path).convert("RGB")


def draw_item(draw: ImageDraw.ImageDraw, canvas: Image.Image, row: dict[str, str], y: int, base_dir: Path) -> int:
    text_x = PADDING_X + 10
    image_x = PADDING_X + TEXT_COLUMN_WIDTH + GUTTER
    current_y = y
    for line in wrap_text(f"{row['款式名称']} ({row['颜色']})", NAME_FONT, TEXT_COLUMN_WIDTH - 10):
        draw.text((text_x, current_y), line, font=NAME_FONT, fill=DARK)
        current_y += text_height(NAME_FONT, line) + 6
    current_y += 8

    for line in detail_lines(row):
        font = PRICE_FONT if line.startswith("• Price:") else BODY_FONT
        color = GOLD if line.startswith("• Price:") else MUTED
        draw.text((text_x + 20, current_y), line, font=font, fill=color)
        current_y += text_height(font, line) + DETAIL_LINE_GAP

    image_top = y + 2
    image_height = 340
    image_box = (image_x, image_top, image_x + IMAGE_COLUMN_WIDTH, image_top + image_height)

    try:
        source = load_image_from_source(row["图片路径"], base_dir)
    except Exception:
        source = None

    if source:
        with source:
            bag_image = crop_to_fill(source, IMAGE_COLUMN_WIDTH, image_height)
            canvas.paste(bag_image, (image_x, image_top))
    else:
        placeholder_text = "IMAGE\nNOT FOUND"
        draw.rectangle(image_box, outline=LIGHT_GOLD, width=2)
        draw.multiline_text((image_x + 180, image_top + 130), placeholder_text, font=BODY_FONT, fill=MUTED, align="center", spacing=8)

    return y + max(current_y - y, image_height) + ITEM_GAP


def poster_height(grouped_rows: dict[str, list[dict[str, str]]]) -> int:
    total = TOP_PADDING + 280
    for brand, rows in grouped_rows.items():
        total += text_height(BRAND_FONT, brand) + 12
        total += sum(item_height(row) for row in rows)
        total += SECTION_GAP
    total += BOTTOM_PADDING
    return total


def create_poster(excel_path: Path, output_path: Path) -> Path:
    rows = load_inventory_rows(excel_path)
    rows.sort(key=lambda row: int(row["排序"] or 9999))

    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        grouped[row["品牌名"]].append(row)

    canvas = Image.new("RGB", (CANVAS_WIDTH, poster_height(grouped)), ImageColor.getrgb(BG))
    draw = ImageDraw.Draw(canvas)

    y = draw_header(draw)
    base_dir = ROOT
    for brand, brand_rows in grouped.items():
        draw.text((PADDING_X, y), brand, font=BRAND_FONT, fill=GOLD)
        y += text_height(BRAND_FONT, brand) + 12
        draw.line((PADDING_X, y, PADDING_X + 160, y), fill=LIGHT_GOLD, width=2)
        y += 18
        for row in brand_rows:
            y = draw_item(draw, canvas, row, y, base_dir)
        y += SECTION_GAP

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path, quality=95)
    return output_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a luxury style poster JPG from an inventory Excel file.")
    parser.add_argument("--excel", type=Path, default=DEFAULT_XLSX, help="Path to the source Excel file.")
    parser.add_argument("--output", type=Path, default=OUTPUT_DIR / "new_arrival_poster.jpg", help="Path to the output JPG.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    poster_path = create_poster(args.excel.resolve(), args.output.resolve())
    print(f"Poster created: {poster_path}")


if __name__ == "__main__":
    main()
