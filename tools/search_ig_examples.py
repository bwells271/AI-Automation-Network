#!/usr/bin/env python3
"""
Search Instagram for top-performing carousels in a niche using the ScrapeCreators API.
Downloads cover images + captions and uses Gemini Vision to extract competitive insights.

Usage:
    python tools/search_ig_examples.py "AI productivity for founders" \
        --output workspace/refs/ig/
"""

import argparse
import json
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv(Path(__file__).parent.parent / ".env")

SCRAPECREATORS_API_KEY = os.environ.get("SCRAPECREATORS_API_KEY")
SCRAPECREATORS_BASE_URL = "https://api.scrapecreators.com/v1/instagram"


def _first(d: dict, *keys, default=None):
    for k in keys:
        v = d.get(k)
        if v not in (None, "", [], {}):
            return v
    return default


def _is_carousel(post: dict) -> bool:
    """Detect carousel/sidecar posts across possible ScrapeCreators response shapes."""
    media_type = str(
        _first(post, "media_type", "mediaType", "type", "product_type", default="")
    ).lower()
    if any(k in media_type for k in ("carousel", "sidecar", "album")):
        return True
    children = _first(post, "children", "carousel_media", "sidecar_children", default=None)
    if isinstance(children, list) and len(children) > 1:
        return True
    return False


def search_instagram(niche: str, output_dir: Path, num_results: int = 6) -> list[dict]:
    """Search Instagram via ScrapeCreators, filter to carousels, download covers."""
    output_dir.mkdir(parents=True, exist_ok=True)

    if not SCRAPECREATORS_API_KEY:
        print("  ERROR: SCRAPECREATORS_API_KEY not set in .env", file=sys.stderr)
        sys.exit(1)

    print(f"  Searching Instagram for: {niche}", file=sys.stderr)

    headers = {"x-api-key": SCRAPECREATORS_API_KEY}
    fetch_limit = max(num_results * 4, 20)

    # ScrapeCreators exposes several Instagram search shapes across versions.
    # Try each in order; accept the first that returns posts.
    candidates = [
        (f"{SCRAPECREATORS_BASE_URL}/search/posts", {"query": niche, "limit": fetch_limit}),
        (f"{SCRAPECREATORS_BASE_URL}/search", {"query": niche, "limit": fetch_limit, "type": "posts"}),
        (f"{SCRAPECREATORS_BASE_URL}/hashtag", {"hashtag": niche.replace(" ", ""), "limit": fetch_limit}),
    ]

    posts: list[dict] = []
    last_error = None
    for url, params in candidates:
        try:
            resp = requests.get(url, headers=headers, params=params, timeout=20)
            if resp.status_code >= 400:
                last_error = f"{url} -> HTTP {resp.status_code}"
                continue
            data = resp.json()
            posts = (
                _first(data, "posts", "items", "results", "data", "medias", default=[])
                or []
            )
            if posts:
                print(f"  Hit: {url} ({len(posts)} posts)", file=sys.stderr)
                break
        except Exception as e:
            last_error = f"{url} -> {e}"
            continue

    if not posts:
        print(f"  WARNING: No IG posts returned. Last error: {last_error}", file=sys.stderr)
        return []

    carousels = [p for p in posts if _is_carousel(p)]
    if not carousels:
        # Some endpoints don't return media_type — keep all posts as fallback
        carousels = posts

    # Sort by like count (proxy for engagement)
    def like_count(p: dict) -> int:
        n = _first(p, "like_count", "likes", "likeCount", "likesCount", default=0)
        try:
            return int(n)
        except (TypeError, ValueError):
            return 0

    carousels.sort(key=like_count, reverse=True)
    top_posts = carousels[:num_results]

    downloaded = []
    for i, post in enumerate(top_posts):
        cover_url = _first(
            post,
            "display_url",
            "displayUrl",
            "image_url",
            "imageUrl",
            "thumbnail_url",
            "thumbnailUrl",
            "media_url",
            "cover",
            default=None,
        )
        # If the top-level image isn't exposed, pull from first carousel child
        if not cover_url:
            children = _first(post, "children", "carousel_media", default=[]) or []
            if children:
                first_child = children[0] if isinstance(children[0], dict) else {}
                cover_url = _first(
                    first_child,
                    "display_url",
                    "displayUrl",
                    "image_url",
                    "imageUrl",
                    "media_url",
                    default=None,
                )
        if not cover_url:
            continue

        caption = _first(post, "caption", "text", "description", default="") or ""
        if isinstance(caption, dict):
            caption = caption.get("text", "")

        post_id = _first(post, "id", "shortcode", "code", "pk", default=f"post_{i}")
        likes = like_count(post)
        username = ""
        user_obj = _first(post, "user", "owner", "author", default={}) or {}
        if isinstance(user_obj, dict):
            username = user_obj.get("username") or user_obj.get("handle") or ""

        dest = output_dir / f"ig_post_{i:02d}_{post_id}.jpg"
        try:
            img_resp = requests.get(cover_url, timeout=15)
            if img_resp.status_code == 200 and len(img_resp.content) > 5_000:
                dest.write_bytes(img_resp.content)
                downloaded.append(
                    {
                        "path": str(dest),
                        "caption": caption[:600],
                        "username": username,
                        "post_id": post_id,
                        "likes": likes,
                    }
                )
                likes_str = f"{likes:,}" if likes else "unknown"
                preview = caption.strip().replace("\n", " ")[:60]
                print(f"  Downloaded ({likes_str} likes) @{username or '?'}: {preview}", file=sys.stderr)
        except Exception as e:
            print(f"  Skip post {post_id}: {e}", file=sys.stderr)

    # Save a JSON index so downstream tools can reference real captions
    (output_dir / "posts.json").write_text(json.dumps(downloaded, indent=2))
    return downloaded


