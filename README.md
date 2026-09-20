# 🧭 Contributor Compass

**Making your first open-source contribution is intimidating. This agent fixes that.**

Paste any GitHub repo, and Contributor Compass reads its README, CONTRIBUTING
guide, and open issues, then generates a personalized onboarding guide: what
the project does, how to set it up locally, which 3-5 open issues are the
best fit for a first-time contributor (and why), and a checklist for your
first PR.

Built for the **First Commit** hackathon (Build It track) with the
[Strands Agents SDK](https://strandsagents.com) — runs entirely on your
machine, no AWS account required.

## Why

Hackathons like this one are literally called "First Commit" — but the
hardest part of a first commit isn't writing code, it's figuring out *where*
to start in a codebase you've never seen. This agent does that triage for you.

## Demo

```
python cli.py pallets/flask
```

Outputs a Markdown guide straight to your terminal (or to a file with `--out`).

There's also an optional Streamlit UI (`streamlit run app.py`) if you want
something more visual for a live demo.

## Setup

```bash
git clone <your-repo-url>
cd contributor-compass
python -m venv venv && source venv/bin/activate   # or venv\Scripts\activate on Windows
pip install -r requirements.txt
cp .env.example .env
```

Then edit `.env` and add **one** of:
- `ANTHROPIC_API_KEY` — get one at https://console.anthropic.com/settings/keys
- `OPENAI_API_KEY` — get one at https://platform.openai.com/api-keys

The agent auto-detects whichever key you've set.

### ⚠️ About GitHub's rate limit

Unauthenticated requests to the GitHub API are capped at **60/hour per IP**.
On shared hackathon wifi, that limit can already be gone before you even
start. Strongly recommended: generate a free token at
https://github.com/settings/tokens (no scopes needed, just a basic token)
and add it as `GITHUB_TOKEN` in `.env`. The code picks it up automatically —
zero code changes needed.

## How it works

1. `github_utils.py` — pulls repo metadata, README, CONTRIBUTING.md, and open
   issues (preferring `good-first-issue` / `help-wanted` labels) via GitHub's
   public REST API.
2. `agent.py` — feeds that context to a Strands Agent with a system prompt
   tuned to produce a structured, skimmable onboarding guide.
3. `cli.py` / `app.py` — thin interfaces on top (terminal or browser).

## What's next (if we had more than 5 hours)

- Cache repo fetches so re-running on the same repo is instant
- Rank issues by actual difficulty using issue comment sentiment/length
- One-click "create a fork + open a draft PR" via the GitHub API
- Support GitLab / non-GitHub repos

## License

MIT — built in 5 hours for First Commit, Bharat Builds Tour.
