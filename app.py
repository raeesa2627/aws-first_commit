"""
Optional Streamlit UI. Run with: streamlit run app.py
Purely optional — the CLI (cli.py) does the same thing and is faster to demo
if you're short on time. Use this only if you have spare minutes and want a
nicer-looking demo for judges.
"""

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from github_utils import parse_repo_url, gather_repo_context
from agent import generate_onboarding_guide

st.set_page_config(page_title="Contributor Compass", page_icon="🧭")
st.title("🧭 Contributor Compass")
st.caption("Paste a GitHub repo. Get a personalized guide to making your first contribution.")

repo_input = st.text_input("Repo URL or owner/repo", placeholder="e.g. pallets/flask")

if st.button("Generate guide", type="primary") and repo_input:
    try:
        owner, repo = parse_repo_url(repo_input)
    except ValueError as e:
        st.error(str(e))
        st.stop()

    with st.spinner(f"Fetching {owner}/{repo} from GitHub..."):
        try:
            context = gather_repo_context(owner, repo)
        except Exception as e:
            st.error(f"Couldn't fetch repo data: {e}")
            st.stop()

    st.info(f"Found {len(context['issues'])} candidate issues. Asking the agent to write your guide...")

    with st.spinner("Generating onboarding guide..."):
        try:
            guide = generate_onboarding_guide(context)
        except Exception as e:
            st.error(
                f"Agent call failed: {e}\n\nMake sure ANTHROPIC_API_KEY or OPENAI_API_KEY "
                "is set in your .env file."
            )
            st.stop()

    st.markdown(guide)
    st.download_button("Download as Markdown", guide, file_name=f"{repo}_onboarding_guide.md")
