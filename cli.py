#!/usr/bin/env python3
"""
Contributor Compass CLI

Usage:
    python cli.py <owner/repo or github URL> [--out guide.md]

Example:
    python cli.py facebook/react
    python cli.py https://github.com/pallets/flask --out flask_guide.md
"""

import argparse
import sys

from dotenv import load_dotenv

load_dotenv(override=True)

from github_utils import parse_repo_url, gather_repo_context  # noqa: E402
from agent import generate_onboarding_guide  # noqa: E402
from cache import get_cached, set_cached  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="Generate an open-source onboarding guide for a repo.")
    parser.add_argument("repo", help="'owner/repo' or a full github.com URL")
    parser.add_argument("--out", help="Write the guide to this file instead of stdout")
    parser.add_argument("--no-cache", action="store_true", help="Skip cache, force a fresh fetch from GitHub")
    args = parser.parse_args()

    try:
        owner, repo = parse_repo_url(args.repo)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    context = None if args.no_cache else get_cached(owner, repo)
    if context:
        print(f"Using cached data for {owner}/{repo} (use --no-cache to force refresh)...", file=sys.stderr)
    else:
        print(f"Fetching data for {owner}/{repo}...", file=sys.stderr)
        try:
            context = gather_repo_context(owner, repo)
        except Exception as e:
            print(f"Failed to fetch repo data: {e}", file=sys.stderr)
            sys.exit(1)
        set_cached(owner, repo, context)

    print(f"Found {len(context['issues'])} candidate issues. Generating guide...", file=sys.stderr)
    try:
        guide = generate_onboarding_guide(context)
    except Exception as e:
        print(f"Agent failed: {e}", file=sys.stderr)
        print(
            "Tip: make sure ANTHROPIC_API_KEY or OPENAI_API_KEY is set in your .env file.",
            file=sys.stderr,
        )
        sys.exit(1)

    if args.out:
        with open(args.out, "w") as f:
            f.write(guide)
        print(f"Guide written to {args.out}", file=sys.stderr)
    else:
        print(guide)


if __name__ == "__main__":
    main()
