#!/usr/bin/env python3
from __future__ import annotations
"""
Combine 4 thumbnail images into a 2×2 comparison grid with concept labels.

Usage:
    python tools/combine_thumbnails.py \
        --inputs A.png B.png C.png D.png \
        --output comparison.png

    # Custom labels (e.g. for variation grids):
    python tools/combine_thumbnails.py \
        --inputs B1.png B2.png B3.png B4.png \
        --labels "B1" "B2" "B3" "B4" \
        --output B_variations.png
"""

import argparse
import sys
from pathlib import Path

from dotenv import load_dotenv
from PIL import Image, ImageDraw, ImageFont

load_dotenv(Path(__file__).parent.parent / ".env")

# Grid layout constants
THUMB_W = 640
THUMB_H = 360
PADDING = 16
LABEL_H = 44
LABEL_FONT_SIZE = 26
BG_COLOR = (15, 15, 15)
LABEL_BG_COLOR = (35, 35, 35)
LABEL_TEXT_COLOR = (255, 255, 255)

# Try common system font paths
FONT_PATHS = [
    "/System/Library/Fonts/Helvetica.ttc",
    "/System/Library/Fonts/Arial.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in FONT_PATHS:
        try:
            return ImageFont.truetype(path, size)
        except (IOError, OSError):
            continue
    return ImageFont.load_default()


def combine(image_paths: list[str], output_path: str, labels: list[str]) -> None:
    # Grid is always 2 columns × 2 rows
    cols, rows = 2, 2
    grid_w = cols * THUMB_W + (cols + 1) * PADDING
    grid_h = rows * (THUMB_H + LABEL_H) + (rows + 1) * PADDING

    grid = Image.new("RGB", (grid_w, grid_h), BG_COLOR)
    draw = ImageDraw.Draw(grid)
    font = load_font(LABEL_FONT_SIZE)

    positions = [
        (col * (THUMB_W + PADDING) + PADDING, row * (THUMB_H + LABEL_H + PADDING) + PADDING)
        for row in range(rows)
        for col in range(cols)
    ]

    for idx, (img_path, label) in enumerate(zip(image_paths, labels)):
        x, y = positions[idx]

        # Label bar above the thumbnail
        label_rect = [x, y, x + THUMB_W, y + LABEL_H]
        draw.rectangle(label_rect, fill=LABEL_BG_COLOR)
        draw.text((x + 12, y + 8), label, fill=LABEL_TEXT_COLOR, font=font)

        # Thumbnail below label bar
        thumb_y = y + LABEL_H
        try:
            img = Image.open(img_path).convert("RGB")
            img = img.resize((THUMB_W, THUMB_H), Image.LANCZOS)
            grid.paste(img, (x, thumb_y))
        except Exception as e:
            print(f"  Warning: could not load {img_path}: {e}", file=sys.stderr)
            # Draw a placeholder
            draw.rectangle(
                [x, thumb_y, x + THUMB_W, thumb_y + THUMB_H], fill=(50, 50, 50)
            )
            draw.text(
                (x + THUMB_W // 2 - 30, thumb_y + THUMB_H // 2),
                f"[{label}]",
                fill=(180, 180, 180),
                font=font,
            )

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    grid.save(output_path, quality=95)
    print(f"  Saved comparison grid: {output_path}")


def main():
    parser = argparse.ArgumentParser(description="Combine 4 thumbnails into a 2×2 grid")
    parser.add_argument(
        "--inputs", nargs=4, required=True, metavar="IMG",
        help="Exactly 4 image paths (A B C D order)"
    )
    parser.add_argument(
        "--labels", nargs=4, default=["A", "B", "C", "D"], metavar="LABEL",
        help="Labels for each image (default: A B C D)"
    )
    parser.add_argument("--output", required=True, help="Output path for the grid image")
    args = parser.parse_args()

    combine(args.inputs, args.output, args.labels)


if __name__ == "__main__":
    main()
