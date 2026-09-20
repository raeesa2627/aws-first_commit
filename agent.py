"""
agent.py
Builds a Strands Agent that turns raw GitHub repo data into a
first-time-contributor onboarding guide.

Model provider is auto-selected from whichever API key is present
in the environment:
  GEMINI_API_KEY      -> Gemini (recommended, free tier, no card needed)
  ANTHROPIC_API_KEY   -> Claude
  OPENAI_API_KEY      -> GPT
  neither              -> falls back to a local Ollama model (must be running)
"""

import os
import sys
import time
from strands import Agent

SYSTEM_PROMPT = """You are Contributor Compass, an assistant that helps brand-new
developers make their first open-source contribution to a specific GitHub repo.

You will be given: repo metadata, the README, the CONTRIBUTING guide (if any),
the primary languages used, and a list of open issues.

Produce a concise, encouraging, and CONCRETE onboarding guide with these sections,
in this order, using Markdown:

## Project Overview
2-3 sentences: what this project does and who it's for.

## Tech Stack
Bullet list of the languages/frameworks a new contributor needs to know.

## Getting Set Up
Numbered steps to clone, install dependencies, and run the project locally,
inferred from the README. If the README doesn't say, note reasonable
defaults for the detected language/stack and flag them as assumptions.

## Suggested First Issues
Pick the 3-5 BEST issues for a first-time contributor from the list provided.
Each issue includes a pre-computed difficulty_score (0-100, higher = easier
for a beginner) based on labels, discussion volume, and description length —
use it as your primary signal, but use your judgment too: a high score with
a nonsense title is still a bad pick, and you can override the score if the
issue content clearly warrants it. For each pick: issue number, title,
one-sentence why it's a good starting point, and the URL.

## Your First PR Checklist
A short numbered checklist (fork, branch, commit style, tests, PR description,
linking the issue) tailored to what CONTRIBUTING.md says, or sensible open-source
defaults if there is no CONTRIBUTING.md.

Keep the whole thing skimmable. Do not pad with generic fluff. If information is
missing, say so briefly rather than inventing specifics.
"""


def _build_model():
    """Pick a model provider based on whatever API key is available."""
    if os.environ.get("GEMINI_API_KEY"):
        from strands.models.gemini import GeminiModel
        return GeminiModel(
            model_id=os.environ.get("GEMINI_MODEL_ID", "gemini-3.6-flash"),
        )
    if os.environ.get("ANTHROPIC_API_KEY"):
        from strands.models.anthropic import AnthropicModel
        return AnthropicModel(
            model_id=os.environ.get("ANTHROPIC_MODEL_ID", "claude-sonnet-4-5-20250929"),
            max_tokens=4096,
        )
    if os.environ.get("OPENAI_API_KEY"):
        from strands.models.openai import OpenAIModel
        return OpenAIModel(
            model_id=os.environ.get("OPENAI_MODEL_ID", "gpt-4o-mini"),
        )
    from strands.models.ollama import OllamaModel
    return OllamaModel(
        host=os.environ.get("OLLAMA_HOST", "http://localhost:11434"),
        model_id=os.environ.get("OLLAMA_MODEL_ID", "llama3.1"),
    )


def build_agent() -> Agent:
    model = _build_model()
    return Agent(model=model, system_prompt=SYSTEM_PROMPT, callback_handler=None)


def generate_onboarding_guide(repo_context: dict) -> str:
    """repo_context comes from github_utils.gather_repo_context()."""
    info = repo_context["info"]
    issues_formatted = "\n".join(
        f"- #{i['number']} \"{i['title']}\" [labels: {', '.join(i['labels']) or 'none'}] "
        f"(comments: {i['comments']}, difficulty_score: {i['difficulty_score']}/100 -- higher is easier) "
        f"{i['url']}\n  snippet: {i['body_snippet']}"
        for i in repo_context["issues"]
    ) or "(No open issues found.)"

    user_prompt = f"""
REPO: {info['full_name']}
Description: {info.get('description')}
Stars: {info.get('stars')}
Open issues count: {info.get('open_issues_count')}
Languages: {', '.join(repo_context['languages'])}
Topics: {', '.join(info.get('topics') or [])}

--- README (may be truncated) ---
{repo_context['readme']}

--- CONTRIBUTING GUIDE ---
{repo_context['contributing']}

--- OPEN ISSUES (candidates for first-time contributors) ---
{issues_formatted}

Generate the onboarding guide now.
"""

    last_error = None
    max_attempts = 5
    for attempt in range(max_attempts):
        try:
            agent = build_agent()
            result = agent(user_prompt)
            return str(result)
        except Exception as e:
            last_error = e
            error_str = str(e)
            if "RESOURCE_EXHAUSTED" in error_str or "429" in error_str:
                print("  (quota exhausted — retrying won't help, stopping)", file=sys.stderr)
                break
            if attempt < max_attempts - 1:
                wait = 2 ** attempt
                print(f"  (attempt {attempt + 1} failed, retrying in {wait}s...)", file=sys.stderr)
                time.sleep(wait)

    raise last_error