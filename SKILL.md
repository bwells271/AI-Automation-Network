---
name: viral-content-ideas
description: Generates a research-backed viral content playbook for a creator in any niche — pulls recent niche news (last 7-30 days) AND currently-trending YouTube videos (bucketed into short-form <60s and long-form ≥60s), then produces short-form video ideas, long-form video ideas, email newsletter angles, and honest positioning-shift recommendations. Uses the creator's ICP (Ideal Customer Profile) as a filter so every idea is grounded in what that specific audience actually cares about — not just what got views in the broader niche. News drives the "what to make this week" layer; YouTube data drives the "what format is working" layer; ICP drives the "would my audience actually care?" filter. Triggers whenever a creator asks for content ideas, video ideas, "what should I post about", trending topics in a niche, newsletter topics, content strategy, a content calendar, viral hooks, news reactions, or what's working right now on YouTube/Shorts. Use this skill even if the user doesn't say the word "viral" — any request for niche-specific content ideas grounded in current news and trending video data should trigger it.
---

# Viral Content Ideas

A skill that turns a creator's niche + ICP + content angle into a concrete, research-backed set of ideas grounded in what's actually trending on YouTube right now. The ICP is the key differentiator: a 3M-view video about a celebrity debate is noise if the creator's audience is practitioners who want to automate their workflow. The skill filters for what the *right* viewer would click — not what the broadest possible audience watched.

## What you (Claude) produce

One markdown report saved to `skills/viral-content-ideas/.tmp/viral-content-ideas-<niche-slug>-<YYYY-MM-DD>.md` containing, in this order:

1. **Breaking news in the niche** — a list of the top 10-15 news items from the last 7-14 days. For each: headline, source, date, one-line "why it matters to the ICP" summary, and link. Sorted by recency. Filter out news the ICP would scroll past — only include stories that a person matching the ICP would find directly useful or actionable.
2. **Trending videos in the niche** — two tables (short-form <60s, long-form ≥60s), sorted by views, with title, channel, views, duration, published date, and link. Flag each video with an ICP relevance note: **✓ ICP match** (the ICP would watch this), **~ partial** (adjacent but not core), or **✗ skip** (general audience, not ICP). Keep ✗-flagged videos in the table as data, but don't base ideas on them.
3. **Short-form video ideas** — 7-10 ideas. Each has: hook (one line the hook would actually say), premise, the specific news item OR trending video it rides, and the format. Every idea must pass the ICP test: "Would someone who [ICP description] click this and finish watching it?"
4. **Long-form video ideas** — 5-7 ideas with the same structure plus a rough outline (3-5 bullet beats). Same ICP test applies.
5. **Email newsletter ideas** — 5-7 subject-line + angle pairs. Each grounded in a news item or trend. Subject lines should speak directly to the ICP's goals (saving time, making money, learning a tool) — not to the general niche audience.
6. **Positioning & strategy opportunities** — 3-5 honest observations. Focus on what content the ICP is clearly searching for but not finding in the trending data. Be direct, not rude — frame observations, not judgments.

Each idea must cite a specific news item or trending video AND pass the ICP filter. Ideas without grounding are banned. Ideas that are grounded but don't serve the ICP should be cut — high view counts from the wrong audience are not useful signal.

## Setup (one time, first run only)

1. The user needs a free YouTube Data API v3 key from <https://console.cloud.google.com/apis/credentials>.
2. Save it to the project's `.env` file as `YOUTUBE_API_KEY=...`. If `.env` doesn't exist, create it.
3. No Python packages required — both scripts use stdlib only.
4. The news fetcher uses Google News RSS and requires **no** API key.

If `YOUTUBE_API_KEY` is missing when you try to run the video fetcher, stop and walk the user through these steps before continuing. The news fetcher will still run fine without it, so if the user doesn't have a key yet, you can offer to proceed with news-only ideas as a first pass.

## Workflow

### Step 1 — Capture the niche, angle, and ICP

**Check for `skills/viral-content-ideas/config.yaml` first.** If it exists, read the niche, angle, and ICP from it and skip all questions — proceed immediately to Step 2. Confirm to the user in one line what config you loaded, e.g.: *"Using saved config: AI automation / ICP: AI agency builders and operators."*

If no config file exists, ask the creator three short questions together in plain language — don't send them one at a time:

1. **What's your niche?** (e.g. "AI automation", "home cooking on a budget", "indie game dev")
2. **What angle do you usually take?** Give examples tailored to their niche. For "AI automation" that might be: *"news & announcements, tool reviews, tutorials & how-tos, behind-the-scenes builds, opinion & commentary, or something else?"*
3. **Who is your ICP (ideal viewer)?** Ask: *"Describe the person you're making this for — their goals, what they want to get out of your content, and what they'd never click on."* Example answer: "People who want to use AI tools to automate tasks, save time, and make money — not developers, more like business owners and operators who are learning to use these tools."

