#!/usr/bin/env python3
"""
Auto-generate visual assets for carousels using Gemini Imagen 3.

Produces background images and character art so carousels look great
even without user-supplied photos. Assets are cached in assets/generated/
and reused across sessions.

Usage:
    python tools/generate_asset.py background \
        --niche "Claude Code tips" \
        --output assets/generated/bg_claude_code.png

    python tools/generate_asset.py character \
        --style "pixel art crab, Claude AI mascot, cute" \
        --output assets/generated/mascot.png
"""
import argparse
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

SKILL_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = SKILL_DIR / "assets" / "generated"

# Niche-aware background prompts — photographic, no people
# Dark prompts for dev/tech niches; warm/bright prompts for wellness/coaching/food
BACKGROUND_PROMPTS = {
    # ── Dev / Tech (dark, cinematic) ────────────────────────────────────────
    "claude code": (
        "dark cinematic developer workspace, dual ultrawide monitors glowing with amber "
        "terminal code, mechanical keyboard in foreground, bokeh depth of field, "
        "moody ambient lighting, professional photography, no people, ultra detailed"
    ),
    "coding": (
        "dark home office setup, glowing monitors with code, low key warm lighting, "
        "cinematic depth of field, professional photography, no people"
    ),
    "tech": (
        "dark sleek workspace, monitors and tech gear, dramatic side lighting, "
        "bokeh background, cinematic shot, no people, photorealistic"
    ),
    "software": (
        "dark minimalist developer desk, glowing monitor with code editor, mechanical "
        "keyboard, low-key moody lighting, bokeh, professional photography, no people"
    ),
    # ── Business / Coaching / Solopreneur (clean, bright, aspirational) ────
    "business": (
        "bright minimalist modern home office, clean white desk with laptop and coffee, "
        "large window with soft natural daylight, indoor plants, aspirational lifestyle, "
        "professional photography, no people, airy aesthetic"
    ),
    "coach": (
        "bright modern workspace, clean marble desk surface, open notebook and pen, "
        "fresh flowers, warm soft daylight streaming in, lifestyle photography, "
        "editorial feel, no people"
    ),
    "solopreneur": (
        "clean bright minimal desk setup, laptop on white surface, morning coffee, "
        "natural light from window, indoor plants in background, bokeh, "
        "lifestyle photography, no people, aspirational entrepreneur aesthetic"
    ),
    "freelancer": (
        "modern coffee shop or home office, light wood table, laptop and notebook, "
        "warm morning light, soft bokeh background, editorial lifestyle photography, "
        "no people, clean and aspirational"
    ),
    # ── Wellness / Nutrition / Food (warm, natural, organic) ────────────────
    "nutrition": (
        "warm natural light flat lay, fresh colorful vegetables, grains and protein "
        "foods on wooden cutting board, overhead shot, food photography, artisan "
        "styling, warm tones, no people"
    ),
    "food": (
        "warm overhead flat lay of fresh natural ingredients, wooden surface, "
        "soft morning light, food styling, earthy tones, editorial photography, no people"
    ),
    "wellness": (
        "warm minimal wellness scene, natural materials, plants and herbal elements "
        "on light stone surface, soft diffused light, clean aesthetic, no people"
    ),
    "fitness": (
        "bright gym or home workout space, natural light, equipment on light wood "
        "floor, clean minimal aesthetic, sports photography, no people"
    ),
    "health": (
        "warm natural light flat lay, fresh ingredients and health foods on marble "
        "surface, minimal styling, clean editorial photography, no people"
    ),
    "protein": (
        "warm food photography flat lay, assorted natural protein foods on rustic "
        "wooden surface, soft natural lighting, food styling, earthy tones, no people"
    ),
    # ── Finance / Money / Investing (dark, authoritative) ────────────────────
    "finance": (
        "dark sleek financial workspace, trading screens with charts, low key "
        "ambient lighting, bokeh, cinematic professional photography, no people"
    ),
    "money": (
        "dark minimal premium office, city view at dusk, clean lines, dramatic "
        "lighting, luxury aesthetic, professional photography, no people"
    ),
    # ── Default fallback ─────────────────────────────────────────────────────
    "default": (
        "dark cinematic home office, monitors with code, warm amber accent lighting, "
        "bokeh, dramatic shadows, professional photography, no people"
    ),
}


