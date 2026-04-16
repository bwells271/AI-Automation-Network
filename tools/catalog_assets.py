#!/usr/bin/env python3
"""
Inventory user-provided assets in $SKILL_DIR/assets/ using Gemini Vision.

For every image in assets/ (excluding auto-generated files), asks Gemini to tag
it as logo / screenshot / diagram / photo / icon / illustration, describe the
subject, and recommend the best carousel slot (brand_logo, content_image,
graphic_image, background_image, overlay).

Writes assets/_catalog.json which write_carousel_copy.py reads so the copywriter
can assign each asset to the best-matching slide directly — no hand-editing.

Cached: if the catalog file is newer than every asset, skips re-classification
unless --force is passed.

Usage:
    python tools/catalog_assets.py
    python tools/catalog_assets.py --force
    python tools/catalog_assets.py --assets-dir path/to/assets --output catalog.json
"""

import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

SKILL_DIR = Path(__file__).resolve().parent.parent
load_dotenv(SKILL_DIR / ".env")

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp"}
# Skip auto-generated or non-asset files
SKIP_SUBSTRINGS = ("_sheet", "preview", "_catalog", "readme")
SKIP_DIRS = {"generated"}

CLASSIFY_PROMPT = """Classify this image for use in an Instagram carousel (1080x1350 portrait).

Return ONLY valid JSON — no markdown fences, no commentary — in this exact schema:
{
  "kind": "logo | screenshot | diagram | photo | icon | illustration",
  "subject": "<one-line description of what is shown, e.g. 'analytics dashboard UI' or 'acme wordmark logo'>",
  "best_slot": "brand_logo | content_image | graphic_image | background_image | overlay",
  "recommended_topic": "<short hint of what slide topic this asset suits — e.g. 'pricing comparison', 'product demo', 'process diagram'. Empty string if generic.>",
  "has_transparency": true,
  "aspect_hint": "portrait | landscape | square"
}

Classification guide:
- logo: brand wordmark or icon, usually on transparent/solid background → best_slot: "brand_logo"
- screenshot: app UI, dashboard, code editor, chart from an app → best_slot: "content_image"
- diagram: chart, graph, flowchart, infographic drawn as graphics → best_slot: "graphic_image"
- photo: real-world photograph of people/product/scene → best_slot: "content_image"
  (if it's cinematic, dark, or abstract enough to sit behind text → "background_image")
- icon: small graphic symbol (<200px visual weight) → best_slot: "overlay"
- illustration: drawn/vector artwork → best_slot depends: if wordmark-style → "brand_logo",
  if scene → "content_image", if decorative → "overlay"
"""

RELEVANCE_PROMPT_TMPL = """You are helping produce an Instagram carousel about "{niche}".

Here is an image the user has in their assets folder. Decide whether it is relevant to include in a carousel for this niche.

An asset is RELEVANT if:
- It depicts the niche topic (e.g. a gym logo for a fitness carousel, a code editor for a dev carousel)
- It is a generic brand element (wordmark, abstract logo) that works for any niche

An asset is NOT RELEVANT if:
- It clearly belongs to a different niche or brand (e.g. a software product mascot for a fitness carousel, a food photo for a tech carousel)
- Including it would confuse viewers or look out-of-place

Return ONLY valid JSON — no markdown, no commentary:
{{
  "relevant": true | false,
  "reason": "<one sentence explaining why>"
}}
"""


def is_user_asset(p: Path) -> bool:
    if p.suffix.lower() not in IMAGE_EXT:
        return False
    if any(part in SKIP_DIRS for part in p.parts):
        return False
    name = p.name.lower()
    if any(pat in name for pat in SKIP_SUBSTRINGS):
        return False
    return True


def check_relevance(client, path: Path, niche: str) -> tuple[bool, str]:
    """Return (is_relevant, reason) for the given asset and niche."""
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    image_bytes = path.read_bytes()
    prompt = RELEVANCE_PROMPT_TMPL.format(niche=niche)

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=[
            types.Part.from_bytes(data=image_bytes, mime_type=mime),
            prompt,
        ],
    )
    text = (response.text or "").strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
        text = text.strip()
    result = json.loads(text)
    return result.get("relevant", True), result.get("reason", "")