def analyze_carousels(posts: list[dict], niche: str) -> str:
    """Pass downloaded cover images + captions to Gemini Vision for competitive analysis."""
    gemini_api_key = os.environ.get("GEMINI_API_KEY")
    if not gemini_api_key:
        print("  ERROR: GEMINI_API_KEY not set in .env", file=sys.stderr)
        sys.exit(1)

    client = genai.Client(api_key=gemini_api_key)

    if not posts:
        return (
            "No Instagram posts found for this niche. Proceed using general "
            "carousel best practices without niche-specific insights."
        )

    parts: list = [
        types.Part.from_text(
            text=(
                f'Analyze these top-performing Instagram carousel COVER slides + captions from the niche: "{niche}"\n\n'
                "You are giving a creator competitive intel so they can build a carousel that stands out. "
                "Cover each of the following sections with specific, actionable insights:\n\n"
                "1. HOOK PATTERNS — What types of hooks dominate slide 1? (questions, bold claims, stats, secrets, pain-points). Give 3–5 concrete phrase patterns.\n"
                "2. COPY VOICE — Tone (educational / confrontational / friendly / authoritative)? Sentence length? Use of numbers, lists, imperatives?\n"
                "3. VISUAL CONVENTIONS — Dominant colors, typography style, text density, use of icons/graphics, handle placement, background style.\n"
                "4. CTA PATTERNS — What CTAs appear in captions or end slides? (comment-to-DM, save, link-in-bio, shop).\n"
                "5. SLIDE-COUNT & STRUCTURE SIGNALS — Based on captions and covers, what framework do they seem to use (PAS / tutorial / data-driven / listicle)? Typical slide count if inferable.\n"
                "6. WHAT'S OVERUSED — Patterns that are saturated and should be avoided.\n"
                "7. STAND-OUT STRATEGY — A contrarian angle: what's missing, what would cut through this specific niche. Be concrete.\n\n"
                "Format as numbered sections with bullet points. Keep it tight and specific — no generic advice."
            )
        )
    ]

    for post in posts[:6]:
        try:
            img_bytes = Path(post["path"]).read_bytes()
            parts.append(types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg"))
            likes = f"{post['likes']:,}" if post.get("likes") else "unknown"
            caption_preview = (post.get("caption") or "").strip().replace("\n", " ")[:220]
            parts.append(
                types.Part.from_text(
                    text=f"↑ @{post.get('username') or '?'} · {likes} likes · caption: {caption_preview}"
                )
            )
        except Exception as e:
            print(f"  Could not include {post['path']}: {e}", file=sys.stderr)

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=parts,
    )

    return response.text


def main():
    parser = argparse.ArgumentParser(description="Search Instagram for carousel examples")
    parser.add_argument("niche", help="Niche / topic to search")
    parser.add_argument("--output", required=True, help="Directory to save cover images + analysis")
    parser.add_argument("--num-results", type=int, default=6)
    args = parser.parse_args()

    output_dir = Path(args.output)
    posts = search_instagram(args.niche, output_dir, args.num_results)
    print(f"\n  Downloaded {len(posts)} carousel covers.\n", file=sys.stderr)

    print("Analyzing carousels with Gemini Vision...\n", file=sys.stderr)
    insights = analyze_carousels(posts, args.niche)

    (output_dir / "analysis.txt").write_text(insights)
    print(insights)


if __name__ == "__main__":
    main()
