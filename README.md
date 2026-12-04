# Agent Ops project

Preparation project for the CAS AI Operations module, built on the [Sciform Agentic AI engine](https://github.com/Sciform/agentic-ai-engine-hs-2026). The full assignment is still pending.

The current prototype summarizes text and uploaded documents using Google ADK. A fixed four-agent pipeline collects evidence, writes a draft, requests a separate A2A critique and produces a revised final answer. Google Search, URL context, direct web loading and a local Crossref MCP server provide external sources. Vertex AI Memory Bank stores user-requested memories; Cloud Storage stores versioned Markdown/PDF artifacts. Vertex AI RAG Engine retrieves a small, fictional Agent Ops corpus.

## Local setup (PowerShell)

Requires Python 3.15.2, uv, Docker Desktop, Google Cloud CLI, and a billing-enabled GCP project with Vertex AI, Cloud Storage and Cloud Resource Manager APIs enabled. Configure a bucket and the project settings in `.env`. Credentials use local ADC and are never committed.

```powershell
uv sync
Copy-Item .env.example .env
gcloud auth application-default login
```

Start the two local services (first run):

```powershell
docker build -f mcp/crossref/Dockerfile -t cas-crossref-mcp .
docker run -d --name cas-crossref-mcp --restart unless-stopped -p 127.0.0.1:8001:8001 cas-crossref-mcp
docker build -t cas-summary-critic external_agents/critic
uv run python -m scripts.start_local_critic
uv run python -m scripts.seed_rag_corpus
```

On later runs, use `docker start cas-crossref-mcp cas-summary-critic`. The critic startup helper currently expects Windows ADC. For another host, mount its ADC file read-only and configure the critic URL and shared token.

```powershell
uv run uvicorn agentic_ai_main:app --reload --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. The seed script records the corpus ID in `.env`; retain the generated runtime ID to reuse Memory Bank. Cloud services incur usage charges.

## Current limits and checks

This is a learning prototype with a fixed local user ID and in-memory chat sessions, not a multi-user deployment. Memories and artifacts persist in GCP. Requested exports are created by the final editor after critique. The revised answer is not reviewed a second time. Hugging Face deployment was skipped because the account required a paid subscription; the critic runs locally in Docker.

```powershell
uv run pytest -q
uv run python -m scripts.check_memory_artifacts
uv run python -m scripts.check_a2a_team
```

The last two checks call live cloud services. Implementation details and earlier course setup notes are in [docs/implementation-notes.md](docs/implementation-notes.md). No additional requirements have been assumed beyond the exercises implemented so far.

## Four-agent team

`research_analyst -> summary_writer -> external_critic (A2A) -> final_editor`.
The pipeline is wired in `app/agent_repo/summarizer_agent/agent.py`; role instructions are in `prompt.py`. `CritiqueStep` connects to the external critic and passes its review through session state. It is an adapter, not a fifth LLM. Each turn resets intermediate outputs. If critique fails, editing continues with an explicit warning.

Select **Summarizer Team** in the local chat. Try: “Fasse in zwei Punkten zusammen: Im Pilot wurden 40 Tickets geprüft. Die Bearbeitungszeit sank von 12 auf 9 Minuten. Ein Rollout ist noch nicht beschlossen.” The chat shows research, draft, critique and final edit separately. Only the final editor's answer is the final result. Add “Speichere das Ergebnis als pilot.md”, to exercise the final artifact export.
