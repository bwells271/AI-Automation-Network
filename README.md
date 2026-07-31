# Master Prompts Skill for Claude Code

A Claude Code skill that **interviews you, then drafts two ready-to-paste system prompts** for custom AI projects — a **Business Strategist** and a **Personal Strategist** — each loaded with deep, specific context so Claude or ChatGPT can advise on any business or life decision like an advisor who's known you for years.

The whole point is *context*. A generic "you are a business strategist" prompt gives generic advice. This skill runs the interview that earns real context, then compresses it into a prompt that stays useful across thousands of future conversations.

## What it does

1. You tell Claude you want to build your strategist prompts — business, personal, or both.
2. Claude runs a short, **adaptive interview** — business first (model, numbers, customers, goals, constraints, how hard you want to be pushed), then personal (values, goals, obstacles, the tone that lands for you). It skips anything it already knows and digs where answers are thin.
3. It drafts two system prompts, written *to the AI* in second person and dense with your real, specific context — not filler.
4. It saves them as `business-strategist.md` and `personal-strategist.md` and prints them ready to paste.
5. You paste each into a **Claude Project** or **ChatGPT custom project** — from then on, every chat in that project already knows your context. Just start asking.

---

## Install

### 1. Place into your Claude skills directory

```bash
git clone -b Master-Prompts-Skill <this-repo-url> ~/.claude/skills/master-prompts
```

(Or symlink the folder as `~/.claude/skills/master-prompts/`, or download from GitHub and drop it into your project in VS Code.)

**That's it — no dependencies, no API keys, no build step.** The skill is pure instructions plus reference templates.

---

## Quick start

Open Claude Code in any folder and tell Claude what you want:

> "Build my master prompts — a Business Strategist and a Personal Strategist."

Claude will:
1. Confirm which one(s) you want and how you'd like to run the interview
2. Ask a focused set of questions (business, then personal)
3. Draft both prompts from your answers, keeping them specific to you
4. Save them as `business-strategist.md` / `personal-strategist.md` and print them ready to paste

Then you install each into a project:

> Create a new project in Claude or ChatGPT → open its **custom instructions / system prompt** field → paste the matching file.

Re-run the skill anytime your business or life changes — the prompt is a living document, not a one-time setup.

---

## What's inside

| File | Purpose |
|---|---|
| `SKILL.md` | The skill — workflow, interview principles, and the quality bar for the finished prompts |
| `references/interview-guide.md` | The question bank (a map, not a script) for the business and personal interviews |
| `references/prompt-templates.md` | The section-by-section structure for each strategist prompt, plus Claude vs ChatGPT install notes |

---

## Why two separate strategists

- **Business Strategist** optimizes output — it knows your business and pushes you to make better calls, faster.
- **Personal Strategist** protects the operator — it knows your values, goals, and limits, and keeps health, relationships, and sustainability from quietly losing to the grind.

Kept apart, each stays sharp for its lane. Together they cover the whole picture.
