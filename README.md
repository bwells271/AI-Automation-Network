# Viral Content Ideas — Claude Code Skill

A Claude Code skill that turns a creator's niche, angle, and ICP (Ideal Customer Profile) into a research-backed content playbook — grounded in what's actually trending on YouTube and breaking in the news right now.

Every idea cites a specific news article or trending video and passes an explicit ICP filter. No generic ideas. No ungrounded recommendations.

## What it produces

A markdown report + professionally formatted PDF containing:

- **Breaking news** — top 10–15 stories from the last 7–14 days, filtered for ICP relevance
- **Trending videos** — short-form (<60s) and long-form (≥60s) tables with ICP relevance tags
- **7–10 short-form video ideas** — each with a hook, premise, source, and format
- **5–7 long-form video ideas** — same structure plus a 3–5 beat outline
- **5–7 email newsletter angles** — subject line + angle, ICP-targeted
- **3–5 positioning observations** — honest gaps between what the ICP wants and what exists

Output lands in `skills/viral-content-ideas/reports/<YYYY-MM-DD>/<niche>.pdf`.

## Prerequisites

- Python 3.8+
- [reportlab](https://pypi.org/project/reportlab/) for PDF export: `pip install reportlab`
- A free [YouTube Data API v3 key](https://console.cloud.google.com/apis/credentials) (10,000 units/day free tier)
- No other API keys required — news comes from Google News RSS

## Installation

1. Copy the `viral-content-ideas/` folder into your project's `skills/` directory:

   ```
   your-project/
   └── skills/
       └── viral-content-ideas/
   ```

2. Copy `.env.example` to `.env` in your project root and add your YouTube API key:

   ```
   YOUTUBE_API_KEY=your_key_here
   ```

3. Add `.env` and `skills/viral-content-ideas/.tmp/` to your `.gitignore`.

## Usage

Once installed, just ask Claude:

> "Give me viral content ideas for [your niche]"
> "What should I post about this week for [your audience]?"
> "What's trending in [niche] that I should make a video about?"

Claude reads `SKILL.md`, asks three quick questions (niche, angle, ICP), fetches live data, and produces the report automatically.

## File structure

```
viral-content-ideas/
├── SKILL.md                  # Full workflow instructions for Claude
├── README.md                 # This file
├── .env.example              # Environment variable template
├── .gitignore
├── scripts/
│   ├── fetch_recent_news.py  # Google News RSS fetcher (no API key)
│   ├── fetch_trending_youtube.py  # YouTube Data API v3 fetcher
│   └── export_pdf.py         # Markdown → PDF exporter
├── references/
│   └── idea_frameworks.md    # Content format patterns for idea generation
├── .tmp/                     # Scratch space — raw JSON + markdown (gitignored)
└── reports/                  # Final PDFs organized by date (gitignored)
```

## How it works

The skill combines three data layers:

1. **News** (Google News RSS) — drives "make this now" urgency
2. **Trending YouTube videos** (YouTube Data API) — drives format and framing decisions
3. **ICP filter** — every piece of data and every idea is evaluated against the creator's specific audience before it makes it into the report

High view counts don't override the ICP filter. A 4M-view video from the wrong audience is noise. The skill is designed to surface what *your* audience would actually watch — not what went viral broadly.
