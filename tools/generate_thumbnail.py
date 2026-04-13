#!/usr/bin/env python3
from __future__ import annotations
"""
Generate a single YouTube thumbnail using Gemini Vision (prompt engineering) + Gemini Imagen (image generation).

Gemini Vision reads the headshot and available assets, selects which assets are relevant to the
concept, and writes a detailed generation prompt. Gemini Imagen receives the character sheet,
the selected asset images directly, and the prompt — so logos and brand marks are reproduced
accurately rather than hallucinated.

Usage:
    python youtube-thumbnails/tools/generate_thumbnail.py \
        --concept A \
        --prompt "Bold red background, person looking shocked, text: THEY FIRED EVERYONE" \
        --headshot youtube-thumbnails/headshots/tyler-surprised.png \
        --niche-insights "Niche uses bright whites; dark thumbnails stand out" \
        --output workspace/2024-01-15/my-video/

    # With user-provided assets (logos, diagrams, screenshots):
    python youtube-thumbnails/tools/generate_thumbnail.py \
        --concept A \
        --prompt "..." \
        --headshot youtube-thumbnails/headshots/tyler-surprised.png \
        --refs youtube-thumbnails/assets/ \
        --output workspace/2024-01-15/my-video/
"""

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

sys.path.insert(0, str(Path(__file__).parent))
from generate_logo_sheet import generate_sheet as generate_logo_sheet
from generate_headshot_sheet import generate_sheet as generate_headshot_sheet

load_dotenv(Path(__file__).parent.parent / ".env")

MIME_MAP = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".gif": "image/gif",
    ".avif": "image/avif",
}