The ICP answer is the most important filter in the whole workflow. If it's vague ("people interested in AI"), push back once: *"What do they want to do with AI specifically? What result are they after?"* A precise ICP answer is what separates useful ideas from generic ones.

Don't ask more than four questions total — three up front plus one clarifier if needed.

### Step 2 — Derive search keywords

From the niche + angle + ICP, generate **6-10 keyword phrases** that the ICP would actually search — not just what's popular in the niche broadly. The ICP lens matters here: a general audience might search "claude ai" but an ICP of "business owners who want to automate tasks" would search "claude code automation workflow" or "n8n ai agent tutorial."

Mix broad niche keywords with ICP-specific phrases. Examples for "AI automation / tool reviews / ICP: business operators who want to save time and make money":

- `claude code tutorial`, `n8n automation`, `ai workflow automation`, `claude code tips`, `ai tools save time`, `mcp server tutorial`, `automate business with ai`

Show the keyword list to the user in one line and say "running with these — say stop if any look off." Don't wait for confirmation unless they push back.

### Step 3 — Fetch news and trending videos

Run both fetchers. Kick them off back-to-back — they write to separate files and don't block each other. Always save the raw data so the report is reproducible.

**News (fresh signal, drives the "make this now" ideas):**

```bash
python skills/viral-content-ideas/scripts/fetch_recent_news.py \
  --keywords "<comma-separated keywords>" \
  --days 7 \
  --max-per-keyword 15 \
  --output skills/viral-content-ideas/.tmp/news-<niche-slug>.json
```

- `--days` — default 7. Use 3 for fast-moving niches (AI, crypto, politics). Use 14-30 for slower niches (cooking, fitness, finance explainers).
- Source is Google News RSS. No API key, no quota.

**Trending videos (format signal, drives the "how to frame it" ideas):**

```bash
python skills/viral-content-ideas/scripts/fetch_trending_youtube.py \
  --keywords "<comma-separated keywords>" \
  --days 30 \
  --max-per-keyword 15 \
  --output skills/viral-content-ideas/.tmp/trending-<niche-slug>.json
```

- `--days` — default 30 (longer than news because video SEO compounds). Use 14 for fast niches, 60 for evergreen.
- `--max-per-keyword` — 15 is the default. The script dedupes across keywords.
- `--region` — optional 2-letter country code (default `US`).

**If the YouTube script errors with a quota message**, explain that the free tier is 10,000 units/day and each run costs roughly `100 × num_keywords + num_videos` units. Suggest fewer keywords or waiting until tomorrow (quota resets at midnight Pacific). The news data alone is still enough to produce a useful report — offer that fallback.

**If news returns nothing**, the keywords may be too specific or contain punctuation Google News doesn't like. Rerun with broader keywords.

### Step 4 — Analyze, filter by ICP, and draft

Read both JSON files. Run the ICP filter pass first, before looking for patterns — this is what prevents you from recommending ideas that got millions of views from the wrong audience.

**ICP filter pass (do this before everything else):**

Ask yourself: *"Would a person who [ICP description] watch this to completion and feel it was worth their time?"* Apply this to every news item and every video in the data. Tag each:
- **✓ ICP match** — directly addresses their goals (saving time, automating tasks, learning a specific tool, making money with AI)
- **~ partial** — adjacent; the ICP might click it but it's not core to their goal
- **✗ skip** — general interest, entertainment, celebrity, politics, broad tech news with no practical angle for the ICP

High view counts do not override the ICP filter. A 4M-view video of a politician debating an AI chatbot is ✗ skip if the ICP is business operators who want to automate workflows — those views came from a completely different audience. Don't let it inflate your sense of what formats are working for *this* creator's audience.

**News file — look for (ICP-filtered):**
- Clustered stories that the ICP would find actionable (5+ articles about the same event = real story)
- Named tools, products, workflows that the ICP is already using or wants to use
- Surprising angles the ICP would share — the contrarian take, the "no one's covering this for practitioners" story
- Anything from the last 48-72 hours that's still rising and has practical implications

**Video file — look for (ICP-filtered):**
- Of the ✓ ICP-match videos: which formats dominate? (tutorials, build-alongs, "I tried X", "X tips")
- Which specific tools/workflows appear in multiple high-performing ✓ titles?
- What format is the ICP rewarding that the creator isn't doing yet?
- What's the gap? Topics with clear ICP demand but no strong video yet?

