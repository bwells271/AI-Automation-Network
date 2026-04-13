#!/usr/bin/env python3
from __future__ import annotations
"""
Proactively plan and gather visual reference assets for YouTube thumbnail generation.

Given a video topic and 4 concept prompts, uses Gemini to decide what visual assets
(logos, diagrams, UI screenshots, graphics) would strengthen each concept, then downloads
and assigns them to the right per-concept refs directories.

Usage:
    python youtube-thumbnails/tools/search_references.py \
        --topic "Intro to Claude Code" \
        --concepts '{"A": "bold red...", "B": "clean white..."}' \
        --output "workspace/2026-04-12/claude-code/"

    # Copies refs into refs/A/, refs/B/, etc. ready for --refs flag in generate_thumbnail.py
    # Prints per-concept assignment JSON to stdout.
"""

import json
import os
import re
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv
from google import genai

load_dotenv(Path(__file__).parent.parent / ".env")

LOGOS_DIR = Path(__file__).parent.parent / "logos"
LOGOS_DIR.mkdir(exist_ok=True)

# Known reliable logo URLs — supplements what search_logos.py already has
KNOWN_LOGO_URLS: dict[str, str] = {
    "claude": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/claude-ai-icon.png",
    "claude-code": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/claude-ai-icon.png",
    "anthropic": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/claude-ai-icon.png",
    "openai": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/chatgpt-icon.png",
    "chatgpt": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/chatgpt-icon.png",
    "python": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/python-icon.png",
    "github": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/github-white-icon.png",
    "vscode": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/visual-studio-code-icon.png",
    "vs-code": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/visual-studio-code-icon.png",
    "google": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/google-color-icon.png",
    "youtube": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/youtube-icon.png",
    "react": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/react-js-icon.png",
    "nextjs": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/nextjs-icon.png",
    "typescript": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/ts-typescript-icon.png",
    "javascript": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/js-icon.png",
    "docker": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/docker-icon.png",
    "aws": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/aws-icon.png",
    "cursor": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/cursor-icon.png",
    "gemini": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/google-gemini-icon.png",
    "notion": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/notion-icon.png",
    "slack": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/slack-icon.png",
    "figma": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/figma-icon.png",
    "vercel": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/vercel-icon.png",
    "supabase": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/supabase-icon.png",
    "tailwind": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/tailwind-css-icon.png",
    "rust": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/rust-programming-language-icon.png",
    "go": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/golang-icon.png",
    "linux": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/linux-os-icon.png",
    "apple": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/mac-os-icon.png",
    "microsoft": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/microsoft-icon.png",
}


def plan_assets(video_topic: str, concept_prompts: dict[str, str]) -> list[dict]:
    """
    Ask Gemini to plan what visual assets each concept needs.

    Returns a list of asset dicts:
    {"name": str, "slug": str, "type": "logo"|"diagram"|"screenshot"|"graphic",
     "concepts": [A/B/C/D], "search_query": str}
    """
    gemini_api_key = os.environ.get("GEMINI_API_KEY")
    if not gemini_api_key:
        print("  GEMINI_API_KEY not set — skipping asset planning.", file=sys.stderr)
        return []

    client = genai.Client(api_key=gemini_api_key)
    concepts_text = "\n".join(f"Concept {k}: {v}" for k, v in concept_prompts.items())

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=(
            "You are planning visual reference assets for YouTube thumbnail image generation.\n\n"
            f"Video topic: {video_topic}\n\n"
            f"Thumbnail concepts:\n{concepts_text}\n\n"
            "For each concept, identify what visual assets would make it stronger. Think about:\n"
            "- Brand logos (the specific tools/products/companies mentioned)\n"
            "- Diagrams or architecture visuals that explain the topic\n"
            "- UI screenshots of relevant tools\n"
            "- Graphic elements or visual metaphors\n\n"
            "Rules:\n"
            "- For logos, create MULTIPLE slug variants so different concepts get visual variety:\n"
            "  e.g. for Claude Code: claude-code (icon), claude-code-wordmark (logo+text), anthropic-logo\n"
            "- Assign each asset to the specific concepts where it makes the most impact\n"
            "- Don't assign every asset to every concept — differentiation across A/B/C/D is the goal\n"
            "- Provide a precise image search query that would find a clean PNG/JPG\n"
            "- Use type: 'logo' for brand logos, 'diagram' for flowcharts/architecture, "
            "'screenshot' for UI/product screenshots, 'graphic' for other elements\n\n"
            "Respond ONLY with a JSON array (max 10 items). Each item:\n"
            '{"name": "Claude Code icon", "slug": "claude-code", "type": "logo", '
            '"concepts": ["A", "B"], "search_query": "Claude Code icon transparent PNG"}\n\n'
            "Return [] if no visual assets would meaningfully improve the thumbnails."
        ),
    )

    try:
        text = response.text.strip().strip("```json").strip("```").strip()
        return json.loads(text)
    except Exception as e:
        print(f"  Could not parse asset plan: {e}", file=sys.stderr)
        return []


