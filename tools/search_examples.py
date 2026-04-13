#!/usr/bin/env python3
"""
Search YouTube for top-performing thumbnails using the ScrapeCreators API.
Downloads thumbnails and uses Gemini Vision to extract competitive insights.

Usage:
    python youtube-thumbnails/tools/search_examples.py "how to lose 10 pounds" \
        --output workspace/refs/youtube/
"""

import argparse
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv(Path(__file__).parent.parent / ".env")

SCRAPECREATORS_API_KEY = os.environ.get("SCRAPECREATORS_API_KEY")
SCRAPECREATORS_BASE_URL = "https://api.scrapecreators.com/v1/youtube"


def search_youtube(topic: str, output_dir: Path, num_results: int = 6) -> list[dict]:
    """Search YouTube via ScrapeCreators, sort by view count, download top thumbnails."""
    output_dir.mkdir(parents=True, exist_ok=True)

    if not SCRAPECREATORS_API_KEY:
        print("  ERROR: SCRAPECREATORS_API_KEY not set in .env", file=sys.stderr)
        sys.exit(1)

    print(f"  Searching YouTube for: {topic}", file=sys.stderr)

    headers = {"x-api-key": SCRAPECREATORS_API_KEY}
    # Fetch 3x more than needed so we can sort by views and keep the best
    fetch_limit = num_results * 3
    params = {"query": topic, "limit": fetch_limit}

    resp = requests.get(
        f"{SCRAPECREATORS_BASE_URL}/search",
        headers=headers,
        params=params,
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()

    # ScrapeCreators returns results under a "videos" or "items" key
    videos = data.get("videos") or data.get("items") or data.get("results") or []

    # Filter out Shorts (lengthSeconds <= 60) — they have vertical aspect ratios
    # and are useless as thumbnail references for long-form content
    videos = [v for v in videos if (v.get("lengthSeconds") or 999) > 60]

    # Parse view counts and sort descending so we download the highest-performing videos
    parsed = []
    for video in videos:
        view_count = (
            video.get("viewCountInt")
            or video.get("viewCount")
            or video.get("view_count")
            or 0
        )
        try:
            view_count = int(view_count)
        except (ValueError, TypeError):
            view_count = 0
        parsed.append((view_count, video))

    parsed.sort(key=lambda x: x[0], reverse=True)
    top_videos = [v for _, v in parsed[:num_results]]

    if parsed:
        top_views = parsed[0][0]
        bottom_views = parsed[min(num_results - 1, len(parsed) - 1)][0]
        print(
            f"  Sorted {len(parsed)} results by views — keeping top {len(top_videos)} "
            f"({bottom_views:,}–{top_views:,} views)",
            file=sys.stderr,
        )

    downloaded = []
    for i, video in enumerate(top_videos):
        thumbnail_url = (
            video.get("thumbnail")
            or video.get("thumbnailUrl")
            or video.get("thumbnail_url")
        )
        title = video.get("title", f"Video {i}")
        video_id = video.get("videoId") or video.get("video_id") or video.get("id", f"vid_{i}")
        view_count = (
            video.get("viewCountInt")
            or video.get("viewCount")
            or video.get("view_count")
            or 0
        )

        if not thumbnail_url:
            continue

        dest = output_dir / f"thumb_{i:02d}_{video_id}.jpg"
        try:
            img_resp = requests.get(thumbnail_url, timeout=10)
            if img_resp.status_code == 200 and len(img_resp.content) > 5_000:
                dest.write_bytes(img_resp.content)
                downloaded.append(
                    {
                        "path": str(dest),
                        "title": title,
                        "video_id": video_id,
                        "view_count": view_count,
                        "url": f"https://youtube.com/watch?v={video_id}",
                    }
                )
                views_str = f"{int(view_count):,}" if view_count else "unknown"
                print(f"  Downloaded ({views_str} views): {title[:50]}", file=sys.stderr)
        except Exception as e:
            print(f"  Skip '{title[:40]}': {e}", file=sys.stderr)

    return downloaded


def analyze_thumbnails(thumbnails: list[dict], topic: str) -> str:
    """Pass downloaded thumbnails to Gemini Vision for competitive analysis."""
    gemini_api_key = os.environ.get("GEMINI_API_KEY")
    if not gemini_api_key:
        print("  ERROR: GEMINI_API_KEY not set in .env", file=sys.stderr)
        sys.exit(1)

    client = genai.Client(api_key=gemini_api_key)

    if not thumbnails:
        return "No thumbnails found. Proceed without niche research."

    parts: list = [
        types.Part.from_text(text=(
            f'Analyze these YouTube thumbnails from top videos about: "{topic}"\n\n'
            "Extract actionable insights on:\n"
            "1. COLOR PALETTE — what colors dominate this niche?\n"
            "2. TEXT — typical font weight, size, placement, and phrasing patterns\n"
            "3. FACES & EMOTION — are faces common? what expressions?\n"
            "4. LAYOUT — how is the thumbnail composed (text left/right, person placement)?\n"
            "5. LOGOS & BRAND MARKS — what logos, icons, or brand marks appear? (e.g. tool logos, company logos, platform icons) Which ones are most common?\n"
            "6. VISUAL ELEMENTS — what diagrams, charts, screenshots, UI mockups, graphics, arrows, callout boxes, or other non-text visual elements appear? What role do they play?\n"
            "7. STAND-OUT STRATEGY — given everything above, what visual approach would be contrarian and get more clicks? What's missing from this niche?\n\n"
            "Be specific and concise. Format as numbered sections."
        ))
    ]

    for thumb in thumbnails[:5]:
        try:
            img_bytes = Path(thumb["path"]).read_bytes()
            parts.append(types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg"))
            views = f"{thumb['view_count']:,}" if thumb.get("view_count") else "unknown"
            parts.append(types.Part.from_text(text=f'↑ "{thumb["title"]}" ({views} views)'))
        except Exception as e:
            print(f"  Could not include {thumb['path']}: {e}", file=sys.stderr)

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=parts,
    )

    return response.text


def main():
    parser = argparse.ArgumentParser(description="Search YouTube for thumbnail examples")
    parser.add_argument("topic", help="Video topic to search")
    parser.add_argument("--output", required=True, help="Directory to save thumbnails")
    parser.add_argument("--num-results", type=int, default=6)
    args = parser.parse_args()

    output_dir = Path(args.output)
    thumbnails = search_youtube(args.topic, output_dir, args.num_results)
    print(f"\n  Downloaded {len(thumbnails)} thumbnails.\n", file=sys.stderr)

    print("Analyzing thumbnails with Gemini Vision...\n", file=sys.stderr)
    insights = analyze_thumbnails(thumbnails, args.topic)

    (output_dir / "analysis.txt").write_text(insights)
    print(insights)


if __name__ == "__main__":
    main()
