#!/usr/bin/env python3
from __future__ import annotations
"""
Auto-detect brand/product/tool mentions in a thumbnail concept and download their logos.
Logos are cached in youtube-thumbnails/logos/ for reuse across sessions.

Usage (standalone):
    python youtube-thumbnails/tools/search_logos.py "video about Claude Code and Python"

Usage (from generate_thumbnail.py):
    from search_logos import find_logos_for_concept
    logo_paths = find_logos_for_concept(concept_prompt)
"""

import json
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv
from google import genai

load_dotenv(Path(__file__).parent.parent / ".env")

LOGOS_DIR = Path(__file__).parent.parent / "logos"
LOGOS_DIR.mkdir(exist_ok=True)

# Known reliable logo sources for common brands — checked once and cached
KNOWN_LOGO_URLS: dict[str, str] = {
    "claude": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/claude-ai-icon.png",
    "claude-code": "https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/claude-ai-icon.png",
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
}


def extract_brands(concept_prompt: str) -> list[dict]:
    """Use Gemini to extract brand/product/tool names from the concept prompt."""
    gemini_api_key = os.environ.get("GEMINI_API_KEY")
    if not gemini_api_key:
        return []

    client = genai.Client(api_key=gemini_api_key)
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=(
            f'Identify any brand names, products, or technologies in this thumbnail concept that would have a recognizable logo:\n\n"{concept_prompt}"\n\n'
            "For each one, provide a slug (lowercase, hyphens, no spaces) that could be used as a filename.\n"
            "Examples: Claude Code → claude-code, VS Code → vscode, OpenAI → openai\n\n"
            "Respond ONLY with a JSON array. Example: [{\"brand\": \"Claude Code\", \"slug\": \"claude-code\"}]\n"
            "If none found, return []."
        ),
    )

    try:
        text = response.text.strip().strip("```json").strip("```").strip()
        return json.loads(text)
    except Exception:
        return []


def download_logo(url: str, slug: str) -> str | None:
    """Download a logo and save to the cache. Returns path or None."""
    dest = LOGOS_DIR / f"{slug}.png"
    try:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        if r.status_code == 200 and len(r.content) > 500:
            dest.write_bytes(r.content)
            return str(dest)
    except Exception as e:
        print(f"  Could not download logo for {slug}: {e}", file=sys.stderr)
    return None


def search_logo_url(brand: str, slug: str) -> str | None:
    """Search uxwing.com for a logo as fallback."""
    search_slug = slug.replace("-", "-").replace(" ", "-")
    candidate = f"https://uxwing.com/wp-content/themes/uxwing/download/brands-and-social-media/{search_slug}-icon.png"
    try:
        r = requests.head(candidate, headers={"User-Agent": "Mozilla/5.0"}, timeout=5)
        if r.status_code == 200:
            return candidate
    except Exception:
        pass

    # Try DuckDuckGo search for the logo page
    try:
        r = requests.get(
            "https://html.duckduckgo.com/html/",
            params={"q": f"{brand} logo transparent PNG uxwing OR simpleicons"},
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=10,
        )
        # Look for uxwing direct PNG URLs in the response
        import re
        matches = re.findall(
            r'https://uxwing\.com/wp-content/themes/uxwing/download/[^\s"\'<>]+\.png',
            r.text,
        )
        if matches:
            return matches[0]
    except Exception:
        pass

    return None


def find_logos_for_concept(concept_prompt: str) -> list[str]:
    """
    Main entry point. Extracts brands from concept_prompt, downloads their logos,
    and returns a list of local file paths ready to use as reference images.
    """
    brands = extract_brands(concept_prompt)
    if not brands:
        return []

    logo_paths = []
    for item in brands:
        brand = item.get("brand", "")
        slug = item.get("slug", brand.lower().replace(" ", "-"))

        # 1. Check cache
        cached = LOGOS_DIR / f"{slug}.png"
        if cached.exists():
            print(f"  Logo cached: {slug}", file=sys.stderr)
            logo_paths.append(str(cached))
            continue

        # 2. Try known URL map
        url = KNOWN_LOGO_URLS.get(slug) or KNOWN_LOGO_URLS.get(slug.split("-")[0])
        if url:
            path = download_logo(url, slug)
            if path:
                print(f"  Logo downloaded: {slug}", file=sys.stderr)
                logo_paths.append(path)
                continue

        # 3. Search fallback
        print(f"  Searching for logo: {brand}...", file=sys.stderr)
        found_url = search_logo_url(brand, slug)
        if found_url:
            path = download_logo(found_url, slug)
            if path:
                print(f"  Logo found via search: {slug}", file=sys.stderr)
                logo_paths.append(path)
                continue

        print(f"  Could not find logo for: {brand}", file=sys.stderr)

    return logo_paths


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Find and download logos for a concept")
    parser.add_argument("concept", help="Thumbnail concept text")
    args = parser.parse_args()
    load_dotenv(Path(__file__).parent.parent / ".env")
    paths = find_logos_for_concept(args.concept)
    for p in paths:
        print(p)


if __name__ == "__main__":
    main()
