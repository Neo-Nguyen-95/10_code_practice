# 10_leetcode_practice

## Learning tracker app (Streamlit)

A local website for following the learning path and tracking progress. Full docs: [cs-foundation/tracker/README.md](cs-foundation/tracker/README.md).

### Start it

From the repository root:

```bash
cd /Users/neonguyen/Desktop/github_repo/publications/10_code_practice
uv run --with-requirements cs-foundation/tracker/requirements.txt streamlit run cs-foundation/tracker/app.py
```

Then open <http://localhost:8501>. Stop it with `Ctrl+C`.

- Only this computer can connect (set in `cs-foundation/tracker/.streamlit/config.toml`).
- If port 8501 is busy, add `--server.port 8502`.
- The **Tutor** chat needs Claude Code installed and logged in (run `claude` once).
- Your progress is saved in `cs-foundation/tracker/progress.json`. Commit it regularly.
