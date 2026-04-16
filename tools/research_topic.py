#!/usr/bin/env python3
"""
Research a carousel topic using Gemini with Google Search grounding.

Fetches real, accurate information about the topic from the web and saves a
structured research file that write_carousel_copy.py can use to write
factually correct slide content.

Usage:
    python tools/research_topic.py \
        --topic "Claude Code slash commands" \
        --angle "beginner tips and hidden features" \
        --output workspace/YYYY-MM-DD/<slug>/refs/topic_research.txt
"""

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv(Path(__file__).parent.parent / ".env")


def research_topic(topic: str, angle: str) -> str:
    gemini_api_key = os.environ.get("GEMINI_API_KEY")
    if not gemini_api_key:
        print("  ERROR: GEMINI_API_KEY not set in .env", file=sys.stderr)
        sys.exit(1)

    client = genai.Client(api_key=gemini_api_key)

    prompt = f"""You are researching factual, accurate information for an Instagram carousel about:

TOPIC: {topic}
ANGLE: {angle}

Search the web and return a structured research brief covering:

1. KEY FACTS & FEATURES
   - Real, specific features, commands, or concepts (with exact syntax where applicable)
   - No hallucinated or made-up commands — only include what actually exists

2. SPECIFIC TIPS & TRICKS
   - Concrete, actionable techniques that practitioners actually use
   - Include exact command syntax, prompt patterns, or workflow steps

3. COMMON MISTAKES OR MISCONCEPTIONS
   - What most beginners get wrong
   - What intermediate users overlook

4. QUOTABLE STATS OR CLAIMS
   - Any real data points, benchmarks, or widely cited claims in this space

5. WHAT'S CHANGED RECENTLY
   - New features, updates, or shifts that would be surprising or newsworthy

Format as plain text with clear section headers. Be specific — vague generalities are useless for carousel copy. Every fact should be something a creator could put directly on a slide."""

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            tools=[types.Tool(google_search=types.GoogleSearch())],
        ),
    )

    return response.text or ""


def main():
    parser = argparse.ArgumentParser(description="Research a topic using Gemini + Google Search")
    parser.add_argument("--topic", required=True, help="The subject to research (e.g. 'Claude Code slash commands')")
    parser.add_argument("--angle", default="tips, tricks, and hidden features", help="The editorial angle or focus")
    parser.add_argument("--output", required=True, help="Path to save the research text file")
    args = parser.parse_args()

    print(f"  Searching the web for: {args.topic}", file=sys.stderr)
    research = research_topic(args.topic, args.angle)

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(research)

    print(f"  Saved research: {out_path}", file=sys.stderr)
    print(research)


if __name__ == "__main__":
    main()
