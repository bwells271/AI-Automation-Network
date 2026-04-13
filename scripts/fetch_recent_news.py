#!/usr/bin/env python3
"""Fetch recent news articles for a list of niche keywords via Google News RSS.

No API key required — uses Google's public news RSS feed.

Usage:
  python fetch_recent_news.py \
      --keywords "ai agents,claude,n8n automation" \
      --days 7 \
      --max-per-keyword 15 \
      --output .tmp/news.json

The `--days` flag maps to Google News's `when:Nd` query modifier. Values 1-30
work reliably; larger values may be ignored by Google.

Stdlib only — no pip install needed.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

RSS_BASE = "https://news.google.com/rss/search"
HTML_TAG_RE = re.compile(r"<[^>]+>")
WHITESPACE_RE = re.compile(r"\s+")


def http_get_bytes(url: str) -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; viral-content-ideas-skill/1.0)",
            "Accept": "application/rss+xml, application/xml, text/xml, */*",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


def clean_html(text: str) -> str:
    text = HTML_TAG_RE.sub(" ", text or "")
    text = WHITESPACE_RE.sub(" ", text).strip()
    return text


def parse_pub_date(raw: str) -> str:
    """Return an ISO 8601 timestamp, or the raw string if parsing fails."""
    try:
        dt = parsedate_to_datetime(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except (TypeError, ValueError):
        return raw or ""


def fetch_news_for_keyword(keyword: str, days: int, max_results: int) -> list[dict]:
    query = f"{keyword} when:{days}d"
    params = {
        "q": query,
        "hl": "en-US",
        "gl": "US",
        "ceid": "US:en",
    }
    url = f"{RSS_BASE}?{urllib.parse.urlencode(params)}"
    try:
        body = http_get_bytes(url)
    except Exception as e:
        print(f"  warning: fetch failed for '{keyword}': {e}", file=sys.stderr)
        return []

    try:
        root = ET.fromstring(body)
    except ET.ParseError as e:
        print(f"  warning: RSS parse failed for '{keyword}': {e}", file=sys.stderr)
        return []

    items: list[dict] = []
    for item in root.iter("item"):
        title_full = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub = parse_pub_date(item.findtext("pubDate") or "")
        description = clean_html(item.findtext("description") or "")
        source_el = item.find("source")
        source_name = (source_el.text or "").strip() if source_el is not None else ""

        # Google News titles are formatted as "Headline - Source".
        title = title_full
        if source_name and title_full.endswith(f" - {source_name}"):
            title = title_full[: -(len(source_name) + 3)].strip()

        items.append(
            {
                "title": title,
                "source": source_name,
                "published_at": pub,
                "url": link,
                "description": description[:400],
                "matched_keywords": [keyword],
            }
        )
        if len(items) >= max_results:
            break
    return items


def dedupe_and_merge(all_items: list[dict]) -> list[dict]:
    """Collapse duplicates by URL, merging matched_keywords."""
    by_url: dict[str, dict] = {}
    for item in all_items:
        key = item["url"] or f"{item['source']}::{item['title']}"
        if key in by_url:
            existing = by_url[key]
            merged = sorted(set(existing["matched_keywords"] + item["matched_keywords"]))
            existing["matched_keywords"] = merged
        else:
            by_url[key] = dict(item)
    return list(by_url.values())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keywords", required=True, help="Comma-separated keyword phrases")
    parser.add_argument("--days", type=int, default=7, help="Lookback window in days (default 7, max ~30)")
    parser.add_argument("--max-per-keyword", type=int, default=15, help="Max articles per keyword (default 15)")
    parser.add_argument("--output", required=True, help="Path to write JSON output")
    args = parser.parse_args()

    keywords = [k.strip() for k in args.keywords.split(",") if k.strip()]
    if not keywords:
        print("ERROR: no keywords provided", file=sys.stderr)
        return 2

    all_items: list[dict] = []
    for kw in keywords:
        print(f"Fetching news for '{kw}'...", file=sys.stderr)
        items = fetch_news_for_keyword(kw, args.days, args.max_per_keyword)
        all_items.extend(items)

    merged = dedupe_and_merge(all_items)
    # Sort newest first, with unknown dates at the end.
    def sort_key(item: dict):
        pub = item.get("published_at", "")
        return (0 if pub else 1, pub)

    merged.sort(key=sort_key, reverse=False)
    merged = sorted(merged, key=lambda x: x.get("published_at", ""), reverse=True)

    result = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "params": {
            "keywords": keywords,
            "days": args.days,
            "max_per_keyword": args.max_per_keyword,
            "source": "Google News RSS",
        },
        "counts": {
            "unique_articles": len(merged),
            "raw_results": len(all_items),
        },
        "articles": merged,
    }

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, indent=2, ensure_ascii=False))
    print(
        f"Wrote {output_path} — {len(merged)} unique articles from {len(all_items)} raw results.",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