def build_flux_prompt(
    concept_prompt: str,
    headshot_path: str | None,
    brand_style: str | None,
    niche_insights: str | None,
    ref_files: list[str] | None = None,
) -> tuple[str, list[Path]]:
    """
    Ask Gemini Vision to craft a generation prompt for the image model.

    The Vision model sees: headshot + explicitly specified asset sheets + concept + niche insights.
    Only the assets the user named are passed — nothing more, nothing less.
    Each asset's sheet is auto-generated if missing, then passed guaranteed to the generation model.

    Returns (prompt_text, ref_image_paths).
    """
    gemini_api_key = os.environ.get("GEMINI_API_KEY")
    if not gemini_api_key:
        print("  ERROR: GEMINI_API_KEY not set in .env", file=sys.stderr)
        sys.exit(1)

    client = genai.Client(api_key=gemini_api_key)
    parts: list = []

    # --- Headshot ---
    if headshot_path and Path(headshot_path).exists():
        p = Path(headshot_path)
        mime = MIME_MAP.get(p.suffix.lower(), "image/jpeg")
        parts.append(types.Part.from_bytes(data=p.read_bytes(), mime_type=mime))
        parts.append(types.Part.from_text(
            text=(
                "CREATOR REFERENCE PHOTO: The image above is the creator's headshot. "
                "It will also be sent directly to the image generation model as a visual reference.\n\n"
                "Study the headshot carefully and note:\n"
                "1. Their EXACT expression (e.g. neutral/serious, slight smile, open mouth, etc.)\n"
                "2. Their head angle and pose (e.g. front-facing, slight turn, etc.)\n\n"
                "These are the ONLY expressions and poses available — the image model has never seen this person "
                "with any other expression, so any invented expression will look wrong and unlike them. "
                "Your prompt must constrain the generated expression to match what is shown in the reference. "
                "Do NOT request expressions or poses the reference doesn't show."
            )
        ))

    # --- Reference assets: exactly the files the user specified, nothing more ---
    # For each file, use its sheet (generate if missing), then pass guaranteed to generation model.
    ref_images: list[Path] = []
    for ref_file in (ref_files or []):
        asset = Path(ref_file)
        if not asset.exists():
            print(f"  Asset not found (skipped): {asset}", file=sys.stderr)
            continue
        sheet_path = asset.parent / f"{asset.stem}_sheet.png"
        if not sheet_path.exists():
            try:
                generate_logo_sheet(asset)
            except Exception as e:
                print(f"  Could not generate sheet for {asset.name}: {e}", file=sys.stderr)
        if sheet_path.exists():
            ref_images.append(sheet_path)
            print(f"  Asset sheet ready: {sheet_path.name}", file=sys.stderr)
        else:
            ref_images.append(asset)
            print(f"  Using asset directly: {asset.name}", file=sys.stderr)

    if ref_images:
        asset_names = ", ".join(p.name for p in ref_images)
        parts.append(types.Part.from_text(
            text=(
                f"BRAND ASSETS ({len(ref_images)} image(s) follow — filenames: {asset_names}):\n"
                "The images below are logos, screenshots, or brand assets the user has explicitly provided. "
                "ALL of these will be passed directly to the image generation model — they are guaranteed to appear. "
                "Study each one carefully so you understand exactly what it looks like.\n\n"
                "Your job is to write a generation prompt that incorporates ALL of these assets naturally "
                "into the thumbnail composition. For each asset, describe its PLACEMENT and ROLE — "
                "not what it looks like (the model will see the actual image). "
                "Example: 'the YouTube logo appears in the upper right corner' NOT 'a red play button icon'."
            )
        ))
        for ref_img in ref_images:
            mime = MIME_MAP.get(ref_img.suffix.lower(), "image/jpeg")
            parts.append(types.Part.from_bytes(data=ref_img.read_bytes(), mime_type=mime))

    # --- Main instruction ---
    instruction_lines = [
        "You are an expert YouTube thumbnail designer.",
        "Write a detailed image generation prompt to create a viral YouTube thumbnail.",
        "",
        "The image MUST be:",
        "- A YouTube thumbnail (16:9 widescreen aspect ratio)",
        "- Bold, high-contrast, designed to maximize clicks",
        "- Professional photo-realistic quality",
        "- Clear visual hierarchy with a single dominant focal point",
        "",
        f"Thumbnail concept: {concept_prompt}",
    ]

    if brand_style:
        instruction_lines += ["", f"Brand style guide:\n{brand_style}"]

    if niche_insights:
        instruction_lines += ["", f"Niche competitive insights (use to differentiate):\n{niche_insights}"]

    instruction_lines += [
        "",
        "CRITICAL — FRAMING (non-negotiable):",
        "The creator must ALWAYS be framed chest-up or head-and-shoulders. Never full body.",
        "Full-body shots look awkward in thumbnails and kill click-through rate.",
        "Do not describe the creator relative to an external object they are 'looking toward' or 'standing next to'",
        "— that forces the model to pull back to a full-body shot to fit both in frame.",
        "Instead: place visual elements (glowing icons, text, backgrounds) around the creator's upper body.",
        "",
        "CRITICAL — TEXT OVERLAYS:",
        "Any text rendered in the image must be 5 words or fewer. Short text renders cleanly.",
        "Longer phrases get garbled, misspelled, or cut off by the model.",
        "Pick the single most impactful phrase. Cut everything else.",
        "",
        "CRITICAL — CHARACTER CONSISTENCY:",
        "The image generation model will receive the creator's reference photo AND your text prompt together.",
        "To ensure the correct person appears, your prompt must refer to them as 'the creator shown in the reference photo'",
        "— never describe their physical appearance with text (no hair color, eye color, skin tone, face shape, etc.).",
        "Text descriptions of appearance cause the model to generate a generic person instead of the specific creator.",
        "",
        "CRITICAL — EXPRESSION CONSISTENCY:",
        "The image model has only seen the expression in the reference photo. Any invented expression will look wrong.",
        "You MUST constrain the expression in your prompt to what the reference shows.",
        "Convey the thumbnail's emotional tone through CONTEXT and SCENE — not through the face.",
        "  - Instead of: 'creator looking shocked with mouth wide open'",
        "  - Write: 'creator with [expression from reference], eyes fixed on [dramatic scene element]'",
        "The scene (lighting, background, text, objects) carries the emotion. The face stays true to the reference.",
        "",
        "CRITICAL — BRAND ASSETS:",
        "All provided assets will be sent directly to the image generation model alongside your prompt.",
        "The generation model will see the actual logo/asset image, so describe PLACEMENT and ROLE only.",
        "Write: 'the YouTube logo appears in the upper right corner'",
        "NOT: 'a red play button icon' — never describe what the logo looks like in text.",
        "Do NOT attempt to describe logos or brand marks visually — that causes hallucination.",
        "",
        "CRITICAL — LOGO LIGHTING INTEGRATION:",
        "Logos and icons must feel like they BELONG in the scene — not like flat stickers pasted on top.",
        "Always instruct the generation model to apply the scene's ambient lighting to every logo/icon:",
        "- Logos should pick up light from nearby glow sources (e.g. warm orange spill, neon tint)",
        "- They should cast a subtle shadow or glow consistent with the scene lighting direction",
        "- Slight atmospheric haze, bloom, or color grade matching the scene palette is preferred",
        "Example: 'the YouTube logo in the upper right, lit by the warm orange ambient glow of the scene,",
        "with a soft orange-tinted shadow — integrated into the environment, not a flat overlay'",
        "",
        "Output ONLY the image generation prompt. No explanations, no headers, no quotes.",
    ]

    parts.append(types.Part.from_text(text="\n".join(instruction_lines)))

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=parts,
    )

    return response.text.strip(), ref_images


