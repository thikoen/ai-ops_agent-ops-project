# Agent Ops | CAS AI Operations

A Google ADK team summarizes text, Markdown and PDFs. It researches sources, drafts a summary, sends it to an external A2A critic and revises the result. Based on the [Sciform course engine](https://github.com/Sciform/agentic-ai-engine-hs-2026).

## Local setup (Windows)

Use Python 3.15.2, uv, Docker Desktop and gcloud. Enable Vertex AI, Cloud Storage and Cloud Resource Manager in a billing-enabled GCP project.

```powershell
uv sync
gcloud auth application-default login
Copy-Item .env.example .env
# Set the project, region and bucket in .env before continuing.
docker build -f mcp/crossref/Dockerfile -t cas-crossref-mcp .
docker run -d --name cas-crossref-mcp -p 127.0.0.1:8001:8001 cas-crossref-mcp
docker build -t cas-summary-critic external_agents/critic
uv run python -m scripts.start_local_critic
uv run python -m scripts.seed_rag_corpus
uv run uvicorn agentic_ai_main:app --reload --host 127.0.0.1 --port 8000
```

On later runs, use `docker start cas-crossref-mcp cas-summary-critic` and the uvicorn command. Open [Summarizer Team](http://127.0.0.1:8000) and try “Summarize the Borealis pilot from the internal corpus.”

[Architecture](docs/implementation-notes.md) · [Tests](docs/runtime.md) · [Cloud Run deployment](deploy/README.md)
