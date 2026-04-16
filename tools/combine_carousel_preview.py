#!/usr/bin/env python3
from __future__ import annotations
"""
Combine N carousel slide PNGs into a preview grid with slide labels.

Auto-picks a grid shape that stays readable:
  - 3 slides    -> 3 cols x 1 row
  - 4 slides    -> 4 cols x 1 row
  - 5-6 slides  -> 3 cols x N rows
  - 7-12 slides -> 4 cols x N rows
  - 13+ slides  -> 5 cols x N rows

Usage:
    python tools/combine_carousel_preview.py \
        --inputs batch-1/slide_01.png batch-1/slide_02.png ... \
        --output batch-1/preview.png
"""

import argparse
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# Per-cell layout
CELL_W = 360
CELL_H = 450  # 1080x1350 scaled down 3x
PADDING = 16
LABEL_H = 36
LABEL_FONT_SIZE = 20
BG_COLOR = (15, 15, 15)
LABEL_BG = (35, 35, 35)
LABEL_FG = (240, 240, 240)

FONT_PATHS = [
    "/System/Library/Fonts/Helvetica.ttc",
    "/System/Library/Fonts/Arial.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def load_font(size: int):
    for path in FONT_PATHS:
        try:
            return ImageFont.truetype(path, size)
        except (IOError, OSError):
            continue
    return ImageFont.load_default()


def pick_grid(n: int) -> tuple[int, int]:
    if n <= 3:
        return n, 1
    if n == 4:
        return 4, 1
    if n <= 6:
        cols = 3
    elif n <= 12:
        cols = 4
    else:
        cols = 5
    rows = math.ceil(n / cols)
    return cols, rows


def combine(image_paths: list[str], output_path: str) -> None:
    n = len(image_paths)
    cols, rows = pick_grid(n)

    grid_w = cols * CELL_W + (cols + 1) * PADDING
    cell_total_h = CELL_H + LABEL_H
    grid_h = rows * cell_total_h + (rows + 1) * PADDING

    grid = Image.new("RGB", (grid_w, grid_h), BG_COLOR)
    draw = ImageDraw.Draw(grid)
    font = load_font(LABEL_FONT_SIZE)

    for idx, img_path in enumerate(image_paths):
        col = idx % cols
        row = idx // cols
        x = col * (CELL_W + PADDING) + PADDING
        y = row * (cell_total_h + PADDING) + PADDING

        # Label
        draw.rectangle([x, y, x + CELL_W, y + LABEL_H], fill=LABEL_BG)
        label = f"Slide {idx + 1}"
        draw.text((x + 12, y + 6), label, fill=LABEL_FG, font=font)

        thumb_y = y + LABEL_H
        try:
            img = Image.open(img_path).convert("RGB")
            img = img.resize((CELL_W, CELL_H), Image.LANCZOS)
            grid.paste(img, (x, thumb_y))
        except Exception as e:
            print(f"  Warning: could not load {img_path}: {e}", file=sys.stderr)
            draw.rectangle(
                [x, thumb_y, x + CELL_W, thumb_y + CELL_H], fill=(50, 50, 50)
            )
            draw.text(
                (x + CELL_W // 2 - 40, thumb_y + CELL_H // 2),
                f"[{label}]",
                fill=(180, 180, 180),
                font=font,
            )

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    grid.save(output_path, quality=95)
    print(f"  Saved preview grid: {output_path}")


def main():
    parser = argparse.ArgumentParser(description="Combine carousel slides into a preview grid")
    parser.add_argument("--inputs", nargs="+", required=True, help="Slide PNG paths in order")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    combine(args.inputs, args.output)


if __name__ == "__main__":
    main()
