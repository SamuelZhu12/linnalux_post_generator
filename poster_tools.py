from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable
from urllib.request import Request, urlopen

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "output" / "poster_assets"
DEFAULT_XLSX = OUTPUT_DIR / "new_arrival_inventory.xlsx"
GOOGLE_SHEET_ID_RE = re.compile(r"/spreadsheets/d/([a-zA-Z0-9-_]+)")


@dataclass(frozen=True)
class BagRow:
    sort_order: int
    brand: str
    style_name: str
    color: str
    size: str
    leather: str
    hardware_color: str
    condition: str
    set_contents: str
    serial_or_stamp: str
    wholesale_price_hkd: str
    image_path: str
    sold_out_status: str = ""
    notes: str = ""


SAMPLE_ROWS: list[BagRow] = [
    BagRow(1, "CHANEL", "Classic 11.12 Medium", "Black", "25.5cm", "Caviar", "Gold", "Very good", "Dust bag", "Series card included", "HKD 28,800", "output/bag_excel/images/01_chanel.jpg"),
    BagRow(2, "CHANEL", "Chanel 19 Handbag", "Black", "26cm", "Lambskin", "Gold / Ruthenium", "Very good", "Dust bag", "Series 30", "HKD 23,800", "output/bag_excel/images/02_chanel.jpg"),
    BagRow(3, "HERMES", "Birkin 25", "Etoupe", "25cm", "Togo", "Gold", "Very good", "Dust bag + box", "Stamp U", "HKD 198,000", "output/bag_excel/images/03_hermes.jpg"),
    BagRow(4, "CHANEL", "Chanel 22 Small", "White", "35cm", "Shiny Calfskin", "Gold", "Good", "Dust bag", "Series microchip", "HKD 34,800", "output/bag_excel/images/04_chanel.jpg"),
    BagRow(5, "HERMES", "Kelly Sellier 25", "Gold", "25cm", "Epsom", "Gold", "Very good", "Dust bag + box", "Stamp B", "HKD 228,000", "output/bag_excel/images/05_hermes.jpg"),
    BagRow(6, "DIOR", "Medium Lady Dior", "Black", "24cm", "Lambskin", "Gold", "Very good", "Dust bag", "With strap", "HKD 26,800", "output/bag_excel/images/06_dior.jpg"),
    BagRow(7, "DIOR", "Saddle Bag", "Black", "25.5cm", "Grained Calfskin", "Antique Gold", "Good", "Dust bag", "Shoulder strap included", "HKD 18,800", "output/bag_excel/images/07_dior.jpg"),
    BagRow(8, "DIOR", "Medium Book Tote", "Blue Oblique", "36cm", "Canvas", "N/A", "Very good", "Dust bag", "No strap", "HKD 17,200", "output/bag_excel/images/08_dior.jpg"),
    BagRow(9, "LOUIS VUITTON", "Neverfull MM", "Monogram", "31cm", "Monogram Canvas", "Gold", "Good", "Pouch included", "Date code present", "HKD 11,500", "output/bag_excel/images/09_louis_vuitton.jpg"),
    BagRow(10, "LOUIS VUITTON", "Speedy Bandouliere 25", "Monogram", "25cm", "Monogram Canvas", "Gold", "Very good", "Strap + lock", "Date code present", "HKD 9,800", "output/bag_excel/images/10_louis_vuitton.jpg"),
    BagRow(11, "LOUIS VUITTON", "OnTheGo MM", "Monogram Giant", "35cm", "Canvas", "Gold", "Very good", "Pouch included", "Chip version", "HKD 22,800", "output/bag_excel/images/11_louis_vuitton.jpg"),
    BagRow(12, "PRADA", "Re-Edition 2005 Re-Nylon", "Black", "22cm", "Re-Nylon / Saffiano", "Silver", "Good", "Mini pouch + strap", "Card included", "HKD 8,600", "output/bag_excel/images/12_prada.jpg"),
    BagRow(13, "PRADA", "Galleria Medium", "Black", "28cm", "Saffiano", "Gold", "Very good", "Strap + clochette", "Card included", "HKD 12,800", "output/bag_excel/images/13_prada.jpg"),
    BagRow(14, "GUCCI", "Jackie 1961 Small", "Black", "28cm", "Leather", "Pale Gold", "Very good", "Dust bag", "Piston closure", "HKD 14,800", "output/bag_excel/images/14_gucci.jpg"),
    BagRow(15, "SAINT LAURENT", "Medium Loulou", "Black", "32cm", "Y-Quilted Leather", "Silver", "Good", "Dust bag", "No card", "HKD 13,800", "output/bag_excel/images/15_saint_laurent.jpg"),
    BagRow(16, "CELINE", "Triomphe Shoulder Bag", "Tan", "22cm", "Calfskin", "Gold", "Very good", "Dust bag + box", "Classic box style", "HKD 18,800", "output/bag_excel/images/16_celine.jpg"),
    BagRow(17, "BOTTEGA VENETA", "Small Andiamo", "Fondant", "25cm", "Intrecciato Leather", "Brass", "Very good", "Dust bag", "Top handle + strap", "HKD 26,800", "output/bag_excel/images/17_bottega_veneta.jpg"),
    BagRow(18, "LOEWE", "Puzzle Bag Small", "Tan", "24cm", "Classic Calfskin", "Gold", "Good", "Dust bag + strap", "Original strap included", "HKD 14,800", "output/bag_excel/images/18_loewe.jpg"),
]