def get_background_prompt(niche: str) -> str:
    niche_lower = niche.lower()
    for key, prompt in BACKGROUND_PROMPTS.items():
        if key in niche_lower:
            return prompt
    return BACKGROUND_PROMPTS["default"]


def cache_key(text: str) -> str:
    return hashlib.md5(text.encode()).hexdigest()[:12]


def generate_background(niche: str, output: Path) -> Path:
    """Generate a dark workspace background using Gemini Imagen 3."""
    gemini_api_key = os.environ.get("GEMINI_API_KEY")
    if not gemini_api_key:
        print("  ERROR: GEMINI_API_KEY not set in .env", file=sys.stderr)
        sys.exit(1)

    prompt = get_background_prompt(niche)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    # Check cache first
    cache_file = ASSETS_DIR / f"bg_{cache_key(prompt)}.png"
    if cache_file.exists():
        print(f"  Using cached background: {cache_file.name}", file=sys.stderr)
        if output.resolve() != cache_file.resolve():
            shutil.copy(cache_file, output)
        return output

    print(f"  Generating background image for niche: '{niche}'", file=sys.stderr)

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=gemini_api_key)

        # Use Imagen 4 directly — the flash image endpoint is deprecated/unavailable
        response = client.models.generate_images(
            model="imagen-4.0-generate-001",
            prompt=prompt,
            config=types.GenerateImagesConfig(
                number_of_images=1,
                aspect_ratio="3:4",
            ),
        )
        image_bytes = response.generated_images[0].image.image_bytes
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(image_bytes)
        cache_file.write_bytes(image_bytes)
        print(f"  Saved background: {output}", file=sys.stderr)
        return output

    except Exception as e:
        print(f"  WARNING: Image generation failed ({e}), falling back to gradient.", file=sys.stderr)
        return _gradient_fallback(output)


def _gradient_fallback(output: Path) -> Path:
    """Render a dramatic CSS gradient background via Playwright when Imagen is unavailable."""
    html = """<!doctype html><html><head><style>
    * { margin: 0; padding: 0; }
    html, body { width: 1080px; height: 1350px; overflow: hidden; }
    body {
      background:
        radial-gradient(ellipse at 18% 22%, rgba(217,119,6,0.55) 0%, transparent 38%),
        radial-gradient(ellipse at 82% 12%, rgba(180,60,0,0.35) 0%, transparent 32%),
        radial-gradient(ellipse at 50% 75%, rgba(217,119,6,0.22) 0%, transparent 42%),
        radial-gradient(ellipse at 90% 90%, rgba(120,40,0,0.28) 0%, transparent 35%),
        linear-gradient(165deg, #1a0f02 0%, #0d0d0d 40%, #080808 70%, #0f0a02 100%);
    }
    /* Perspective grid floor — gives depth */
    .grid {
      position: absolute; inset: 0;
      background-image:
        linear-gradient(rgba(255,255,255,0.055) 1px, transparent 1px),
        linear-gradient(90deg, rgba(255,255,255,0.055) 1px, transparent 1px);
      background-size: 108px 108px;
      mask-image: linear-gradient(to bottom, transparent 0%, rgba(0,0,0,0.6) 40%, rgba(0,0,0,1) 100%);
      -webkit-mask-image: linear-gradient(to bottom, transparent 0%, rgba(0,0,0,0.6) 40%, rgba(0,0,0,1) 100%);
    }
    /* Bright accent streak — top left energy source */
    .streak {
      position: absolute;
      top: -120px; left: -80px;
      width: 640px; height: 640px;
      border-radius: 50%;
      background: radial-gradient(circle, rgba(217,119,6,0.42) 0%, transparent 65%);
      filter: blur(40px);
    }
    /* Soft vignette to darken edges */
    .vignette {
      position: absolute; inset: 0;
      background: radial-gradient(ellipse at 50% 40%, transparent 30%, rgba(0,0,0,0.65) 100%);
    }
    </style></head><body>
    <div class="streak"></div>
    <div class="grid"></div>
    <div class="vignette"></div>
    </body></html>"""

    try:
        from playwright.sync_api import sync_playwright
        output.parent.mkdir(parents=True, exist_ok=True)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            ctx = browser.new_context(viewport={"width": 1080, "height": 1350})
            page = ctx.new_page()
            page.set_content(html, wait_until="domcontentloaded")
            page.screenshot(path=str(output), clip={"x": 0, "y": 0, "width": 1080, "height": 1350})
            browser.close()
        print(f"  Saved gradient fallback: {output}", file=sys.stderr)
    except Exception as e:
        print(f"  WARNING: gradient fallback failed: {e}", file=sys.stderr)

    return output


