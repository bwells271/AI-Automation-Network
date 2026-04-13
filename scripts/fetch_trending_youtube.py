#!/usr/bin/env python3
"""Fetch high-view YouTube videos for a list of niche keywords and bucket them
into short-form (<60s) and long-form (>=60s).

Usage:
  python fetch_trending_youtube.py \
      --keywords "ai agents,claude code,n8n" \
      --days 30 \
      --max-per-keyword 15 \
      --output .tmp/trending.json

Reads YOUTUBE_API_KEY from the environment (or from a .env file in the current
working directory or any parent directory).

Stdlib only — no pip install needed.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

API_BASE = "https://www.googleapis.com/youtube/v3"
ISO_DURATION_RE = re.compile(
    r"^PT(?:(?P<h>\d+)H)?(?:(?P<m>\d+)M)?(?:(?P<s>\d+)S)?$"
)


def load_dotenv_into_environ() -> None:
    """Walk up from cwd looking for a .env file and load KEY=VALUE lines."""
    cwd = Path.cwd().resolve()
    for parent in [cwd, *cwd.parents]:
        env_path = parent / ".env"
        if env_path.is_file():
            for raw in env_path.read_text().splitlines():
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, value = line.partition("=")
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                os.environ.setdefault(key, value)
            return


def http_get_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise SystemExit(
            f"YouTube API error (HTTP {e.code}): {body}\n"
            "If this is a quota error, wait until midnight Pacific or reduce keywords."
        ) from e


def parse_iso_duration(iso: str) -> int:
    """Return duration in seconds from an ISO 8601 duration like PT1M30S."""
    m = ISO_DURATION_RE.match(iso or "")
    if not m:
        return 0
    h = int(m.group("h") or 0)
    mi = int(m.group("m") or 0)
    s = int(m.group("s") or 0)
    return h * 3600 + mi * 60 + s


def search_keyword(
    keyword: str, api_key: str, published_after: str, max_results: int, region: str
) -> list[str]:
    """Return a list of videoIds for the top-viewed videos matching the keyword."""
    params = {
        "key": api_key,
        "q": keyword,
        "part": "snippet",
        "type": "video",
        "order": "viewCount",
        "maxResults": min(max_results, 50),
        "publishedAfter": published_after,
        "regionCode": region,
        "relevanceLanguage": "en",
    }
    url = f"{API_BASE}/search?{urllib.parse.urlencode(params)}"
    data = http_get_json(url)
    return [item["id"]["videoId"] for item in data.get("items", []) if item.get("id", {}).get("videoId")]


def fetch_video_details(video_ids: list[str], api_key: str) -> list[dict]:
    """Batch-fetch contentDetails + statistics + snippet for a list of video IDs."""
    out: list[dict] = []
    for i in range(0, len(video_ids), 50):
        batch = video_ids[i : i + 50]
        params = {
            "key": api_key,
            "id": ",".join(batch),
            "part": "snippet,contentDetails,statistics",
        }
        url = f"{API_BASE}/videos?{urllib.parse.urlencode(params)}"
        data = http_get_json(url)
        out.extend(data.get("items", []))
    return out


def shape_video(item: dict, source_keywords: set[str]) -> dict:
    snippet = item.get("snippet", {})
    stats = item.get("statistics", {})
    content = item.get("contentDetails", {})
    duration_s = parse_iso_duration(content.get("duration", ""))
    vid = item["id"]
    description = snippet.get("description", "") or ""
    return {
        "video_id": vid,
        "title": snippet.get("title", ""),
        "channel": snippet.get("channelTitle", ""),
        "channel_id": snippet.get("channelId", ""),
        "published_at": snippet.get("publishedAt", ""),
        "duration_seconds": duration_s,
        "views": int(stats.get("viewCount", 0) or 0),
        "likes": int(stats.get("likeCount", 0) or 0),
        "comments": int(stats.get("commentCount", 0) or 0),
        "url": f"https://www.youtube.com/watch?v={vid}",
        "description_snippet": description[:280],
        "matched_keywords": sorted(source_keywords),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keywords", required=True, help="Comma-separated keyword phrases")
    parser.add_argument("--days", type=int, default=30, help="Lookback window in days (default 30)")
    parser.add_argument("--max-per-keyword", type=int, default=15, help="Max videos per keyword (default 15)")
    parser.add_argument("--region", default="US", help="Two-letter region code (default US)")
    parser.add_argument("--output", required=True, help="Path to write JSON output")
    parser.add_argument("--short-threshold", type=int, default=60, help="Short-form cutoff in seconds (default 60)")
    args = parser.parse_args()

    load_dotenv_into_environ()
    api_key = os.environ.get("YOUTUBE_API_KEY")
    if not api_key:
        print("ERROR: YOUTUBE_API_KEY not found in environment or .env file.", file=sys.stderr)
        print("Get one at https://console.cloud.google.com/apis/credentials", file=sys.stderr)
        return 2

    keywords = [k.strip() for k in args.keywords.split(",") if k.strip()]
    if not keywords:
        print("ERROR: no keywords provided", file=sys.stderr)
        return 2

    published_after = (
        datetime.now(timezone.utc) - timedelta(days=args.days)
    ).strftime("%Y-%m-%dT%H:%M:%SZ")

    # Collect (video_id -> set of keywords that surfaced it)
    id_to_keywords: dict[str, set[str]] = {}
    for kw in keywords:
        print(f"Searching '{kw}'...", file=sys.stderr)
        ids = search_keyword(kw, api_key, published_after, args.max_per_keyword, args.region)
        for vid in ids:
            id_to_keywords.setdefault(vid, set()).add(kw)

    if not id_to_keywords:
        print("No videos found. Try broader keywords or a longer --days window.", file=sys.stderr)

    print(f"Fetching details for {len(id_to_keywords)} unique videos...", file=sys.stderr)
    items = fetch_video_details(list(id_to_keywords.keys()), api_key)

    shaped = [shape_video(it, id_to_keywords.get(it["id"], set())) for it in items]

    short = sorted(
        [v for v in shaped if 0 < v["duration_seconds"] < args.short_threshold],
        key=lambda v: v["views"],
        reverse=True,
    )
    long_ = sorted(
        [v for v in shaped if v["duration_seconds"] >= args.short_threshold],
        key=lambda v: v["views"],
        reverse=True,
    )

    result = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "params": {
            "keywords": keywords,
            "days": args.days,
            "max_per_keyword": args.max_per_keyword,
            "region": args.region,
            "short_threshold_seconds": args.short_threshold,
            "published_after": published_after,
        },
        "counts": {
            "unique_videos": len(shaped),
            "short_form": len(short),
            "long_form": len(long_),
        },
        "short_form": short,
        "long_form": long_,
    }

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, indent=2, ensure_ascii=False))
    print(
        f"Wrote {output_path} — {len(short)} short-form, {len(long_)} long-form.",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