def generate_image(
    prompt: str,
    output_path: Path,
    headshot_path: str | None = None,
    character_sheet_path: str | None = None,
    selected_assets: list[Path] | None = None,
) -> None:
    """
    Call Gemini Imagen and save the result as a PNG.

    Passes the character sheet + any selected brand assets directly as image inputs,
    so logos and brand marks are reproduced accurately from the actual reference images.
    """
    gemini_api_key = os.environ.get("GEMINI_API_KEY")
    if not gemini_api_key:
        print("  ERROR: GEMINI_API_KEY not set in .env", file=sys.stderr)
        sys.exit(1)

    client = genai.Client(api_key=gemini_api_key)

    # Prefer character sheet over single headshot for generation reference
    ref_path = character_sheet_path or headshot_path
    is_sheet = bool(character_sheet_path)

    parts: list = []

    # --- Identity reference (character sheet or headshot) ---
    if ref_path and Path(ref_path).exists():
        p = Path(ref_path)
        mime = MIME_MAP.get(p.suffix.lower(), "image/jpeg")
        if is_sheet:
            instruction = (
                "CHARACTER SHEET: The following image is a multi-angle reference sheet showing the creator "
                "from the front, side profile, 3/4 view, and back. Use this sheet as your identity blueprint — "
                "it defines exactly what this person looks like from every angle. "
                "The creator shown in this sheet MUST appear as the main subject of the thumbnail. "
                "Do not generate a different or generic-looking person. "
                "IMPORTANT: Only use expressions and poses visible in this reference sheet. "
                "Do not invent expressions this person has never shown — invented expressions will not look like them."
            )
        else:
            instruction = (
                "CREATOR REFERENCE: The following image shows the creator who MUST appear as the main subject "
                "in the thumbnail. Match their face, hair, skin tone, and features precisely. "
                "Only use the expression shown in this reference — do not invent new expressions."
            )
        parts.append(types.Part.from_text(text=instruction))
        parts.append(types.Part.from_bytes(data=p.read_bytes(), mime_type=mime))

    # --- Brand assets: pass directly so the model can reproduce them accurately ---
    if selected_assets:
        for asset_path in selected_assets:
            if asset_path.exists():
                mime = MIME_MAP.get(asset_path.suffix.lower(), "image/png")
                is_sheet = asset_path.stem.endswith("_sheet")
                if is_sheet:
                    instruction = (
                        f"BRAND LOGO REFERENCE SHEET — {asset_path.stem.replace('_sheet', '')}: "
                        "The following image is a reference sheet showing this brand logo on multiple backgrounds "
                        "(white, black, dark, gray). Study all four panels to understand the exact shape, colors, "
                        "and form of this logo mark. "
                        "This exact logo MUST appear in the thumbnail — reproduce it faithfully from this reference. "
                        "Do NOT generate your own interpretation, generic icon, or typeset the brand name as plain text. "
                        "The logo is a visual mark — place it in the composition as described in the prompt."
                    )
                else:
                    instruction = (
                        f"BRAND ASSET — {asset_path.stem}: The following image is an exact brand logo or visual asset "
                        "that must appear in this thumbnail. "
                        "Reproduce it accurately as it appears in this reference — do NOT generate your own "
                        "interpretation or render the brand name as plain text. "
                        "Place it in the composition as described in the prompt."
                    )
                parts.append(types.Part.from_text(text=instruction))
                parts.append(types.Part.from_bytes(data=asset_path.read_bytes(), mime_type=mime))
                print(f"  Passing asset to generation model: {asset_path.name}", file=sys.stderr)

    ref_label = "character sheet" if is_sheet else "reference photo"
    parts.append(types.Part.from_text(
        text=f"Generate a 16:9 widescreen YouTube thumbnail image featuring the person shown in the {ref_label} above as the main subject. {prompt}"
    ))

    print("  Calling Gemini Imagen (gemini-3.1-flash-image-preview)...", file=sys.stderr)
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
        print("  ERROR: No image returned in response.", file=sys.stderr)
        sys.exit(1)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(image_bytes)
    print(f"  Saved: {output_path}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description="Generate a YouTube thumbnail")
    parser.add_argument("--concept", required=True, help="Concept label: A, B, C, D, B1, A-v2, etc.")
    parser.add_argument("--prompt", required=True, help="Concept description / creative brief")
    parser.add_argument("--headshot", help="Path to headshot image")
    parser.add_argument("--reference", help="Path to a previous version (for iteration/refinement)")
    parser.add_argument("--refs", nargs="+", help="Specific asset files to include (logos, diagrams, screenshots). Pass one or more file paths.")
    parser.add_argument("--brand-style", help="Path to brand_style_guide.md")
    parser.add_argument("--niche-insights", help="Competitive insights text from search_examples.py")
    parser.add_argument("--output", required=True, help="Output directory")
    args = parser.parse_args()

    # Load brand style
    brand_style = None
    if args.brand_style:
        bs_path = Path(args.brand_style)
        if bs_path.exists():
            brand_style = bs_path.read_text()

    # Auto-detect character sheet next to the headshot; generate one if missing
    character_sheet_path = None
    if args.headshot:
        hs = Path(args.headshot)
        sheet_candidate = hs.parent / f"{hs.stem}_character_sheet.png"
        if not sheet_candidate.exists():
            try:
                generate_headshot_sheet(hs)
            except Exception as e:
                print(f"  Could not generate character sheet for {hs.name}: {e}", file=sys.stderr)
        if sheet_candidate.exists():
            character_sheet_path = str(sheet_candidate)
            print(f"  Character sheet detected: {sheet_candidate.name}", file=sys.stderr)

    # Build the generation prompt via Gemini Vision — returns prompt + guaranteed asset sheets
    print(f"  Building prompt for concept {args.concept}...", file=sys.stderr)
    imagen_prompt, ref_images = build_flux_prompt(
        concept_prompt=args.prompt,
        headshot_path=args.headshot,
        brand_style=brand_style,
        niche_insights=args.niche_insights,
        ref_files=args.refs,
    )

    # Save the prompt for debugging
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / f"{args.concept}_prompt.txt").write_text(imagen_prompt)
    print(f"  Prompt saved to {args.concept}_prompt.txt", file=sys.stderr)

    # Generate the image — character sheet + ALL user-provided asset sheets guaranteed
    output_path = output_dir / f"{args.concept}.png"
    generate_image(
        imagen_prompt,
        output_path,
        headshot_path=args.headshot,
        character_sheet_path=character_sheet_path,
        selected_assets=ref_images if ref_images else None,
    )

    # Print the output path to stdout
    print(str(output_path))


if __name__ == "__main__":
    main()