def search_image_url(query: str) -> str | None:
    """Search DuckDuckGo Images and return the first usable image URL."""
    headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
    try:
        # Step 1: get vqd token from the search page
        r = requests.get(
            "https://duckduckgo.com/",
            params={"q": query},
            headers=headers,
            timeout=10,
        )
        vqd_match = re.search(r'vqd="([^"]+)"', r.text)
        if not vqd_match:
            return None
        vqd = vqd_match.group(1)

        # Step 2: hit the image API
        r = requests.get(
            "https://duckduckgo.com/i.js",
            params={"q": query, "vqd": vqd, "f": ",,,,,", "p": "1", "l": "us-en"},
            headers={**headers, "Referer": "https://duckduckgo.com/"},
            timeout=10,
        )
        results = r.json().get("results", [])
        for result in results[:8]:
            url = result.get("image", "")
            if url and any(ext in url.lower() for ext in [".png", ".jpg", ".jpeg", ".webp"]):
                return url
        # Fallback: thumbnail previews
        for result in results[:5]:
            url = result.get("thumbnail", "")
            if url:
                return url
    except Exception as e:
        print(f"  Image search failed for '{query}': {e}", file=sys.stderr)
    return None


def download_image(url: str, dest: Path) -> bool:
    """Download an image to dest. Returns True on success (> 2KB)."""
    try:
        r = requests.get(
            url,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=15,
            allow_redirects=True,
        )
        if r.status_code == 200 and len(r.content) > 2000:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(r.content)
            return True
    except Exception as e:
        print(f"  Download failed ({url}): {e}", file=sys.stderr)
    return False


def fetch_logo(slug: str, search_query: str) -> str | None:
    """Fetch a logo: cache → known URL map → uxwing HEAD check → image search."""
    # 1. Already cached
    cached = LOGOS_DIR / f"{slug}.png"
    if cached.exists() and cached.stat().st_size > 500:
        print(f"  Logo cached: {slug}", file=sys.stderr)
        return str(cached)

    # 2. Known reliable URL
    base_slug = slug.split("-")[0]
    url = KNOWN_LOGO_URLS.get(slug) or KNOWN_LOGO_URLS.get(base_slug)
    if url:
        if download_image(url, cached):
            print(f"  Logo downloaded (known URL): {slug}", file=sys.stderr)
            return str(cached)

    # 3. Uxwing pattern guess
    candidate = f"https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/{slug}-icon.png"
    try:
        r = requests.head(candidate, headers={"User-Agent": "Mozilla/5.0"}, timeout=5)
        if r.status_code == 200:
            if download_image(candidate, cached):
                print(f"  Logo downloaded (uxwing): {slug}", file=sys.stderr)
                return str(cached)
    except Exception:
        pass

    # 4. Image search fallback
    print(f"  Searching for logo: {slug}...", file=sys.stderr)
    img_url = search_image_url(search_query)
    if img_url:
        if download_image(img_url, cached):
            print(f"  Logo found via search: {slug}", file=sys.stderr)
            return str(cached)

    print(f"  Could not find logo: {slug}", file=sys.stderr)
    return None


