#!/usr/bin/env python3
"""
Orchestrate rendering of a full Instagram carousel from a copy JSON.

Takes the slide copy JSON written by write_carousel_copy.py, renders each slide
to a 1080×1350 PNG via render_slide.py, and (optionally) rebuilds the preview
grid.

Usage:
    python tools/generate_carousel.py \
        --copy workspace/YYYY-MM-DD/<slug>/batch-1/copy.json \
        --brand-style brand_style_guide.md \
        --output workspace/YYYY-MM-DD/<slug>/batch-1/

    # Re-render only one slide (used when user says "redo slide 4"):
    python tools/generate_carousel.py \
        --copy batch-1/copy.json \
        --brand-style brand_style_guide.md \
        --only-slide 4 \
        --output batch-2/
"""

import argparse
import concurrent.futures
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from render_slide import parse_brand_style, render_html, render_to_png

SKILL_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = SKILL_DIR / "assets"


def auto_inject_assets(slides: list, niche: str = "") -> list:
    """
    For the hook slide: inject a niche-appropriate background image.
    Generates a fresh background per niche slug so carousels across different
    niches always get visually distinct backgrounds.

    Overlay images come exclusively from the niche-filtered asset catalog
    (written by catalog_assets.py → assigned by write_carousel_copy.py).
    No overlays are auto-injected here — that keeps this step brand-agnostic.
    """
    for i, slide in enumerate(slides):
        # Only the hook slide gets a background; all other roles are untouched
        if slide.get("role") != "hook":
            continue

        slide = dict(slide)

        # ── Background ──────────────────────────────────────────────────────
        if not slide.get("background_image"):
            niche_slug = (niche or "general").replace(" ", "_").lower()[:24]
            # Use a niche-specific cache file so niches never share backgrounds
            gen_path = ASSETS_DIR / "generated" / f"bg_{niche_slug}.png"
            bg = None

            if gen_path.exists() and gen_path.stat().st_size > 50_000:
                bg = gen_path  # warm cache hit for this exact niche
                print(f"  Using cached background: {bg.name}", file=sys.stderr)
            else:
                try:
                    gen_script = SKILL_DIR / "tools" / "generate_asset.py"
                    subprocess.run(
                        ["python3", str(gen_script), "background",
                         "--niche", niche or "general",
                         "--output", str(gen_path)],
                        timeout=120,
                        check=False,
                    )
                    if gen_path.exists():
                        bg = gen_path
                except Exception as e:
                    print(f"  WARNING: background generation failed: {e}", file=sys.stderr)

            if bg and bg.exists():
                slide["background_image"] = str(bg)
                print(f"  Auto-injected background: {bg.name}", file=sys.stderr)

        slides[i] = slide

    return slides


def render_one(slide: dict, brand_tokens: dict, output_dir: Path, handle: str) -> Path:
    data = dict(slide)
    # Propagate handle onto every slide for the template header
    if handle and not data.get("handle"):
        data["handle"] = handle

    template = slide.get("template", "slide_body")
    slide_num = slide.get("slide_num", 0)
    out_path = output_dir / f"slide_{slide_num:02d}.png"

    html = render_html(template, data, brand_tokens)
    render_to_png(html, out_path)

    # Dump the rendered HTML for debug
    debug_dir = output_dir / "prompts"
    debug_dir.mkdir(parents=True, exist_ok=True)
    (debug_dir / f"slide_{slide_num:02d}.html").write_text(html)

    return out_path


