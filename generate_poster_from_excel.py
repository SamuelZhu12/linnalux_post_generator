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
EDITORIAL_TITLE_FONT = load_font("body", 30)
EDITORIAL_META_FONT = load_font("body", 20)
EDITORIAL_DETAIL_FONT = load_font("body", 16)
EDITORIAL_HERO_FONT = load_font("title", 88)
COLUMN_SECTION_FONT = load_font("brand", 26)
COLUMN_SUBTITLE_FONT = load_font("title", 48)
COLUMN_DETAIL_FONT = load_font("body", 23)
COLUMN_STYLE_FONT = load_font("body", 30)
COLUMN_META_FONT = load_font("body", 22)
COLUMN_PRICE_FONT = load_font("brand", 26)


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


def draw_brand_header(
    draw: ImageDraw.ImageDraw,
    *,
    brand_text: str = "Linna Luxury",
    title_text: str = "New Arrival List",
    top_y: int = 84,
    rule_color: str = "#2f2c26",
    brand_fill: str = "#26231f",
    title_fill: str = "#1c1b19",
    line_width: int = 2,
) -> int:
    draw.text((PADDING_X, top_y), brand_text, font=LOGO_FONT, fill=brand_fill)
    title_y = top_y + text_height(LOGO_FONT, "A") + 18
    draw.text((PADDING_X, title_y), title_text, font=EDITORIAL_HERO_FONT, fill=title_fill)
    rule_y = title_y + text_height(EDITORIAL_HERO_FONT, "A") + 60
    draw.line((PADDING_X, rule_y, CANVAS_WIDTH - PADDING_X, rule_y), fill=rule_color, width=line_width)
    return rule_y + 34


def make_editorial_background(width: int, height: int) -> Image.Image:
    base = Image.new("RGB", (width, height), ImageColor.getrgb("#ede9df"))
    draw = ImageDraw.Draw(base)
    draw.rectangle((48, 28, width - 48, height - 28), outline=ImageColor.getrgb("#5d5549"), width=2)
    draw.rectangle((86, 72, width - 86, height - 72), outline=ImageColor.getrgb("#cfc7b8"), width=1)
    return base


