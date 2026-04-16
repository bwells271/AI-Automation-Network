#!/usr/bin/env python3
"""
Propose 3–5 distinct Instagram carousel concepts for a niche.

Grounds concepts in competitive research (from search_ig_examples.py) and matches
the CTA to the user's funnel goal. Each concept uses one of three frameworks:
PAS, Tutorial, or Data-Driven.

Usage:
    python tools/propose_carousel_ideas.py \
        --niche "AI productivity for founders" \
        --cta-goal engagement \
        --research workspace/YYYY-MM-DD/<slug>/refs/ig/analysis.txt \
        [--num-ideas 4] \
        [--output workspace/YYYY-MM-DD/<slug>/ideas.json]
"""

import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from google import genai

load_dotenv(Path(__file__).parent.parent / ".env")

CTA_GOAL_GUIDANCE = {
    "engagement": (
        "Drive comments and DMs. Example CTA: \"Comment 'GUIDE' and I'll DM the full checklist.\""
    ),
    "saves": (
        "Drive saves. Example CTA: \"Save this for your next launch.\" The content must be reference-worthy."
    ),
    "leads": (
        "Drive off-platform lead capture. Example CTA: \"Link in bio to download the free checklist.\""
    ),
    "sales": (
        "Drive purchase intent. Example CTA: \"Tap the product tag to shop\" or \"DM SHOP to get 15% off.\""
    ),
}


def build_prompt(niche: str, cta_goal: str, research: str, num_ideas: int) -> str:
    cta_note = CTA_GOAL_GUIDANCE.get(
        cta_goal.lower(),
        f"Use this CTA goal exactly as the user described: {cta_goal!r}.",
    )

    return f"""You are a top-tier Instagram carousel strategist.

Propose {num_ideas} DISTINCT carousel concepts for this creator.

NICHE: {niche}

CTA GOAL: {cta_goal}
GUIDANCE: {cta_note}

NICHE COMPETITIVE RESEARCH (use this to stand out — avoid what's overused, lean into what's missing):
---
{research.strip()}
---

RULES:
- Each concept MUST use one of exactly these three frameworks, and you must vary across concepts:
  * PAS — Problem / Agitate / Solve
  * Tutorial — Behind-the-scenes step-by-step
  * Data-Driven — Shocking stat → breakdown → actionable advice
- Hook (slide 1) must create an INFORMATION GAP. Pick ONE hook style per concept:
  * Promise a solution ("The 5 biggest mistakes killing your ROI")
  * Reveal a secret ("The 3-step process no one talks about")
  * Pointed question ("Are you making this mistake on every launch?")
  * Bold stat/claim ("We 10x'd our sales in 30 days. Here's how.")
- Concepts must be DIFFERENT angles on the niche — don't give 4 variations of the same idea.
- Every concept must be grounded in the research above (avoid overused patterns, lean into stand-out strategy).
- Hook copy ≤ 8 words. CTA copy ≤ 15 words. Body summary ≤ 30 words.

OUTPUT: Return ONLY valid JSON (no markdown fences, no commentary) in this exact schema:

{{
  "concepts": [
    {{
      "label": "A",
      "framework": "PAS" | "Tutorial" | "Data-Driven",
      "title": "<3–6 word internal title>",
      "hook_style": "promise" | "secret" | "question" | "claim",
      "hook_copy": "<slide 1 headline, ≤8 words>",
      "body_summary": "<1-2 sentences on how slides 2..N-1 develop the story, ≤30 words>",
      "cta_copy": "<final slide CTA copy, ≤15 words>",
      "why_stands_out": "<1 sentence on how this beats the niche's overused patterns>"
    }}
  ]
}}
"""


def propose(niche: str, cta_goal: str, research: str, num_ideas: int) -> dict:
    gemini_api_key = os.environ.get("GEMINI_API_KEY")
    if not gemini_api_key:
        print("  ERROR: GEMINI_API_KEY not set in .env", file=sys.stderr)
        sys.exit(1)

    client = genai.Client(api_key=gemini_api_key)

    prompt = build_prompt(niche, cta_goal, research, num_ideas)

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )

    text = (response.text or "").strip()
    # Strip markdown fences if present
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
        text = text.strip()

    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as e:
        print(f"  ERROR: Gemini returned non-JSON output: {e}", file=sys.stderr)
        print(f"  Raw response:\n{text}", file=sys.stderr)
        sys.exit(1)

    return parsed


def main():
    parser = argparse.ArgumentParser(description="Propose Instagram carousel concepts")
    parser.add_argument("--niche", required=True)
    parser.add_argument(
        "--cta-goal",
        required=True,
        help="engagement | saves | leads | sales | or custom text",
    )
    parser.add_argument("--research", required=True, help="Path to analysis.txt")
    parser.add_argument("--num-ideas", type=int, default=4)
    parser.add_argument("--output", help="Optional path to save ideas JSON")
    args = parser.parse_args()

    research_path = Path(args.research)
    research_text = research_path.read_text() if research_path.exists() else ""

    ideas = propose(args.niche, args.cta_goal, research_text, args.num_ideas)

    out_text = json.dumps(ideas, indent=2)
    print(out_text)

    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(out_text)
        print(f"\n  Saved: {args.output}", file=sys.stderr)


if __name__ == "__main__":
    main()
