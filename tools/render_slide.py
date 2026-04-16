#!/usr/bin/env python3
"""
Render a single Instagram carousel slide from a Jinja2 HTML template to PNG via Playwright.

Output is always 1080×1350 (Instagram 4:5 portrait).

Usage:
    python tools/render_slide.py \
        --template slide_hook \
        --data-json '{"headline": "The 5 biggest mistakes killing your ROI", ...}' \
        --brand-style brand_style_guide.md \
        --output workspace/.../slide_01.png

    # Or pass data via file:
    python tools/render_slide.py \
        --template slide_hook \
        --data-file slide_data.json \
        --output slide_01.png
"""

import argparse
import base64
import json
import mimetypes
import re
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = SKILL_DIR / "templates"

CANVAS_W = 1080
CANVAS_H = 1350


def path_to_data_uri(path_str: str) -> str:
    """Convert a local image file to a base64 data URI for inline HTML rendering."""
    p = Path(path_str)
    if not p.exists():
        return ""
    mime = mimetypes.guess_type(str(p))[0] or "image/png"
    b64 = base64.b64encode(p.read_bytes()).decode()
    return f"data:{mime};base64,{b64}"


def parse_brand_style(brand_style_md: str) -> dict:
    """Extract brand tokens (colors, fonts, handle) from the markdown guide."""
    tokens = {
        "primary": "#0F172A",
        "accent": "#F59E0B",
        "background": "#FFFFFF",
        "text": "#0F172A",
        "muted": "#64748B",
        "footer_text": "#0F172A",  # recomputed in render_html after bg is known
        "font_display": "'Inter', 'Helvetica Neue', sans-serif",
        "font_body": "'Inter', 'Helvetica Neue', sans-serif",
        "handle": "",
    }

    if not brand_style_md:
        return tokens

    # Find hex colors mapped to Primary / Accent / Background / Text labels
    color_labels = {
        "primary": "primary",
        "accent": "accent",
        "background": "background",
        "text": "text",
        "muted": "muted",
    }
    for line in brand_style_md.splitlines():
        lower = line.lower()
        hex_match = re.search(r"#[0-9a-fA-F]{3,8}", line)
        for label, key in color_labels.items():
            if label in lower and hex_match:
                tokens[key] = hex_match.group(0)
                break

        # Handle extraction — parse after the colon so the markdown label
        # "@handle" isn't mistaken for the actual value "@username"
        if "handle" in lower or lower.strip().startswith("- **handle"):
            after_colon = line.split(":", 1)[-1] if ":" in line else line
            handle_match = re.search(r"@[A-Za-z0-9_.]+", after_colon)
            if handle_match:
                tokens["handle"] = handle_match.group(0)

        # Font extraction — look for known font families
        if "font" in lower or "typography" in lower or "headline" in lower:
            font_match = re.search(r"'([A-Za-z ]+)'|\"([A-Za-z ]+)\"", line)
            if font_match:
                name = font_match.group(1) or font_match.group(2)
                if name and len(name) > 2:
                    tokens["font_display"] = f"'{name}', 'Inter', sans-serif"

    return tokens


def _is_light_color(hex_color: str) -> bool:
    """Return True if the hex color has high luminance (light background)."""
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) < 6:
        return False
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    # Perceived luminance — light if > 140 (out of 255)
    luminance = 0.299 * r + 0.587 * g + 0.114 * b
    return luminance > 140


def render_html(template_name: str, data: dict, brand_tokens: dict) -> str:
    import math as _math

    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html", "xml"]),
    )
    # Math filters for hub-spoke and radial diagram positioning
    env.filters["cos"] = lambda deg: round(_math.cos(_math.radians(float(deg))), 6)
    env.filters["sin"] = lambda deg: round(_math.sin(_math.radians(float(deg))), 6)
    # Add a template suffix if caller omitted it
    if not template_name.endswith(".html.j2"):
        template_name = f"{template_name}.html.j2"
    template = env.get_template(template_name)

    # Default swipe_cue to True for body slides
    if "swipe_cue" not in data:
        data["swipe_cue"] = data.get("role") == "body"

    # Detect light backgrounds so _base.html.j2 can apply the .light-bg overrides
    bg = brand_tokens.get("background", "#ffffff")
    light_bg = _is_light_color(bg)
    data["_light_bg"] = light_bg

    # Footer text must contrast against the background:
    # dark bg → white, light bg → use the brand text color (which is always dark)
    brand_tokens["footer_text"] = brand_tokens.get("text", "#0F172A") if light_bg else "#FFFFFF"

    # Convert any local image paths to base64 data URIs so Playwright can render them
    for field in ("background_image", "overlay_image", "content_image", "graphic_image",
                  "illustration_image", "brand_logo", "screenshot", "logo"):
        val = data.get(field)
        if val and not val.startswith("data:") and not val.startswith("http"):
            data[field] = path_to_data_uri(val)

    return template.render(
        data=data,
        brand=brand_tokens,
        canvas_w=CANVAS_W,
        canvas_h=CANVAS_H,
    )


def render_to_png(html: str, output_path: Path) -> None:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print(
            "  ERROR: playwright not installed. Run: pip install playwright && "
            "python -m playwright install chromium",
            file=sys.stderr,
        )
        sys.exit(1)

    output_path.parent.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--disable-spell-checking", "--disable-extensions"])
        context = browser.new_context(
            viewport={"width": CANVAS_W, "height": CANVAS_H},
            device_scale_factor=1,
        )
        page = context.new_page()
        page.set_content(html, wait_until="networkidle")
        page.screenshot(
            path=str(output_path),
            clip={"x": 0, "y": 0, "width": CANVAS_W, "height": CANVAS_H},
            omit_background=False,
        )
        browser.close()


def main():
    parser = argparse.ArgumentParser(description="Render one carousel slide to PNG")
    parser.add_argument("--template", required=True, help="Template name (e.g. slide_hook)")
    parser.add_argument("--data-json", help="Inline JSON string for slide data")
    parser.add_argument("--data-file", help="Path to JSON file with slide data")
    parser.add_argument("--brand-style", default="", help="Path to brand_style_guide.md")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    if args.data_json:
        data = json.loads(args.data_json)
    elif args.data_file:
        data = json.loads(Path(args.data_file).read_text())
    else:
        print("  ERROR: must pass --data-json or --data-file", file=sys.stderr)
        sys.exit(1)

    brand_md = ""
    if args.brand_style and Path(args.brand_style).exists():
        brand_md = Path(args.brand_style).read_text()
    brand_tokens = parse_brand_style(brand_md)

    html = render_html(args.template, data, brand_tokens)
    out_path = Path(args.output)
    render_to_png(html, out_path)
    print(f"  Saved slide: {out_path}", file=sys.stderr)
    print(str(out_path))


if __name__ == "__main__":
    main()
