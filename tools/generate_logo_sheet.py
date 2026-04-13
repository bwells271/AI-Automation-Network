#!/usr/bin/env python3
from __future__ import annotations
"""
Generate a logo reference sheet from a single logo PNG.

Same concept as a character sheet for a person — shows the logo on multiple
backgrounds so the image generation model understands it as a visual mark to
reproduce, not text to typeset.

The sheet is saved as {logo_stem}_sheet.png alongside the original logo and
auto-detected by generate_thumbnail.py on subsequent runs.

Usage:
    python youtube-thumbnails/tools/generate_logo_sheet.py path/to/logo.png

    # Regenerate even if sheet already exists:
    python youtube-thumbnails/tools/generate_logo_sheet.py path/to/logo.png --force
"""

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# Sheet layout
CELL_SIZE = 480          # Each cell is 480×480px
PADDING = 48             # Logo padding within each cell
LABEL_HEIGHT = 36        # Label bar at the bottom of each cell
GRID_COLS = 2
GRID_ROWS = 2

BACKGROUNDS = [
    ((255, 255, 255), "ON WHITE"),
    ((10, 10, 10),    "ON BLACK"),
    ((28, 32, 44),    "ON DARK NAVY"),
    ((100, 100, 108), "ON GRAY"),
]

LABEL_TEXT_COLOR = (220, 220, 220)
LABEL_BG_DARK = (30, 30, 30)
LABEL_BG_LIGHT = (200, 200, 200)
LABEL_TEXT_DARK = (50, 50, 50)


def load_font(size: int = 16) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for name in ["HelveticaNeue", "Helvetica", "Arial", "DejaVuSans", "LiberationSans"]:
        for suffix in [".ttf", ".otf"]:
            for base in [
                "/System/Library/Fonts/",
                "/Library/Fonts/",
                "/usr/share/fonts/truetype/dejavu/",
                "/usr/share/fonts/truetype/liberation/",
            ]:
                candidate = Path(base) / f"{name}{suffix}"
                if candidate.exists():
                    try:
                        return ImageFont.truetype(str(candidate), size)
                    except Exception:
                        continue
    return ImageFont.load_default()


def make_cell(logo: Image.Image, bg_color: tuple[int, int, int], label: str) -> Image.Image:
    """Render a single grid cell: logo centered on bg_color with a label strip."""
    cell = Image.new("RGBA", (CELL_SIZE, CELL_SIZE + LABEL_HEIGHT), (*bg_color, 255))
    draw = ImageDraw.Draw(cell)

    # Label bar
    is_dark_bg = sum(bg_color) < 400
    label_bg = LABEL_BG_DARK if is_dark_bg else (180, 180, 180)
    label_text_color = LABEL_TEXT_COLOR if is_dark_bg else LABEL_TEXT_DARK
    draw.rectangle([(0, CELL_SIZE), (CELL_SIZE, CELL_SIZE + LABEL_HEIGHT)], fill=label_bg)

    font = load_font(14)
    try:
        bbox = draw.textbbox((0, 0), label, font=font)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]
    except AttributeError:
        text_w, text_h = draw.textsize(label, font=font)  # type: ignore[attr-defined]
    draw.text(
        ((CELL_SIZE - text_w) // 2, CELL_SIZE + (LABEL_HEIGHT - text_h) // 2),
        label, fill=label_text_color, font=font,
    )

    # Logo: scale to fit within padding, preserve aspect ratio
    max_size = CELL_SIZE - PADDING * 2
    logo_copy = logo.copy()
    logo_copy.thumbnail((max_size, max_size), Image.LANCZOS)

    # Paste — handle transparency
    lw, lh = logo_copy.size
    x = (CELL_SIZE - lw) // 2
    y = (CELL_SIZE - lh) // 2

    if logo_copy.mode == "RGBA":
        cell.paste(logo_copy, (x, y), mask=logo_copy.split()[3])
    else:
        cell.paste(logo_copy, (x, y))

    return cell


def generate_sheet(logo_path: Path, force: bool = False) -> Path:
    """
    Generate a 2×2 reference sheet for a logo.

    Returns the path to the saved sheet. If the sheet already exists and
    force=False, returns immediately without regenerating.
    """
    sheet_path = logo_path.parent / f"{logo_path.stem}_sheet.png"

    if sheet_path.exists() and not force:
        print(f"  Sheet already exists: {sheet_path.name}", file=sys.stderr)
        return sheet_path

    print(f"  Generating logo sheet for: {logo_path.name}", file=sys.stderr)

    logo = Image.open(logo_path).convert("RGBA")

    cell_h = CELL_SIZE + LABEL_HEIGHT
    sheet_w = CELL_SIZE * GRID_COLS
    sheet_h = cell_h * GRID_ROWS

    sheet = Image.new("RGBA", (sheet_w, sheet_h), (20, 20, 20, 255))

    for i, (bg_color, label) in enumerate(BACKGROUNDS):
        col = i % GRID_COLS
        row = i // GRID_COLS
        cell = make_cell(logo, bg_color, label)
        x = col * CELL_SIZE
        y = row * cell_h
        sheet.paste(cell, (x, y))

    # Save as PNG
    sheet.convert("RGB").save(str(sheet_path), "PNG")
    print(f"  Logo sheet saved: {sheet_path.name}", file=sys.stderr)
    return sheet_path


def main():
    parser = argparse.ArgumentParser(description="Generate a logo reference sheet")
    parser.add_argument("logo", help="Path to the logo PNG")
    parser.add_argument("--force", action="store_true", help="Regenerate even if sheet exists")
    args = parser.parse_args()

    logo_path = Path(args.logo)
    if not logo_path.exists():
        print(f"ERROR: File not found: {logo_path}", file=sys.stderr)
        sys.exit(1)

    sheet_path = generate_sheet(logo_path, force=args.force)
    print(str(sheet_path))


if __name__ == "__main__":
    main()