def generate_character(style: str, output: Path) -> Path:
    """Generate a character or mascot PNG using Gemini Imagen 3."""
    gemini_api_key = os.environ.get("GEMINI_API_KEY")
    if not gemini_api_key:
        print("  ERROR: GEMINI_API_KEY not set in .env", file=sys.stderr)
        sys.exit(1)

    prompt = (
        f"{style}, white background, isolated character, "
        "high detail, clean crisp edges, digital art style"
    )

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    cache_file = ASSETS_DIR / f"char_{cache_key(prompt)}.png"

    if cache_file.exists():
        print(f"  Using cached character: {cache_file.name}", file=sys.stderr)
        if output.resolve() != cache_file.resolve():
            shutil.copy(cache_file, output)
        return output

    print(f"  Generating character: {style[:60]}...", file=sys.stderr)

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=gemini_api_key)
        response = client.models.generate_images(
            model="imagen-4.0-generate-001",
            prompt=prompt,
            config=types.GenerateImagesConfig(number_of_images=1),
        )
        image_bytes = response.generated_images[0].image.image_bytes
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(image_bytes)
        cache_file.write_bytes(image_bytes)
        print(f"  Saved character: {output}", file=sys.stderr)
        return output

    except Exception as e:
        print(f"  WARNING: Character generation failed: {e}", file=sys.stderr)
        return None


def generate_content_image(prompt: str, output: Path, aspect_ratio: str = "3:4"):
    """
    Generate a slide content image from a free-form prompt via Imagen 4.
    Used for body slides that need a real photo instead of (or alongside) bullet cards.
    Results are NOT cached by default since prompts are slide-specific.
    """
    gemini_api_key = os.environ.get("GEMINI_API_KEY")
    if not gemini_api_key:
        print("  ERROR: GEMINI_API_KEY not set in .env", file=sys.stderr)
        return None

    # Check cache keyed on prompt hash
    cache_file = ASSETS_DIR / f"content_{cache_key(prompt)}.png"
    if cache_file.exists():
        print(f"  Using cached content image: {cache_file.name}", file=sys.stderr)
        if output.resolve() != cache_file.resolve():
            shutil.copy(cache_file, output)
        return output

    print(f"  Generating content image: {prompt[:80]}...", file=sys.stderr)

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=gemini_api_key)
        response = client.models.generate_images(
            model="imagen-4.0-generate-001",
            prompt=prompt,
            config=types.GenerateImagesConfig(
                number_of_images=1,
                aspect_ratio=aspect_ratio,
            ),
        )
        image_bytes = response.generated_images[0].image.image_bytes
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(image_bytes)
        cache_file.write_bytes(image_bytes)
        print(f"  Saved content image: {output}", file=sys.stderr)
        return output

    except Exception as e:
        print(f"  WARNING: Content image generation failed: {e}", file=sys.stderr)
        return None


