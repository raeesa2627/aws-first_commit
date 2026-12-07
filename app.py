"""
FastAPI web app for Contributor Compass (Vercel-compatible entrypoint).

Run locally with:
    uvicorn app:app --reload
"""

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

load_dotenv()

from agent import generate_onboarding_guide  # noqa: E402
from cache import get_cached, set_cached  # noqa: E402
from github_utils import gather_repo_context, parse_repo_url  # noqa: E402

app = FastAPI(title="Contributor Compass")


class GenerateRequest(BaseModel):
    repo: str
    no_cache: bool = False


HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Contributor Compass</title>
  <style>
    :root {
      --bg: #0d1117;
      --surface: #161b22;
      --border: #30363d;
      --text: #e6edf3;
      --muted: #8b949e;
      --accent: #2f81f7;
      --accent-hover: #388bfd;
      --danger: #f85149;
      --info-bg: rgba(47, 129, 247, 0.12);
      --danger-bg: rgba(248, 81, 73, 0.12);
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.6;
    }
    .container {
      max-width: 820px;
      margin: 48px auto;
      padding: 0 20px 60px;
    }
    h1 {
      font-size: 2rem;
      margin: 0 0 6px;
      display: flex;
      align-items: center;
      gap: 10px;
    }
    .subtitle {
      color: var(--muted);
      margin: 0 0 28px;
      font-size: 0.98rem;
    }
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 20px;
      margin-bottom: 20px;
    }
    .form-row {
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
    }
    input[type="text"] {
      flex: 1;
      min-width: 240px;
      padding: 11px 14px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--bg);
      color: var(--text);
      font-size: 1rem;
      outline: none;
    }
    input[type="text"]:focus {
      border-color: var(--accent);
    }
    button {
      padding: 11px 18px;
      border-radius: 8px;
      border: 1px solid transparent;
      background: var(--accent);
      color: #fff;
      font-weight: 600;
      font-size: 0.95rem;
      cursor: pointer;
      transition: background 0.15s ease;
    }
    button:hover:not(:disabled) {
      background: var(--accent-hover);
    }
    button:disabled {
      opacity: 0.6;
      cursor: not-allowed;
    }
    button.secondary {
      background: transparent;
      border-color: var(--border);
      color: var(--text);
    }
    button.secondary:hover:not(:disabled) {
      background: #21262d;
    }
    .options {
      margin-top: 12px;
      display: flex;
      align-items: center;
      gap: 8px;
      color: var(--muted);
      font-size: 0.9rem;
    }
    .alert {
      padding: 12px 16px;
      border-radius: 8px;
      margin-bottom: 18px;
      font-size: 0.95rem;
      display: none;
    }
    .alert.info {
      display: block;
      background: var(--info-bg);
      border: 1px solid rgba(47, 129, 247, 0.4);
      color: #a5d6ff;
    }
    .alert.error {
      display: block;
      background: var(--danger-bg);
      border: 1px solid rgba(248, 81, 73, 0.4);
      color: #ffa198;
      white-space: pre-wrap;
    }
    .result-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 10px;
      margin-bottom: 14px;
      padding-bottom: 12px;
      border-bottom: 1px solid var(--border);
    }
    .markdown-body h2 {
      margin-top: 1.4em;
      padding-bottom: 0.3em;
      border-bottom: 1px solid var(--border);
    }
    .markdown-body h2:first-child { margin-top: 0; }
    .markdown-body a { color: #58a6ff; }
    .markdown-body code {
      background: rgba(110, 118, 129, 0.25);
      padding: 2px 6px;
      border-radius: 4px;
      font-size: 0.9em;
    }
    .markdown-body pre {
      background: var(--bg);
      border: 1px solid var(--border);
      padding: 12px;
      border-radius: 8px;
      overflow-x: auto;
    }
    .markdown-body pre code {
      background: transparent;
      padding: 0;
    }
    #result-card { display: none; }
  </style>
  <script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/dompurify/dist/purify.min.js"></script>
</head>
<body>
  <div class="container">
    <h1><span>🧭</span> Contributor Compass</h1>
    <p class="subtitle">Paste a GitHub repo. Get a personalized guide to making your first contribution.</p>

    <div class="card">
      <form id="guide-form">
        <div class="form-row">
          <input id="repo-input" type="text" placeholder="e.g. pallets/flask or https://github.com/pallets/flask" required />
          <button id="submit-btn" type="submit">Generate guide</button>
        </div>
        <label class="options">
          <input id="no-cache" type="checkbox" />
          Bypass cache (force fresh GitHub fetch)
        </label>
      </form>
    </div>

    <div id="status" class="alert"></div>

    <div id="result-card" class="card">
      <div class="result-header">
        <span id="result-meta" style="color: var(--muted); font-size: 0.9rem;"></span>
        <button id="download-btn" type="button" class="secondary">Download as Markdown</button>
      </div>
      <div id="guide-output" class="markdown-body"></div>
    </div>
  </div>

  <script>
    const form = document.getElementById("guide-form");
    const repoInput = document.getElementById("repo-input");
    const noCacheInput = document.getElementById("no-cache");
    const submitBtn = document.getElementById("submit-btn");
    const statusBox = document.getElementById("status");
    const resultCard = document.getElementById("result-card");
    const resultMeta = document.getElementById("result-meta");
    const guideOutput = document.getElementById("guide-output");
    const downloadBtn = document.getElementById("download-btn");

    let currentMarkdown = "";
    let currentFilename = "onboarding_guide.md";

    function showStatus(message, type) {
      statusBox.textContent = message;
      statusBox.className = "alert " + type;
    }

    function clearStatus() {
      statusBox.textContent = "";
      statusBox.className = "alert";
    }

    function renderMarkdown(md) {
      if (window.marked && window.DOMPurify) {
        guideOutput.innerHTML = window.DOMPurify.sanitize(window.marked.parse(md));
      } else {
        const pre = document.createElement("pre");
        pre.textContent = md;
        guideOutput.replaceChildren(pre);
      }
    }

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const repo = repoInput.value.trim();
      if (!repo) return;

      submitBtn.disabled = true;
      resultCard.style.display = "none";
      showStatus("Fetching repo data from GitHub and generating your onboarding guide...", "info");

      try {
        const resp = await fetch("/api/generate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ repo, no_cache: noCacheInput.checked }),
        });

        const data = await resp.json().catch(() => ({}));
        if (!resp.ok) {
          throw new Error(data.detail || `Request failed with status ${resp.status}`);
        }

        clearStatus();
        currentMarkdown = data.guide;
        currentFilename = `${data.repo}_onboarding_guide.md`;
        resultMeta.textContent = `${data.owner}/${data.repo} · ${data.issue_count} candidate issues analyzed`;
        renderMarkdown(currentMarkdown);
        resultCard.style.display = "block";
      } catch (err) {
        showStatus(err.message || "Failed to generate onboarding guide.", "error");
      } finally {
        submitBtn.disabled = false;
      }
    });

    downloadBtn.addEventListener("click", () => {
      if (!currentMarkdown) return;
      const blob = new Blob([currentMarkdown], { type: "text/markdown;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = currentFilename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    });
  </script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    """Serve the Contributor Compass web UI."""
    return HTMLResponse(content=HTML_PAGE)


@app.get("/api/health")
def health() -> dict:
    """Simple healthcheck endpoint."""
    return {"status": "ok"}


@app.post("/api/generate")
def generate(payload: GenerateRequest) -> dict:
    """Fetch GitHub context for a repo and generate a contributor onboarding guide."""
    try:
        owner, repo = parse_repo_url(payload.repo)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    cached = False
    context = None if payload.no_cache else get_cached(owner, repo)
    if context is not None:
        cached = True
    else:
        try:
            context = gather_repo_context(owner, repo)
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"Couldn't fetch repo data: {e}")
        set_cached(owner, repo, context)

    try:
        guide = generate_onboarding_guide(context)
    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=(
                f"Agent call failed: {e}\n\n"
                "Make sure GEMINI_API_KEY, ANTHROPIC_API_KEY, or OPENAI_API_KEY "
                "is set in your environment variables."
            ),
        )

    return {
        "owner": owner,
        "repo": repo,
        "issue_count": len(context.get("issues", [])),
        "cached": cached,
        "guide": guide,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
