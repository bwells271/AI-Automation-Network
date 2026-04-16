#!/usr/bin/env python3
from __future__ import annotations
"""
Generate a 3D logo manipulation sheet from a single logo PNG.

Renders the logo at four perspective angles using CSS 3D transforms via
Playwright — front-facing, left 35°, right 35°, and top-tilt 25°.

This gives image generation models a multi-angle spatial understanding of the
logo, not just flat copies on different backgrounds.

The sheet is saved as {logo_stem}_sheet.png alongside the original logo.

Usage:
    python tools/generate_logo_sheet.py path/to/logo.png

    # Regenerate even if sheet already exists:
    python tools/generate_logo_sheet.py path/to/logo.png --force
"""

import argparse
import base64
import sys
import textwrap
from pathlib import Path

from PIL import Image

# Sheet layout
CELL_SIZE = 480
GRID_COLS = 2
GRID_ROWS = 2

# Dark background matching the brand system
BG_COLOR = "#0D0D0D"
ACCENT_COLOR = "#D97706"

# (rotateY, rotateX, label)
VIEWS = [
    (0,   0,  "FRONT"),
    (-35, 0,  "LEFT 35°"),
    (35,  0,  "RIGHT 35°"),
    (0,   25, "TILT 25°"),
]


def _render_cell(logo_b64: str, rotate_y: int, rotate_x: int, label: str) -> bytes:
    """Render one 480×480 cell as PNG bytes via Playwright."""
    transform = f"perspective(700px) rotateY({rotate_y}deg) rotateX({rotate_x}deg)"

    html = textwrap.dedent(f"""\
        <!doctype html>
        <html>
        <head>
        <meta charset="utf-8">
        <style>
          * {{ margin: 0; padding: 0; box-sizing: border-box; }}
          html, body {{
            width: {CELL_SIZE}px;
            height: {CELL_SIZE}px;
            overflow: hidden;
            background: {BG_COLOR};
          }}
          .cell {{
            width: {CELL_SIZE}px;
            height: {CELL_SIZE}px;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            background: {BG_COLOR};
            position: relative;
          }}
          .logo-wrap {{
            display: flex;
            align-items: center;
            justify-content: center;
            width: {CELL_SIZE - 80}px;
            height: {CELL_SIZE - 100}px;
            transform-style: preserve-3d;
          }}
          .logo-wrap img {{
            max-width: {CELL_SIZE - 80}px;
            max-height: {CELL_SIZE - 100}px;
            object-fit: contain;
            transform: {transform};
            filter: drop-shadow(0 12px 32px rgba(0,0,0,0.7));
          }}
          .label {{
            position: absolute;
            bottom: 0;
            left: 0;
            right: 0;
            height: 40px;
            display: flex;
            align-items: center;
            justify-content: center;
            background: rgba(0,0,0,0.6);
            border-top: 1.5px solid rgba(255,255,255,0.08);
            font-family: 'JetBrains Mono', 'Fira Code', 'Courier New', monospace;
            font-size: 13px;
            font-weight: 600;
            letter-spacing: 0.12em;
            color: {ACCENT_COLOR};
            text-transform: uppercase;
          }}
        </style>
        </head>
        <body>
          <div class="cell">
            <div class="logo-wrap">
              <img src="data:image/png;base64,{logo_b64}" alt="logo" />
            </div>
            <div class="label">{label}</div>
          </div>
        </body>
        </html>
    """)

    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(
            viewport={"width": CELL_SIZE, "height": CELL_SIZE},
            device_scale_factor=2,
        )
        page = ctx.new_page()
        page.set_content(html, wait_until="domcontentloaded")
        png = page.screenshot(
            clip={"x": 0, "y": 0, "width": CELL_SIZE, "height": CELL_SIZE},
        )
        browser.close()
    return png


def generate_sheet(logo_path: Path, force: bool = False) -> Path:
    sheet_path = logo_path.parent / f"{logo_path.stem}_sheet.png"

    if sheet_path.exists() and not force:
        print(f"  Sheet already exists: {sheet_path.name}", file=sys.stderr)
        return sheet_path

    print(f"  Generating 3D logo sheet for: {logo_path.name}", file=sys.stderr)

    logo_b64 = base64.b64encode(logo_path.read_bytes()).decode()

    sheet_w = CELL_SIZE * GRID_COLS
    sheet_h = CELL_SIZE * GRID_ROWS
    sheet = Image.new("RGB", (sheet_w, sheet_h), (13, 13, 13))

    for i, (ry, rx, label) in enumerate(VIEWS):
        print(f"    Rendering view: {label}", file=sys.stderr)
        cell_png = _render_cell(logo_b64, ry, rx, label)

        from io import BytesIO
        cell_img = Image.open(BytesIO(cell_png)).convert("RGB")
        # device_scale_factor=2 means the screenshot is 2x — scale down
        if cell_img.size != (CELL_SIZE, CELL_SIZE):
            cell_img = cell_img.resize((CELL_SIZE, CELL_SIZE), Image.LANCZOS)

        col = i % GRID_COLS
        row = i // GRID_COLS
        sheet.paste(cell_img, (col * CELL_SIZE, row * CELL_SIZE))

    sheet.save(str(sheet_path), "PNG")
    print(f"  3D logo sheet saved: {sheet_path.name} ({sheet_w}×{sheet_h}px)", file=sys.stderr)
    return sheet_path


def main():
    parser = argparse.ArgumentParser(description="Generate a 3D logo manipulation sheet")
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