GRAPHIC_SYSTEM_PROMPT = """\
You are a senior infographic designer producing clean, editorial-quality HTML/SVG data visualizations for Instagram carousels. Your output will be screenshotted at {w}×{h}px and placed inside a slide, so visual precision matters.

OUTPUT: A single self-contained HTML file. Raw HTML only — no markdown fences, no explanation.

HARD REQUIREMENTS:
- Canvas: exactly {w}px × {h}px. Set on both <html> and <body>: width:{w}px; height:{h}px; overflow:hidden; margin:0; padding:0.
- Background: {bg}
- Accent color: {accent}  ← use for bars, highlighted elements, key numbers, active states
- Text color: {text}
- Muted color: {muted}  ← use for labels, axes, secondary text
- Font: font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif
- NO external resources. No CDN, no images, no scripts. Pure HTML + CSS + inline SVG only.
- NO JavaScript.
- Padding: 28px on all sides — never let content touch the edge.
- Minimum readable text: 15px. Labels on charts: at least 13px.

DESIGN PRINCIPLES (these determine quality):
1. Use SVG for ALL charts — not div-based bars. SVG produces crisp, correctly-proportioned graphics.
2. Every chart needs a clear title at the top (18-22px, font-weight:700, color:{text}).
3. Data labels go ON or next to bars/slices — not in a separate legend box.
4. Use {accent} for the primary/highlighted data series. Use color-mix(in srgb, {text} 25%, transparent) for secondary bars.
5. Leave breathing room — generous spacing between chart elements.
6. Round all bar corners: rx="4" ry="4" on SVG <rect> elements.
7. For bar charts: horizontal orientation when labels are long (>8 chars). Vertical when labels are short.
8. For line/area charts: use smooth cubic bezier curves, not straight segments.
9. Axis lines: 1px, muted color, opacity 0.3. No heavy borders.
10. The graphic should feel designed, not generated — consistent spacing, aligned elements, deliberate hierarchy.

CHART TYPE PATTERNS:
- Bar chart: SVG <rect> for bars, <text> for labels + values. Include value labels at bar end.
- Donut chart: SVG <circle> stroke-dasharray for ring segments. Large percentage in center.
- Timeline: SVG horizontal line with circles at events. Event labels above/below alternating.
- Comparison table: Two columns in HTML. Header row with accent bg. Alternating row tints.
- Stat grid: 2-4 large numbers in CSS grid. Each: giant number in accent color + label below.
- Process steps: Numbered circles (accent fill) connected by lines. Step label + brief description.
- Funnel: SVG trapezoids or CSS clip-path. Widest at top, narrowest at bottom. Labels centered.
"""

ILLUSTRATION_PROMPTS = {
    # Finance / business
    "finance": (
        "3D style digital illustration of a confident person in business casual clothes "
        "standing beside oversized gold coins and upward arrow chart, clean white background, "
        "flat vector-adjacent 3D style, bright colors, no text, centered composition"
    ),
    "money": (
        "3D style illustration of hands holding gold coins with small plant growing from them, "
        "wealth growth concept, clean white background, minimal 3D render style, no text"
    ),
    "business": (
        "3D style illustration of a small business figure at a laptop with upward trending graph, "
        "clean white background, modern flat 3D render, bright minimal style, no text"
    ),
    "pricing": (
        "3D style illustration of a balanced scale with dollar signs on each side, "
        "pricing comparison concept, clean white background, flat 3D render style, no text, centered"
    ),
    # Coaching / solopreneur
    "coach": (
        "3D style illustration of a person standing confidently at a whiteboard with lightbulb, "
        "coaching concept, clean white background, modern flat 3D style, bright colors, no text"
    ),
    "productivity": (
        "3D style illustration of a person organizing tasks on floating cards and checkboxes, "
        "productivity concept, clean white background, flat 3D render, bright minimal, no text"
    ),
    "goal": (
        "3D style illustration of a person celebrating reaching the top of a mountain with flag, "
        "achievement concept, clean white background, flat 3D render style, no text"
    ),
    # Wellness / health
    "wellness": (
        "3D style illustration of a calm person meditating surrounded by glowing leaves and plants, "
        "wellness concept, clean white background, soft pastel 3D render, no text"
    ),
    "fitness": (
        "3D style illustration of a strong figure lifting a dumbbell with energy lines, "
        "fitness motivation concept, clean white background, flat 3D render, bold colors, no text"
    ),
    "nutrition": (
        "3D style illustration of colorful fruits and vegetables arranged beautifully, "
        "healthy eating concept, clean white background, flat 3D render style, no text"
    ),
    # Tech / AI
    "ai": (
        "3D style illustration of a glowing brain or neural network with connection nodes, "
        "AI concept, clean white or very dark background, futuristic flat 3D style, no text"
    ),
    "automation": (
        "3D style illustration of gears, robot arm, and flowing arrows showing a workflow, "
        "automation concept, clean white background, flat 3D render, no text"
    ),
    # Default
    "default": (
        "3D style concept illustration representing growth and progress, person with upward arrow, "
        "clean white background, modern flat 3D render style, bright minimal colors, no text, centered"
    ),
}