**Cross-reference:** the highest-leverage ideas sit at the intersection of a fresh news story + a proven ✓ ICP-match format. Example: news says "Anthropic released a multi-agent coordination framework"; ✓ trending videos show "build-along" tutorials doing 200k–400k for the ICP audience — idea becomes "I built a multi-agent Claude workflow using Anthropic's new framework (full build)."

**Then draft. Rules that matter:**

- **Every idea cites its source.** Link the specific news article or ✓ ICP-match video it's grounded in. No ungrounded ideas.
- **Every idea passes the ICP test.** Before including an idea, ask: "Would someone who [ICP description] click this title and finish watching?" If no, cut it — even if the underlying news or video got a lot of views.
- **News-driven ideas should note the shelf life.** A 3-day-old story is "this week"; a 2-week-old story is cooling. Flag it so the creator knows urgency.
- **Hooks are the hook they'd actually say.** Not a description — the literal opening line. "OpenAI just killed three of my favorite tools and I'm fine with it" not "a hook reacting to the OpenAI news."
- **Short-form ideas stay short-form.** A 45-second idea should be doable in 45 seconds. If it needs context, it's long-form.
- **Newsletter angles have subject lines.** Write the subject line, not just the topic. Subject lines should speak to the ICP's goals — "save time", "automate this", "make money with X" — not to the general tech audience.
- **Positioning recommendations are specific.** "You could shift toward agentic workflows" is too vague. "The top four ICP-relevant news stories this week are all about agent frameworks, and the ✓ ICP-match tutorials doing 200k–400k views are all build-alongs — your review format could absorb this by ending every review with a 90-second build demo" is specific.

If you want a wider palette of content shapes while drafting, read `references/idea_frameworks.md`.

### Step 5 — Save the report

Write the full markdown report to `skills/viral-content-ideas/.tmp/viral-content-ideas-<niche-slug>-<YYYY-MM-DD>.md`. Use today's date. Slugify the niche (lowercase, hyphens).

The report header must include the ICP so it's visible in the PDF and unambiguous when reviewing past reports:

```
# Viral Content Playbook — <Niche>

**Generated:** <YYYY-MM-DD>
**Niche:** <niche>
**ICP:** <one-sentence ICP description>
**Angle:** <content angle>
**Keywords searched:** `...`
**Data:** <X news articles (last Y days) · Z trending videos (last N days; A short-form, B long-form)>
```

### Step 6 — Export to PDF

After saving the markdown, run the PDF exporter. This produces a permanent, professionally formatted report in `skills/viral-content-ideas/reports/<YYYY-MM-DD>/<niche-slug>.pdf` — organized by date so the creator can look back on any day's research.

```bash
python3 skills/viral-content-ideas/scripts/export_pdf.py --input skills/viral-content-ideas/.tmp/viral-content-ideas-<niche-slug>-<YYYY-MM-DD>.md
```

The script auto-derives the output path from the filename. The `reports/` folder is permanent (not `.tmp/`) — it is never deleted between runs.

After both files are saved, show the user:
- The markdown path (`skills/viral-content-ideas/.tmp/`) — raw data, editable
- The PDF path (`skills/viral-content-ideas/reports/`) — permanent, shareable
- A one-paragraph summary of what you found (top pattern + one surprising signal)
- The top 3 ideas from the report

Don't paste the whole report into chat — it's long. Let them open the PDF.

## When the data is thin

If either fetcher returns fewer than ~10 items, the keywords are probably too narrow or the niche is small. Don't fabricate — instead:

1. Tell the user which source was thin (news, videos, or both).
2. Offer to rerun with broader keywords or a longer `--days` window.
3. If they want to proceed anyway, note in the report header that the data is limited, and lean on whichever source did return results. News-only or videos-only reports are still useful — just be explicit about the gap.

## Why this skill works

The trap with content-idea tools is generating plausible-sounding ideas with no grounding. This skill forces grounding on three axes: **what to talk about** (news), **how to frame it** (trending video formats), and **who it's actually for** (ICP filter). Every idea cites a specific article or video and passes an explicit ICP check, so the creator gets ideas they can actually use — not ideas that happened to go viral with a completely different audience.

News is the primary driver of viral content because it has a built-in reason to watch *now*. Trending video data is the secondary driver because it shows which formats are being rewarded this month. The ICP is the third driver — and the one most tools skip. A 4M-view video is useless signal if those 4M viewers don't overlap with your audience at all. Filtering trending data through the ICP before deriving format lessons is what makes the output actionable rather than generic.

The positioning section exists because creators often ask "what should I make?" when the better question is "what is my ICP searching for that I'm not covering?" Surfacing honest gaps between what the ICP wants and what exists in the trending data — without telling the creator to abandon their voice — is where the skill adds judgment on top of raw data.