def classify_one(client, path: Path) -> dict:
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    image_bytes = path.read_bytes()

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=[
            types.Part.from_bytes(data=image_bytes, mime_type=mime),
            CLASSIFY_PROMPT,
        ],
    )
    text = (response.text or "").strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
        text = text.strip()

    return json.loads(text)


def main():
    parser = argparse.ArgumentParser(description="Catalog user-provided assets with Gemini Vision")
    parser.add_argument("--assets-dir", default=str(SKILL_DIR / "assets"))
    parser.add_argument("--output", default=str(SKILL_DIR / "assets" / "_catalog.json"))
    parser.add_argument("--force", action="store_true", help="Re-classify even if catalog is up-to-date")
    parser.add_argument("--niche", default="", help="Filter out assets not relevant to this niche")
    args = parser.parse_args()

    assets_dir = Path(args.assets_dir)
    out_path = Path(args.output)

    if not assets_dir.exists():
        print(f"  No assets directory at {assets_dir}", file=sys.stderr)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps({"assets": []}, indent=2))
        return

    files = sorted(p for p in assets_dir.rglob("*") if is_user_asset(p))
    if not files:
        print("  No user-provided assets found. Writing empty catalog.", file=sys.stderr)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps({"assets": []}, indent=2))
        return

    # Cache check: assets unchanged AND niche hasn't changed since last run
    if out_path.exists() and not args.force:
        catalog_mtime = out_path.stat().st_mtime
        if all(f.stat().st_mtime <= catalog_mtime for f in files):
            try:
                existing = json.loads(out_path.read_text())
                cached_files = {a.get("filename") for a in existing.get("assets", [])}
                cached_niche = existing.get("niche", "")
                niche_matches = (cached_niche.lower() == args.niche.lower()) if args.niche else not cached_niche
                if cached_files == {f.name for f in files} and niche_matches:
                    print(f"  Catalog up-to-date for niche '{args.niche}' ({len(files)} asset(s)) — {out_path}", file=sys.stderr)
                    for a in existing.get("assets", []):
                        print(f"    {a.get('filename')} -> {a.get('kind','?')} ({a.get('best_slot','?')})", file=sys.stderr)
                    return
                if not niche_matches:
                    print(f"  Niche changed ('{cached_niche}' → '{args.niche}') — re-running niche filter.", file=sys.stderr)
            except Exception:
                pass  # fall through to re-classify

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("  ERROR: GEMINI_API_KEY not set in .env", file=sys.stderr)
        sys.exit(1)

    client = genai.Client(api_key=api_key)
    catalog = []
    skipped = []
    for f in files:
        print(f"  Classifying {f.name}...", file=sys.stderr)
        try:
            info = classify_one(client, f)
        except Exception as e:
            print(f"    WARNING: failed to classify {f.name}: {e}", file=sys.stderr)
            info = {
                "kind": "photo",
                "subject": f.stem.replace("_", " ").replace("-", " "),
                "best_slot": "content_image",
                "recommended_topic": "",
            }

        # Niche relevance filter — skip assets that don't fit the niche
        if args.niche:
            try:
                relevant, reason = check_relevance(client, f, args.niche)
            except Exception as e:
                print(f"    WARNING: relevance check failed for {f.name}: {e} — including anyway", file=sys.stderr)
                relevant, reason = True, ""
            if not relevant:
                print(f"    SKIPPED {f.name} — not relevant to '{args.niche}': {reason}", file=sys.stderr)
                skipped.append({"filename": f.name, "reason": reason})
                continue
            print(f"    RELEVANT {f.name} — {reason}", file=sys.stderr)

        info["file"] = str(f.resolve())
        info["filename"] = f.name
        catalog.append(info)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps({"niche": args.niche, "assets": catalog}, indent=2))
    print(f"\n  Cataloged {len(catalog)} asset(s) -> {out_path}", file=sys.stderr)
    if skipped:
        print(f"  Skipped {len(skipped)} asset(s) as niche-irrelevant:", file=sys.stderr)
        for s in skipped:
            print(f"    {s['filename']} — {s['reason']}", file=sys.stderr)
    for a in catalog:
        print(f"    {a['filename']} -> {a.get('kind','?')} ({a.get('best_slot','?')}) — {a.get('subject','')}", file=sys.stderr)


if __name__ == "__main__":
    main()