def get_illustration_prompt(concept: str) -> str:
    concept_lower = concept.lower()
    for key, prompt in ILLUSTRATION_PROMPTS.items():
        if key in concept_lower:
            return prompt
    return ILLUSTRATION_PROMPTS["default"]


def generate_illustration(concept: str, output: Path) -> Path:
    """
    Generate a 3D-style concept illustration via Imagen 4.
    These go in the lower portion of body slides — a centered character or object
    that visually anchors the slide's idea (like the price-scales figure in Tech Ex 2).

    Args:
        concept: A brief description of the concept, e.g. "pricing strategy",
                 "fitness motivation", "AI automation". The function picks the
                 best matching prompt automatically, or falls back to a generic one.
        output:  Path to save the PNG.
    """
    gemini_api_key = os.environ.get("GEMINI_API_KEY")
    if not gemini_api_key:
        print("  ERROR: GEMINI_API_KEY not set in .env", file=sys.stderr)
        return None

    prompt = get_illustration_prompt(concept)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    cache_file = ASSETS_DIR / f"illus_{cache_key(prompt)}.png"
    if cache_file.exists():
        print(f"  Using cached illustration: {cache_file.name}", file=sys.stderr)
        if output.resolve() != cache_file.resolve():
            shutil.copy(cache_file, output)
        return output

    print(f"  Generating illustration for concept: '{concept}'", file=sys.stderr)

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=gemini_api_key)
        response = client.models.generate_images(
            model="imagen-4.0-generate-001",
            prompt=prompt,
            config=types.GenerateImagesConfig(
                number_of_images=1,
                aspect_ratio="1:1",
            ),
        )
        image_bytes = response.generated_images[0].image.image_bytes
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(image_bytes)
        cache_file.write_bytes(image_bytes)
        print(f"  Saved illustration: {output}", file=sys.stderr)
        return output

    except Exception as e:
        print(f"  WARNING: Illustration generation failed: {e}", file=sys.stderr)
        return None


def generate_graphic(
    prompt: str,
    output: Path,
    brand: dict = None,
    width: int = 860,
    height: int = 460,
):
    """
    Use Gemini Flash to write a clean HTML/SVG infographic, then render it to PNG
    via Playwright. Better than Imagen for charts, timelines, comparisons, and
    diagrams — produces crisp, brand-colored graphics that sit inside slides
    rather than filling them full-bleed.

    Args:
        prompt: Description of the graphic to generate. Be specific:
                type + content + any key data points.
                E.g. "bar chart: 3 bars comparing focus (85%), energy (72%), mood (68%)
                      during 16:8 IF vs baseline. Title: 'IF vs Standard Diet'"
        brand:  Dict with keys bg, accent, text, muted (hex strings).
        width:  Render width in px (default 860 — fits inside 1080px slide with padding).
        height: Render height in px (default 460 — roughly 1/3 of slide height).
    """
    gemini_api_key = os.environ.get("GEMINI_API_KEY")
    if not gemini_api_key:
        print("  ERROR: GEMINI_API_KEY not set in .env", file=sys.stderr)
        return None

    # Cache by prompt + dimensions
    cache_key_str = f"{prompt}|{width}|{height}|{json.dumps(brand or {})}"
    cache_file = ASSETS_DIR / f"graphic_{cache_key(cache_key_str)}.png"
    if cache_file.exists():
        print(f"  Using cached graphic: {cache_file.name}", file=sys.stderr)
        if output.resolve() != cache_file.resolve():
            shutil.copy(cache_file, output)
        return output

    brand = brand or {}
    system = GRAPHIC_SYSTEM_PROMPT.format(
        w=width, h=height,
        bg=brand.get("bg", "#F5EEE2"),
        accent=brand.get("accent", "#C2410C"),
        text=brand.get("text", "#1A1715"),
        muted=brand.get("muted", "#6B6B6B"),
    )

    print(f"  Generating graphic: {prompt[:80]}...", file=sys.stderr)

    try:
        from google import genai

        client = genai.Client(api_key=gemini_api_key)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=f"{system}\n\nGraphic to create:\n{prompt}",
        )
        html = (response.text or "").strip()

        # Strip any accidental markdown fences
        if html.startswith("```"):
            html = html.strip("`")
            if html.lower().startswith("html"):
                html = html[4:]
            html = html.strip()

        # Render to PNG via Playwright
        from playwright.sync_api import sync_playwright
        output.parent.mkdir(parents=True, exist_ok=True)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": width, "height": height})
            page.set_content(html, wait_until="networkidle")
            page.screenshot(
                path=str(output),
                clip={"x": 0, "y": 0, "width": width, "height": height},
            )
            browser.close()

        cache_file.write_bytes(output.read_bytes())
        print(f"  Saved graphic: {output}", file=sys.stderr)
        return output

    except Exception as e:
        print(f"  WARNING: Graphic generation failed: {e}", file=sys.stderr)
        return None


