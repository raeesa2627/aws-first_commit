"""
github_utils.py
Fetches public repo data (README, open issues, languages, contributing guide)
using the unauthenticated GitHub REST API.

NOTE: Without a token, GitHub rate-limits you to 60 requests/hour per IP.
That's plenty for a single repo lookup (this uses ~4-6 calls), but if you
hit a 403 rate-limit error, wait an hour or add a GITHUB_TOKEN to .env
and the code below will pick it up automatically.
"""

import base64
import os
import re
import requests

GITHUB_API = "https://api.github.com"


def _headers():
    """Use a token if one happens to be set in the environment, else go unauthenticated."""
    token = os.environ.get("GITHUB_TOKEN")
    headers = {
        "Accept": "application/vnd.github+json",
        # GitHub's API rejects unauthenticated requests with no User-Agent
        "User-Agent": "contributor-compass-hackathon-project",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def parse_repo_url(url_or_slug: str):
    """Accepts 'owner/repo' or a full github.com URL and returns (owner, repo)."""
    url_or_slug = url_or_slug.strip().rstrip("/")
    match = re.search(r"github\.com/([^/]+)/([^/]+?)(?:\.git)?$", url_or_slug)
    if match:
        return match.group(1), match.group(2)
    if "/" in url_or_slug:
        owner, repo = url_or_slug.split("/", 1)
        return owner, repo
    raise ValueError(
        f"Could not parse '{url_or_slug}'. Use 'owner/repo' or a full GitHub URL."
    )


def get_repo_info(owner: str, repo: str) -> dict:
    resp = requests.get(f"{GITHUB_API}/repos/{owner}/{repo}", headers=_headers(), timeout=15)
    resp.raise_for_status()
    data = resp.json()
    return {
        "full_name": data.get("full_name"),
        "description": data.get("description"),
        "stars": data.get("stargazers_count"),
        "open_issues_count": data.get("open_issues_count"),
        "default_branch": data.get("default_branch", "main"),
        "topics": data.get("topics", []),
    }


def get_languages(owner: str, repo: str) -> list:
    resp = requests.get(f"{GITHUB_API}/repos/{owner}/{repo}/languages", headers=_headers(), timeout=15)
    resp.raise_for_status()
    return list(resp.json().keys())


def get_readme(owner: str, repo: str) -> str:
    resp = requests.get(f"{GITHUB_API}/repos/{owner}/{repo}/readme", headers=_headers(), timeout=15)
    if resp.status_code == 404:
        return "(No README found in this repo.)"
    resp.raise_for_status()
    content = resp.json().get("content", "")
    try:
        decoded = base64.b64decode(content).decode("utf-8", errors="replace")
    except Exception:
        decoded = "(Could not decode README.)"
    # Trim so we don't blow up the prompt on huge READMEs
    return decoded[:6000]


def get_contributing_guide(owner: str, repo: str) -> str:
    for path in ["CONTRIBUTING.md", ".github/CONTRIBUTING.md", "docs/CONTRIBUTING.md"]:
        resp = requests.get(
            f"{GITHUB_API}/repos/{owner}/{repo}/contents/{path}",
            headers=_headers(),
            timeout=15,
        )
        if resp.status_code == 200:
            content = resp.json().get("content", "")
            try:
                return base64.b64decode(content).decode("utf-8", errors="replace")[:4000]
            except Exception:
                pass
    return "(No CONTRIBUTING guide found.)"


def get_open_issues(owner: str, repo: str, limit: int = 25) -> list:
    """Fetch open issues, preferring ones labeled good-first-issue / help-wanted."""
    issues = []
    for label in ["good first issue", "good-first-issue", "help wanted", "help-wanted"]:
        resp = requests.get(
            f"{GITHUB_API}/repos/{owner}/{repo}/issues",
            headers=_headers(),
            params={"state": "open", "labels": label, "per_page": 10},
            timeout=15,
        )
        if resp.status_code == 200:
            for issue in resp.json():
                if "pull_request" not in issue:
                    issues.append(_slim_issue(issue))
        if len(issues) >= limit:
            break

    # Top up with general open issues if we don't have enough labeled candidates.
    if len(issues) < 5:
        resp = requests.get(
            f"{GITHUB_API}/repos/{owner}/{repo}/issues",
            headers=_headers(),
            params={"state": "open", "sort": "comments", "direction": "asc", "per_page": limit},
            timeout=15,
        )
        if resp.status_code == 200:
            for issue in resp.json():
                if "pull_request" not in issue:
                    issues.append(_slim_issue(issue))

    # De-dupe by issue number
    seen = set()
    unique = []
    for issue in issues:
        if issue["number"] not in seen:
            seen.add(issue["number"])
            unique.append(issue)
    return unique[:limit]


def _slim_issue(issue: dict) -> dict:
    body = issue.get("body") or ""
    return {
        "number": issue.get("number"),
        "title": issue.get("title"),
        "labels": [l["name"] for l in issue.get("labels", [])],
        "comments": issue.get("comments", 0),
        "url": issue.get("html_url"),
        "body_snippet": body[:400],
        "body_length": len(body),
        "difficulty_score": _score_difficulty(issue, body),
    }


def _score_difficulty(issue: dict, body: str) -> float:
    """Heuristic 'good first issue' score — higher is easier/better for a first-time contributor."""
    score = 50.0

    label_names = [l.get("name", "").lower() for l in issue.get("labels", [])]
    if any("good first issue" in l or "good-first-issue" in l for l in label_names):
        score += 30
    if any("help wanted" in l or "help-wanted" in l for l in label_names):
        score += 15
    if any(bad in l for l in label_names for bad in ["breaking", "rfc", "discussion", "design", "epic"]):
        score -= 25

    comments = issue.get("comments", 0)
    if comments == 0:
        score += 5
    elif comments <= 3:
        score += 10
    elif comments <= 8:
        score += 0
    else:
        score -= 15

    body_len = len(body)
    if body_len == 0:
        score -= 10
    elif body_len < 100:
        score -= 5
    elif body_len <= 800:
        score += 10
    else:
        score -= 5

    return round(score, 1)


def gather_repo_context(owner: str, repo: str) -> dict:
    """One call to pull everything the agent needs."""
    context = {
        "info": get_repo_info(owner, repo),
        "languages": get_languages(owner, repo),
        "readme": get_readme(owner, repo),
        "contributing": get_contributing_guide(owner, repo),
        "issues": get_open_issues(owner, repo),
    }
    context["issues"].sort(key=lambda i: i["difficulty_score"], reverse=True)
    return context


def gather_repo_context(owner: str, repo: str) -> dict:
    """One call to pull everything the agent needs."""
    return {
        "info": get_repo_info(owner, repo),
        "languages": get_languages(owner, repo),
        "readme": get_readme(owner, repo),
        "contributing": get_contributing_guide(owner, repo),
        "issues": get_open_issues(owner, repo),
    }