COLUMNS = [
    ("sort_order", "排序"),
    ("brand", "品牌名"),
    ("style_name", "款式名称"),
    ("color", "颜色"),
    ("size", "Size"),
    ("leather", "Leather / 材质"),
    ("hardware_color", "扣件颜色"),
    ("condition", "成色"),
    ("set_contents", "Set / 配件"),
    ("serial_or_stamp", "Serial / Stamp"),
    ("wholesale_price_hkd", "批发价"),
    ("image_path", "图片路径"),
    ("sold_out_status", "是否售罄"),
    ("notes", "备注"),
]


def create_sample_excel(path: Path = DEFAULT_XLSX, rows: Iterable[BagRow] = SAMPLE_ROWS) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Inventory"
    sheet.freeze_panes = "A2"

    header_fill = PatternFill(fill_type="solid", fgColor="D9C08A")
    header_font = Font(name="Arial Bold", bold=True, color="3B2C18")

    for column_index, (_, title) in enumerate(COLUMNS, start=1):
        cell = sheet.cell(row=1, column=column_index, value=title)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for row_index, bag in enumerate(rows, start=2):
        for column_index, (field_name, _) in enumerate(COLUMNS, start=1):
            value = getattr(bag, field_name)
            cell = sheet.cell(row=row_index, column=column_index, value=value)
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    widths = {
        "A": 8,
        "B": 18,
        "C": 28,
        "D": 14,
        "E": 12,
        "F": 20,
        "G": 12,
        "H": 12,
        "I": 24,
        "J": 20,
        "K": 14,
        "L": 34,
        "M": 22,
        "N": 22,
    }
    for column_letter, width in widths.items():
        sheet.column_dimensions[column_letter].width = width

    workbook.save(path)
    return path


def extract_google_sheet_id(sheet_url: str) -> str:
    match = GOOGLE_SHEET_ID_RE.search(sheet_url)
    if not match:
        raise ValueError("Invalid Google Sheet URL.")
    return match.group(1)


def download_google_sheet_xlsx(sheet_url: str, output_path: Path) -> Path:
    sheet_id = extract_google_sheet_id(sheet_url)
    export_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=xlsx"
    request = Request(export_url, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(request, timeout=60) as response:
        output_path.write_bytes(response.read())
    return output_path


def extract_sheet_images(sheet, image_output_dir: Path) -> dict[int, str]:
    image_output_dir.mkdir(parents=True, exist_ok=True)
    image_map: dict[int, str] = {}
    for index, image in enumerate(getattr(sheet, "_images", []), start=1):
        anchor = getattr(image, "anchor", None)
        if not anchor or not hasattr(anchor, "_from"):
            continue
        row_index = anchor._from.row + 1
        image_bytes = image._data()
        image_format = (getattr(image, "format", "") or "png").lower()
        suffix = ".jpg" if image_format in {"jpeg", "jpg"} else f".{image_format}"
        image_path = image_output_dir / f"row_{row_index:04d}_{index:02d}{suffix}"
        image_path.write_bytes(image_bytes)
        image_map[row_index] = str(image_path)
    return image_map


def load_inventory_rows(path: Path, image_output_dir: Path | None = None) -> list[dict[str, str]]:
    workbook = load_workbook(path)
    sheet = workbook.worksheets[0]
    expected_headers = column_titles()
    raw_headers = [sheet.cell(row=1, column=index).value for index in range(1, max(sheet.max_column, len(expected_headers)) + 1)]
    headers = [str(header).strip() if header else "" for header in raw_headers]
    image_map = extract_sheet_images(sheet, image_output_dir) if image_output_dir else {}
    rows: list[dict[str, str]] = []
    for row_index in range(2, sheet.max_row + 1):
        row: dict[str, str] = {header: "" for header in expected_headers}
        for column_index, header in enumerate(headers, start=1):
            if not header:
                continue
            row[header] = str(sheet.cell(row=row_index, column=column_index).value or "").strip()
        if image_map.get(row_index):
            row["图片路径"] = image_map[row_index]
        if not row["品牌名"] or not row["款式名称"]:
            continue
        rows.append(row)
    return rows


def column_titles() -> list[str]:
    return [title for _, title in COLUMNS]