def main():
    parser = argparse.ArgumentParser(description="Generate visual assets via Gemini Imagen")
    subparsers = parser.add_subparsers(dest="command", required=True)

    bg = subparsers.add_parser("background", help="Generate a niche-specific background image")
    bg.add_argument("--niche", default="tech", help="Niche keyword for prompt selection")
    bg.add_argument("--output", required=True, help="Output PNG path")

    char = subparsers.add_parser("character", help="Generate a character/mascot PNG")
    char.add_argument("--style", required=True, help="Style description for the character")
    char.add_argument("--output", required=True, help="Output PNG path")

    content = subparsers.add_parser("content", help="Generate a slide body content image from a free-form prompt")
    content.add_argument("--prompt", required=True, help="Image generation prompt")
    content.add_argument("--output", required=True, help="Output PNG path")
    content.add_argument("--aspect-ratio", default="3:4", help="Aspect ratio (default 3:4)")

    illus = subparsers.add_parser("illustration", help="Generate a 3D-style concept illustration via Imagen 4")
    illus.add_argument("--concept", required=True, help="Concept keyword, e.g. 'pricing strategy', 'AI automation'")
    illus.add_argument("--output", required=True, help="Output PNG path")

    graphic = subparsers.add_parser("graphic", help="Generate a chart/diagram/infographic via Gemini Flash + Playwright")
    graphic.add_argument("--prompt", required=True, help="Description of the graphic (type + data + context)")
    graphic.add_argument("--output", required=True, help="Output PNG path")
    graphic.add_argument("--width", type=int, default=860, help="Canvas width in px (default 860)")
    graphic.add_argument("--height", type=int, default=460, help="Canvas height in px (default 460)")
    graphic.add_argument("--brand-bg", default="#F5EEE2")
    graphic.add_argument("--brand-accent", default="#C2410C")
    graphic.add_argument("--brand-text", default="#1A1715")
    graphic.add_argument("--brand-muted", default="#6B6B6B")

    args = parser.parse_args()

    if args.command == "background":
        result = generate_background(args.niche, Path(args.output))
        if result and result.exists():
            print(str(result))
    elif args.command == "character":
        result = generate_character(args.style, Path(args.output))
        if result and result.exists():
            print(str(result))
    elif args.command == "content":
        result = generate_content_image(args.prompt, Path(args.output), args.aspect_ratio)
        if result and result.exists():
            print(str(result))
    elif args.command == "illustration":
        result = generate_illustration(args.concept, Path(args.output))
        if result and result.exists():
            print(str(result))
    elif args.command == "graphic":
        brand = {"bg": args.brand_bg, "accent": args.brand_accent,
                 "text": args.brand_text, "muted": args.brand_muted}
        result = generate_graphic(args.prompt, Path(args.output),
                                  brand=brand, width=args.width, height=args.height)
        if result and result.exists():
            print(str(result))


if __name__ == "__main__":
    main()