def gather_references(
    video_topic: str,
    concept_prompts: dict[str, str],
    output_dir: Path,
) -> dict[str, list[str]]:
    """
    Plan and download all visual references for a set of thumbnail concepts.

    Saves files into output_dir/refs/<concept>/ so generate_thumbnail.py can
    read them via --refs.

    Returns {concept_letter: [absolute_file_paths]}.
    """
    print(f"  Planning visual assets for: {video_topic}", file=sys.stderr)
    assets = plan_assets(video_topic, concept_prompts)

    if not assets:
        print("  No assets to gather.", file=sys.stderr)
        return {c: [] for c in concept_prompts}

    print(f"  {len(assets)} assets planned.", file=sys.stderr)

    concept_refs: dict[str, list[str]] = {c: [] for c in concept_prompts}

    # Cache dir for non-logo assets (diagrams, screenshots, graphics)
    asset_cache = output_dir / "refs" / "_assets"
    asset_cache.mkdir(parents=True, exist_ok=True)

    for asset in assets:
        name = asset.get("name", "unknown")
        slug = asset.get("slug", name.lower().replace(" ", "-"))
        asset_type = asset.get("type", "graphic")
        search_query = asset.get("search_query", f"{name} transparent PNG")
        concepts = asset.get("concepts", list(concept_prompts.keys()))

        path: str | None = None

        if asset_type == "logo":
            path = fetch_logo(slug, search_query)
        else:
            # Diagram, screenshot, graphic — cache in _assets/
            cached = asset_cache / f"{slug}.png"
            alt_cached = asset_cache / f"{slug}.jpg"
            if cached.exists() and cached.stat().st_size > 2000:
                path = str(cached)
                print(f"  {asset_type.capitalize()} cached: {slug}", file=sys.stderr)
            elif alt_cached.exists() and alt_cached.stat().st_size > 2000:
                path = str(alt_cached)
                print(f"  {asset_type.capitalize()} cached: {slug}", file=sys.stderr)
            else:
                print(f"  Searching for {asset_type}: {name}...", file=sys.stderr)
                img_url = search_image_url(search_query)
                if img_url:
                    ext = ".png" if ".png" in img_url.lower() else ".jpg"
                    dest = asset_cache / f"{slug}{ext}"
                    if download_image(img_url, dest):
                        path = str(dest)
                        print(f"  {asset_type.capitalize()} downloaded: {slug}", file=sys.stderr)
                    else:
                        print(f"  Could not download: {name}", file=sys.stderr)
                else:
                    print(f"  No image found for: {name}", file=sys.stderr)

        if path:
            for concept in concepts:
                if concept in concept_refs and path not in concept_refs[concept]:
                    concept_refs[concept].append(path)
                    print(f"  Assigned {slug} → Concept {concept}", file=sys.stderr)

    # Copy assigned refs into per-concept dirs (where --refs points)
    for concept, paths in concept_refs.items():
        if paths:
            concept_dir = output_dir / "refs" / concept
            concept_dir.mkdir(parents=True, exist_ok=True)
            for src in paths:
                src_path = Path(src)
                dest = concept_dir / src_path.name
                if not dest.exists():
                    dest.write_bytes(src_path.read_bytes())

    return concept_refs


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="Plan and gather visual reference assets for YouTube thumbnails"
    )
    parser.add_argument("--topic", required=True, help="Video topic / title")
    parser.add_argument(
        "--concepts",
        required=True,
        help='JSON dict of concept prompts: {"A": "...", "B": "...", "C": "...", "D": "..."}',
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Workspace directory for this session (workspace/<date>/<slug>/)",
    )
    args = parser.parse_args()

    load_dotenv(Path(__file__).parent.parent / ".env")

    concept_prompts = json.loads(args.concepts)
    output_dir = Path(args.output)

    refs = gather_references(args.topic, concept_prompts, output_dir)

    # Print per-concept assignments as JSON to stdout
    print(json.dumps({c: paths for c, paths in refs.items()}, indent=2))


if __name__ == "__main__":
    main()
