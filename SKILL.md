---
name: master-prompts
description: Interviews the user, then drafts two ready-to-paste system prompts for custom AI projects — a Business Strategist and a Personal Strategist — each loaded with deep personal context so Claude or ChatGPT can advise on any business or life request. Use this whenever the user wants to set up a Claude Project or ChatGPT custom project/GPT for their business or personal life, wants a "strategist," "advisor," or "co-founder" persona prompt, asks for custom instructions or a system prompt loaded with their own context, or says things like "help me build a project that actually knows my business" — even if they never say the words "master prompts."
---

# Master Prompts

This skill turns a short interview into **two portable system prompts** the user can paste into custom AI projects:

1. **Business Strategist** — knows their business inside out and advises on any business decision.
2. **Personal Strategist** — knows their life, values, and goals and advises on any personal decision.

The whole value is *context*. A generic "you are a business strategist" prompt produces generic advice. A prompt that knows the user's business model, numbers, customers, constraints, goals, and decision style produces advice that feels like it comes from a trusted advisor who has been in the room for years. The interview is how we earn that context, and the drafting is how we compress it into a system prompt that stays useful across thousands of future conversations.

## The workflow

1. **Orient.** Briefly tell the user what you're about to do: a short interview (business first, then personal — or whichever they prefer), then you'll hand them two prompts to paste into their Claude or ChatGPT projects. Ask which they want to build, or both. Let them steer the order.
2. **Interview** for the strategist(s) they want. Read `references/interview-guide.md` for the question bank and how to run the interview well.
3. **Draft** each system prompt. Read `references/prompt-templates.md` for the exact structure of each prompt and the platform notes.
4. **Deliver** — save the file(s) and show the prompt(s) in chat with paste instructions (see *Delivering the output* below).

Interview and drafting are the two halves that matter. Everything else is packaging.

## How to run the interview (the short version)

The full question bank lives in `references/interview-guide.md` — read it before you start asking. The principles that make or break this skill:

- **One question at a time, conversationally.** This is an interview, not a form. Ask, listen, then ask the natural next question. A single thoughtful follow-up ("what's actually blocking that?") is worth more than three canned questions.
- **Adapt, don't interrogate.** If an answer already covers a later question, skip it. If the user is brief and clearly wants to move fast, group a few low-stakes items into one message. If an answer is thin on something that will shape a lot of future advice (their real goal, their biggest constraint, how they make decisions), dig in.
- **Mine what you already know.** If earlier conversation, attached files, or project context already reveal parts of the business or person, don't re-ask — reflect it back to confirm ("Sounds like you're solo and mostly selling done-for-you automation builds — right?") and move on.
- **Go for the non-obvious.** The gold isn't the org chart, it's the things a great advisor knows that a stranger wouldn't: what the user secretly worries about, the constraint they keep bumping into, the goal underneath the goal, the kind of pushback they actually want vs. resent.
- **Confirm before drafting.** When you have enough, play back a compact summary of what you heard and ask if anything's missing or wrong. People remember the important thing right when they think it's over.

Aim for roughly 8–14 questions per strategist — enough to be rich, few enough to respect their time. Quality of follow-up beats quantity of questions.

## Delivering the output

Once you've drafted a prompt, do both of these:

**Save the file(s).** Write each prompt to the skill's output alongside wherever the user is working, using clear names:
- `business-strategist.md`
- `personal-strategist.md`

Default to writing them into a `master-prompts-output/` folder in the current working directory unless the user names another location. Tell the user the exact path.

**Show it in chat.** Print each finished prompt in a fenced code block so the user can copy it in one action, and follow it with a two-line "how to install this" note (see the platform notes in `references/prompt-templates.md`). If the user asked for both strategists, deliver them one after the other, each in its own code block, clearly headed.

## Quality bar for the finished prompts

Before you hand a prompt over, check it against these — this is what separates a prompt that gets used for a year from one that gets deleted after a day:

- **It reads as written *to* the AI, not *about* the user.** Second person, present tense, operative: "You are my business strategist. You know that I…" not "The user is a founder who…".
- **The context is specific and would be wrong for anyone else.** Real numbers, real product names, real constraints, the actual goal. If you could swap in a different founder's name and it'd still fit, it's too generic — go back to what you learned in the interview.
- **It tells the AI how to *behave*, not just what to know.** The best strategist prompts encode a working relationship: how much to push back, which frameworks to reach for, when to challenge vs. when to just execute, what "good advice" looks like to this particular person.
- **It has guardrails.** What the user does *not* want (empty validation, 20-option lists, hedging, ignoring their constraints) is often as valuable as what they do want.
- **It's dense but not bloated.** Every line should earn its place by changing the advice the AI would give. Cut anything that wouldn't.

Read `references/prompt-templates.md` for the section-by-section structure that delivers on this bar.
