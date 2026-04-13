#!/usr/bin/env python3
from __future__ import annotations
"""
Generate an AI character turnaround sheet from a single headshot.

Uses Gemini Imagen to produce a multi-angle contact sheet showing the creator
from front, left profile, right profile, back (full body) and close-up portrait
views. This gives the image generation model a complete identity blueprint —
front/profile/back data — so it no longer has to hallucinate the person's
appearance from unseen angles.

Contrast with the naive approach (cropping/reframing the same photo): that only
shows one angle. This generates NEW views that give the model a 360° understanding
of the specific person's face and build.

The sheet is saved as {headshot_stem}_character_sheet.png alongside the original
and auto-detected by generate_thumbnail.py on subsequent runs.

Usage:
    python youtube-thumbnails/tools/generate_headshot_sheet.py path/to/headshot.png

    # Regenerate even if sheet already exists:
    python youtube-thumbnails/tools/generate_headshot_sheet.py path/to/headshot.png --force
"""

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

MIME_MAP = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".gif": "image/gif",
    ".avif": "image/avif",
}

# The turnaround prompt — structured to produce a true character reference sheet
# with multiple angles the generation model can pull from directly.
TURNAROUND_PROMPT = (
    "Professional character reference sheet based on the uploaded reference image. "
    "Technical model turnaround style, clean neutral plain background, realistic visual style. "
    "Composition: two horizontal rows. "
    "Top row: four full-body standing views (front, left profile, right profile, back). "
    "Bottom row: three close-up portraits (front, left profile, right profile). "
    "Maintain perfect identity consistency, relaxed A-pose, accurate anatomy, "
    "consistent lighting across all panels. Ultra-realistic, high-resolution output."
)


def generate_sheet(headshot_path: Path, force: bool = False) -> Path:
    """
    Generate an AI character turnaround sheet from a headshot using Gemini Imagen.

    Passes the reference photo to gemini-3.1-flash-image-preview with the turnaround
    prompt so the model produces front/profile/back/3-quarter views of the same person.
    The resulting sheet is used by generate_thumbnail.py as the primary identity
    reference — replacing the single headshot — so thumbnails show the correct person
    at any pose without hallucination.

    Returns the path to the saved sheet. If the sheet already exists and
    force=False, returns immediately without regenerating.
    """
    sheet_path = headshot_path.parent / f"{headshot_path.stem}_character_sheet.png"

    if sheet_path.exists() and not force:
        print(f"  Character sheet already exists: {sheet_path.name}", file=sys.stderr)
        return sheet_path

    load_dotenv(Path(__file__).parent.parent / ".env")

    gemini_api_key = os.environ.get("GEMINI_API_KEY")
    if not gemini_api_key:
        print("  ERROR: GEMINI_API_KEY not set — cannot generate character sheet.", file=sys.stderr)
        return sheet_path

    print(f"  Generating character turnaround for: {headshot_path.name}", file=sys.stderr)

    client = genai.Client(api_key=gemini_api_key)
    mime = MIME_MAP.get(headshot_path.suffix.lower(), "image/jpeg")

    parts = [
        types.Part.from_text(
            text=(
                "IDENTITY REFERENCE PHOTO: The image below is the specific person whose exact face, "
                "hair, skin tone, and features must be reproduced with perfect consistency across every "
                "panel of the character sheet. Study this person carefully — all views in the sheet "
                "must be unmistakably the same individual."
            )
        ),
        types.Part.from_bytes(data=headshot_path.read_bytes(), mime_type=mime),
        types.Part.from_text(text=TURNAROUND_PROMPT),
    ]

    print("  Calling Gemini Imagen for character turnaround...", file=sys.stderr)
    response = client.models.generate_content(
        model="gemini-3.1-flash-image-preview",
        contents=parts,
        config=types.GenerateContentConfig(
            response_modalities=["IMAGE"],
        ),
    )

    image_bytes = None
    for part in response.candidates[0].content.parts:
        if part.inline_data is not None:
            image_bytes = part.inline_data.data
            break

    if not image_bytes:
        print("  ERROR: No image returned from Gemini — character sheet not generated.", file=sys.stderr)
        return sheet_path

    sheet_path.write_bytes(image_bytes)
    print(f"  Character sheet saved: {sheet_path.name}", file=sys.stderr)
    return sheet_path


def main():
    parser = argparse.ArgumentParser(
        description="Generate an AI character turnaround sheet from a headshot"
    )
    parser.add_argument("headshot", help="Path to the headshot PNG/JPG")
    parser.add_argument("--force", action="store_true", help="Regenerate even if sheet exists")
    args = parser.parse_args()

    headshot_path = Path(args.headshot)
    if not headshot_path.exists():
        print(f"ERROR: File not found: {headshot_path}", file=sys.stderr)
        sys.exit(1)

    sheet_path = generate_sheet(headshot_path, force=args.force)
    print(str(sheet_path))


if __name__ == "__main__":
    main()
