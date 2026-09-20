"""Simple file-based cache for GitHub repo data."""

import json
import os
import time

CACHE_DIR = os.path.join(os.path.dirname(__file__), ".cache")
DEFAULT_TTL_SECONDS = 60 * 60  # 1 hour


def _cache_path(owner: str, repo: str) -> str:
    os.makedirs(CACHE_DIR, exist_ok=True)
    safe_name = f"{owner}__{repo}".replace("/", "_")
    return os.path.join(CACHE_DIR, f"{safe_name}.json")


def get_cached(owner: str, repo: str, ttl_seconds: int = DEFAULT_TTL_SECONDS):
    path = _cache_path(owner, repo)
    if not os.path.exists(path):
        return None
    age = time.time() - os.path.getmtime(path)
    if age > ttl_seconds:
        return None
    try:
        with open(path, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return None


def set_cached(owner: str, repo: str, context: dict) -> None:
    path = _cache_path(owner, repo)
    try:
        with open(path, "w") as f:
            json.dump(context, f)
    except OSError:
        pass