def editorial_grid_metrics(count: int) -> tuple[int, int, int, int]:
    columns = 3
    card_width = 400
    image_size = 366
    row_gap = 52
    header_height = 280
    footer_height = 80
    rows = max(1, (count + columns - 1) // columns)
    card_height = 48 + image_size + 182
    height = 92 + header_height + rows * card_height + (rows - 1) * row_gap + footer_height
    return columns, card_width, image_size, height


def draw_editorial_card(
    draw: ImageDraw.ImageDraw,
    canvas: Image.Image,
    row: dict[str, str],
    x: int,
    y: int,
    card_width: int,
    image_size: int,
    base_dir: Path,
) -> None:
    title = (row["品牌名"] or row["款式名称"] or "NEW ARRIVAL").upper()
    title_lines = wrap_text(title, EDITORIAL_TITLE_FONT, card_width)
    current_y = y
    for line in title_lines[:2]:
        draw.text((x, current_y), line, font=EDITORIAL_TITLE_FONT, fill="#151515")
        current_y += text_height(EDITORIAL_TITLE_FONT, line) + 4

    rule_y = current_y + 10
    draw.line((x, rule_y, x + card_width, rule_y), fill="#1e1e1e", width=2)

    image_top = rule_y + 26
    image_box = (x, image_top, x + image_size, image_top + image_size)
    image_bg = Image.new("RGB", (image_size, image_size), ImageColor.getrgb("#f3eee4"))
    texture = Image.effect_noise((image_size, image_size), 8).convert("L")
    texture = ImageOps.colorize(texture, black="#ddd5c7", white="#fcf8f1")
    image_bg = Image.blend(image_bg, texture, 0.18)
    canvas.paste(image_bg, (x, image_top))

    try:
        source = load_image_from_source(row["图片路径"], base_dir)
    except Exception:
        source = None

    if source:
        with source:
            product = crop_to_fill(source, image_size - 44, image_size - 44)
            shadow = Image.new("RGBA", (image_size - 20, image_size - 8), (0, 0, 0, 0))
            shadow_draw = ImageDraw.Draw(shadow)
            shadow_draw.ellipse((80, image_size - 88, image_size - 110, image_size - 48), fill=(0, 0, 0, 38))
            canvas.paste(shadow, (x + 10, image_top + 4), shadow)
            canvas.paste(product, (x + 22, image_top + 22))
    else:
        draw.rectangle(image_box, outline="#b6ad9e", width=2)
        draw.multiline_text(
            (x + image_size // 2, image_top + image_size // 2 - 18),
            "IMAGE\nNOT FOUND",
            font=EDITORIAL_META_FONT,
            fill="#7e7466",
            anchor="mm",
            align="center",
            spacing=8,
        )

    meta_y = image_top + image_size + 18
    left_meta = row["款式名称"] or row["品牌名"]
    right_meta = row["批发价"]
    if left_meta:
        draw.text((x, meta_y), left_meta, font=EDITORIAL_META_FONT, fill="#2d2d2d")
    if right_meta:
        right_width = int(PRICE_FONT.getlength(right_meta))
        draw.text((x + card_width - right_width, meta_y - 2), right_meta, font=PRICE_FONT, fill=GOLD)

    color_y = meta_y + text_height(EDITORIAL_META_FONT, "A") + 6
    color_text = row["颜色"]
    if color_text:
        draw.text((x, color_y), color_text, font=EDITORIAL_DETAIL_FONT, fill="#7a7266")

    details = [
        ("SIZE", row["Size"]),
        ("LEATHER", row["Leather / 材质"]),
        ("HARDWARE", row["扣件颜色"]),
        ("CONDITION", row["成色"]),
        ("SET", row["Set / 配件"]),
        ("SERIAL", row["Serial / Stamp"]),
        ("NOTES", row["备注"]),
    ]
    details = [(label, value) for label, value in details if value]
    detail_y = color_y + text_height(EDITORIAL_DETAIL_FONT, "A") + 12
    left_x = x
    right_x = x + card_width // 2 + 10
    row_step = 24

    for index, (label, value) in enumerate(details):
        detail_text = f"{label}: {value}"
        target_x = left_x if index % 2 == 0 else right_x
        target_y = detail_y + (index // 2) * row_step
        max_width = card_width // 2 - 14
        trimmed = detail_text
        while EDITORIAL_DETAIL_FONT.getlength(trimmed) > max_width and len(trimmed) > 4:
            trimmed = f"{trimmed[:-4]}..."
        draw.text((target_x, target_y), trimmed, font=EDITORIAL_DETAIL_FONT, fill="#5e584e")


def create_editorial_grid_poster(excel_path: Path, output_path: Path) -> Path:
    rows = load_inventory_rows(excel_path)
    rows.sort(key=lambda row: int(row["排序"] or 9999))

    columns, card_width, image_size, canvas_height = editorial_grid_metrics(len(rows))
    canvas = make_editorial_background(CANVAS_WIDTH, canvas_height)
    draw = ImageDraw.Draw(canvas)

    base_dir = ROOT
    grid_top = draw_brand_header(draw)
    column_gap = 64
    row_gap = 52
    start_x = (CANVAS_WIDTH - (columns * card_width + (columns - 1) * column_gap)) // 2
    card_height = 48 + image_size + 182

    for index, row in enumerate(rows):
        grid_x = index % columns
        grid_y = index // columns
        x = start_x + grid_x * (card_width + column_gap)
        y = grid_top + grid_y * (card_height + row_gap)
        draw_editorial_card(draw, canvas, row, x, y, card_width, image_size, base_dir)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path, quality=95)
    return output_path


def column_template_metrics(count: int) -> tuple[int, int]:
    columns = 2
    rows = max(1, (count + columns - 1) // columns)
    block_height = 486
    total_height = 84 + 214 + rows * block_height + (rows - 1) * 18 + 68
    return block_height, total_height


def column_detail_lines(row: dict[str, str]) -> list[str]:
    lines = [
        f"Size: {row['Size']}",
        f"Leather: {row['Leather / 材质']}",
        f"Hardware: {row['扣件颜色']}",
        f"Condition: {row['成色']}",
        f"Set: {row['Set / 配件']}",
    ]
    if row["Serial / Stamp"]:
        lines.append(f"Serial: {row['Serial / Stamp']}")
    if row["备注"]:
        lines.append(f"Notes: {row['备注']}")
    return lines


def draw_column_item(
    draw: ImageDraw.ImageDraw,
    canvas: Image.Image,
    row: dict[str, str],
    x: int,
    y: int,
    block_width: int,
    base_dir: Path,
) -> None:
    icon_x = x
    icon_y = y + 6
    draw.rounded_rectangle((icon_x, icon_y, icon_x + 30, icon_y + 30), radius=7, outline="#8c8377", width=2)
    draw.line((icon_x + 7, icon_y + 13, icon_x + 23, icon_y + 13), fill="#8c8377", width=2)
    draw.line((icon_x + 9, icon_y + 8, icon_x + 21, icon_y + 8), fill="#8c8377", width=2)

    brand_text = (row["品牌名"] or "BRAND").title()
    brand_x = x + 48
    draw.text((brand_x, y - 8), brand_text, font=COLUMN_SUBTITLE_FONT, fill="#2a261f")
    brand_rule_y = y + text_height(COLUMN_SUBTITLE_FONT, "A") + 12
    draw.line((brand_x, brand_rule_y, x + block_width, brand_rule_y), fill="#d7cebf", width=1)

    style_y = brand_rule_y + 18
    draw.text((x, style_y), row["款式名称"], font=COLUMN_STYLE_FONT, fill="#4f493f")
    color_y = style_y + text_height(COLUMN_STYLE_FONT, "A") + 12
    draw.text((x, color_y), row["颜色"], font=COLUMN_META_FONT, fill="#7a7266")

    price_text = row["批发价"]
    price_width = int(COLUMN_PRICE_FONT.getlength(price_text))
    draw.text((x + block_width - price_width, style_y), price_text, font=COLUMN_PRICE_FONT, fill="#8f6c26")

    image_top = color_y + text_height(COLUMN_META_FONT, "A") + 18
    image_size = 264
    image_bg = Image.new("RGB", (image_size, image_size), ImageColor.getrgb("#f2ecdf"))
    texture = Image.effect_noise((image_size, image_size), 6).convert("L")
    texture = ImageOps.colorize(texture, black="#dfd6c9", white="#fbf7f1")
    canvas.paste(Image.blend(image_bg, texture, 0.16), (x, image_top))

    try:
        source = load_image_from_source(row["图片路径"], base_dir)
    except Exception:
        source = None

    if source:
        with source:
            thumb = crop_to_fill(source, image_size - 14, image_size - 14)
            canvas.paste(thumb, (x + 7, image_top + 7))
    else:
        draw.rectangle((x, image_top, x + image_size, image_top + image_size), outline="#b8ae9f", width=2)

    line_x = x + image_size + 22
    line_y = image_top
    max_text_width = block_width - image_size - 24
    detail_line_height = text_height(COLUMN_META_FONT, "Ag") + 6
    detail_group_gap = 4

    for raw_line in column_detail_lines(row):
        bullet = f"• {raw_line}"
        wrapped = wrap_text(bullet, COLUMN_META_FONT, max_text_width)
        for wrapped_line in wrapped[:2]:
            draw.text((line_x, line_y), wrapped_line, font=COLUMN_META_FONT, fill="#4c473f")
            line_y += detail_line_height
        line_y += detail_group_gap


def create_editorial_columns_poster(excel_path: Path, output_path: Path) -> Path:
    rows = load_inventory_rows(excel_path)
    rows.sort(key=lambda row: int(row["排序"] or 9999))

    block_height, canvas_height = column_template_metrics(len(rows))
    canvas = make_editorial_background(CANVAS_WIDTH, canvas_height)
    draw = ImageDraw.Draw(canvas)

    content_top = draw_brand_header(draw)
    left_x = PADDING_X
    column_width = (CANVAS_WIDTH - PADDING_X * 2 - 44) // 2
    right_x = left_x + column_width + 44
    divider_x = left_x + column_width + 22
    draw.line((divider_x, content_top + 12, divider_x, canvas_height - 92), fill="#d1c7b8", width=2)

    base_dir = ROOT
    for index, row in enumerate(rows):
        column_index = index % 2
        row_index = index // 2
        x = left_x if column_index == 0 else right_x
        y = content_top + row_index * (block_height + 20)
        draw_column_item(draw, canvas, row, x, y, column_width, base_dir)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path, quality=95)
    return output_path


def create_classic_poster(excel_path: Path, output_path: Path) -> Path:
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


POSTER_CREATORS = {
    "classic": create_classic_poster,
    "editorial-grid": create_editorial_grid_poster,
    "editorial-columns": create_editorial_columns_poster,
}


def create_poster(excel_path: Path, output_path: Path, template: str = "classic") -> Path:
    if template not in POSTER_CREATORS:
        raise ValueError(f"Unsupported poster template: {template}")
    return POSTER_CREATORS[template](excel_path, output_path)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a luxury style poster JPG from an inventory Excel file.")
    parser.add_argument("--excel", type=Path, default=DEFAULT_XLSX, help="Path to the source Excel file.")
    parser.add_argument("--output", type=Path, default=OUTPUT_DIR / "new_arrival_poster.jpg", help="Path to the output JPG.")
    parser.add_argument("--template", choices=sorted(POSTER_CREATORS.keys()), default="classic", help="Poster template style.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    poster_path = create_poster(args.excel.resolve(), args.output.resolve(), template=args.template)
    print(f"Poster created: {poster_path}")


if __name__ == "__main__":
    main()