def main():
    parser = argparse.ArgumentParser(description="Generate full carousel from copy JSON")
    parser.add_argument("--copy", required=True, help="Path to copy.json")
    parser.add_argument("--brand-style", default="", help="Path to brand_style_guide.md")
    parser.add_argument("--output", required=True, help="Output directory for slide PNGs")
    parser.add_argument(
        "--only-slide",
        type=int,
        default=None,
        help="Only render this slide number (1-indexed). Used for iteration.",
    )
    parser.add_argument(
        "--parallel",
        type=int,
        default=4,
        help="Max parallel Playwright renders (default 4)",
    )
    parser.add_argument(
        "--niche",
        default="",
        help="Niche keyword for auto background generation (e.g. 'Claude Code')",
    )
    parser.add_argument(
        "--no-auto-assets",
        action="store_true",
        help="Skip auto background/character injection on the hook slide",
    )
    args = parser.parse_args()

    copy_data = json.loads(Path(args.copy).read_text())
    slides = copy_data.get("slides", [])
    handle = copy_data.get("handle", "")
    niche = args.niche or copy_data.get("niche", "")

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Parse brand style early — needed for graphic color injection
    brand_md = ""
    if args.brand_style and Path(args.brand_style).exists():
        brand_md = Path(args.brand_style).read_text()

    # Auto-inject background + character overlay on hook slide
    if not args.no_auto_assets:
        slides = auto_inject_assets(slides, niche=niche)

    # Generate content images and graphics for body slides
    for i, slide in enumerate(slides):
        slide_num = slide.get("slide_num", i + 1)
        gen_script = SKILL_DIR / "tools" / "generate_asset.py"

        # Photo (Imagen 4)
        if slide.get("content_image_prompt") and not slide.get("content_image"):
            prompt = slide["content_image_prompt"]
            slug = hashlib.md5(prompt.encode()).hexdigest()[:10]
            img_path = output_dir / f"content_{slug}.png"
            try:
                subprocess.run(
                    ["python3", str(gen_script), "content",
                     "--prompt", prompt, "--output", str(img_path)],
                    timeout=120, check=False,
                )
                if img_path.exists():
                    slide = dict(slide)
                    slide["content_image"] = str(img_path)
                    slides[i] = slide
                    print(f"  Content image generated for slide {slide_num}", file=sys.stderr)
            except Exception as e:
                print(f"  WARNING: content image failed for slide {slide_num}: {e}", file=sys.stderr)

        # Illustration (Imagen 4 — 3D concept illustration for lower half of body slides)
        if slide.get("illustration_prompt") and not slide.get("illustration_image"):
            concept = slide["illustration_prompt"]
            slug = hashlib.md5(concept.encode()).hexdigest()[:10]
            img_path = ASSETS_DIR / "generated" / f"illus_{slug}.png"
            try:
                subprocess.run(
                    ["python3", str(gen_script), "illustration",
                     "--concept", concept, "--output", str(img_path)],
                    timeout=120, check=False,
                )
                if img_path.exists():
                    slide = dict(slide)
                    slide["illustration_image"] = str(img_path)
                    slides[i] = slide
                    print(f"  Illustration generated for slide {slide_num}", file=sys.stderr)
            except Exception as e:
                print(f"  WARNING: illustration failed for slide {slide_num}: {e}", file=sys.stderr)

        # Graphic/diagram (Gemini Flash → Playwright)
        elif slide.get("graphic_prompt") and not slide.get("graphic_image"):
            prompt = slide["graphic_prompt"]
            slug = hashlib.md5(prompt.encode()).hexdigest()[:10]
            img_path = output_dir / f"graphic_{slug}.png"
            # Parse brand colors from brand_md if available
            bt = parse_brand_style(brand_md) if brand_md else {}
            try:
                subprocess.run(
                    ["python3", str(gen_script), "graphic",
                     "--prompt", prompt,
                     "--output", str(img_path),
                     "--brand-bg",    bt.get("background", "#F5EEE2"),
                     "--brand-accent", bt.get("accent",    "#C2410C"),
                     "--brand-text",  bt.get("text",       "#1A1715"),
                     "--brand-muted", bt.get("muted",      "#9B8E83"),
                     ],
                    timeout=120, check=False,
                )
                if img_path.exists():
                    slide = dict(slide)
                    slide["graphic_image"] = str(img_path)
                    slides[i] = slide
                    print(f"  Graphic generated for slide {slide_num}", file=sys.stderr)
            except Exception as e:
                print(f"  WARNING: graphic failed for slide {slide_num}: {e}", file=sys.stderr)

    if args.only_slide is not None:
        slides = [s for s in slides if s.get("slide_num") == args.only_slide]
        if not slides:
            print(f"  ERROR: slide {args.only_slide} not found in copy JSON", file=sys.stderr)
            sys.exit(1)

    brand_tokens = parse_brand_style(brand_md)

    PLACEHOLDER_HANDLES = {"@your_handle", "@handle", "@username", "@yourusername"}
    resolved_handle = (handle or brand_tokens.get("handle") or "").strip()
    if resolved_handle.lower() in {h.lower() for h in PLACEHOLDER_HANDLES}:
        print(
            f"  ERROR: placeholder handle '{resolved_handle}' detected. "
            "Edit brand_style_guide.md to set the real @handle, or remove the handle value "
            "entirely to render without a handle badge. Refusing to render a placeholder.",
            file=sys.stderr,
        )
        sys.exit(2)

    print(f"  Rendering {len(slides)} slide(s) with {args.parallel} workers...", file=sys.stderr)

    rendered: list[Path] = []
    errors: list[str] = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.parallel) as pool:
        futures = {
            pool.submit(render_one, slide, brand_tokens, output_dir, handle): slide
            for slide in slides
        }
        for future in concurrent.futures.as_completed(futures):
            slide = futures[future]
            try:
                path = future.result()
                rendered.append(path)
                print(f"    ✓ slide_{slide.get('slide_num', 0):02d} -> {path.name}", file=sys.stderr)
            except Exception as e:
                msg = f"slide_{slide.get('slide_num', 0):02d}: {e}"
                errors.append(msg)
                print(f"    ✗ {msg}", file=sys.stderr)

    if errors:
        print(f"\n  {len(errors)} slide(s) failed:", file=sys.stderr)
        for err in errors:
            print(f"    - {err}", file=sys.stderr)
        sys.exit(1)

    print(f"\n  Rendered {len(rendered)} slides to {output_dir}", file=sys.stderr)
    for p in sorted(rendered):
        print(str(p))

    # ── Hook variants ──────────────────────────────────────────────────────────
    # Always generate alternative hook slides so the creator can choose the best
    # first-impression. Variants are saved alongside the main slides.
    if not args.only_slide or args.only_slide == 1:
        hook_slides_orig = [s for s in slides if s.get("role") == "hook"]
        if hook_slides_orig:
            hook = hook_slides_orig[0]
            variants_rendered = []

            # Variant A: Clean type-only — no background image, overlay asset retained.
            # Shows the pure brand palette and typography. Often more editorial.
            clean = dict(hook)
            clean.pop("background_image", None)
            clean_path = output_dir / "hook_clean.png"
            try:
                html = render_html(clean.get("template", "slide_hook"), clean, brand_tokens)
                render_to_png(html, clean_path)
                variants_rendered.append(("Clean / Type", clean_path))
                print(f"  Hook variant (clean type): hook_clean.png", file=sys.stderr)
            except Exception as e:
                print(f"  WARNING: clean hook variant failed: {e}", file=sys.stderr)

            # Variant B: Gradient fallback — dramatic CSS gradient, overlay asset retained.
            # Looks like a designed brand graphic rather than a photo.
            grad = dict(hook)
            grad.pop("background_image", None)
            # Inject a CSS gradient via a data URI so _base.html.j2 renders has-bg
            # with an accent gradient instead of a photo
            accent = brand_tokens.get("accent", "#D97706")
            primary = brand_tokens.get("primary", "#1A1A1A")
            bg = brand_tokens.get("background", "#0D0D0D")
            grad_svg = (
                f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1350">'
                f'<defs>'
                f'<linearGradient id="g" x1="0%" y1="0%" x2="100%" y2="100%">'
                f'<stop offset="0%" style="stop-color:{accent};stop-opacity:0.9"/>'
                f'<stop offset="55%" style="stop-color:{primary};stop-opacity:1"/>'
                f'<stop offset="100%" style="stop-color:{bg};stop-opacity:1"/>'
                f'</linearGradient></defs>'
                f'<rect width="1080" height="1350" fill="url(#g)"/>'
                f'</svg>'
            )
            import base64 as _b64
            grad_uri = "data:image/svg+xml;base64," + _b64.b64encode(grad_svg.encode()).decode()
            grad["background_image"] = grad_uri
            grad_path = output_dir / "hook_gradient.png"
            try:
                html = render_html(grad.get("template", "slide_hook"), grad, brand_tokens)
                render_to_png(html, grad_path)
                variants_rendered.append(("Gradient", grad_path))
                print(f"  Hook variant (gradient): hook_gradient.png", file=sys.stderr)
            except Exception as e:
                print(f"  WARNING: gradient hook variant failed: {e}", file=sys.stderr)

            # Build a side-by-side hook comparison sheet
            if variants_rendered:
                _build_hook_comparison(
                    output_dir / "slide_01.png",           # original (photo)
                    variants_rendered,
                    output_dir / "hook_comparison.png",
                )


def _build_hook_comparison(
    original: Path,
    variants: list,
    output: Path,
    thumb_w: int = 320,
):
    """Tile the original hook + variants side-by-side with labels."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return

    thumb_h = int(thumb_w * 1350 / 1080)
    label_h = 44
    padding = 16
    cols = 1 + len(variants)
    total_w = cols * thumb_w + (cols + 1) * padding
    total_h = thumb_h + label_h + padding * 2

    sheet = Image.new("RGB", (total_w, total_h), (20, 20, 20))
    draw = ImageDraw.Draw(sheet)

    all_slides = [("With Photo", original)] + variants
    for idx, (label, path) in enumerate(all_slides):
        if not path or not path.exists():
            continue
        img = Image.open(path).resize((thumb_w, thumb_h), Image.LANCZOS)
        x = padding + idx * (thumb_w + padding)
        y = padding
        sheet.paste(img, (x, y))
        # Label below
        try:
            font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 22)
        except Exception:
            font = ImageFont.load_default()
        draw.text((x + thumb_w // 2, y + thumb_h + 8), label,
                  fill=(220, 220, 220), font=font, anchor="mt")

    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(str(output))
    print(f"\n  Hook comparison: {output.name}", file=sys.stderr)


if __name__ == "__main__":
    main()
