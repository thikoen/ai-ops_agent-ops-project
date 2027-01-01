# Request flow

FastAPI accepts chat messages via WebSocket at `/api/v1/ws/chat`. The ADK Runner loads the session, runs the sequence and records events and state changes. The UI receives each agent's answer. REST handles file downloads and context views.

| Stage | Output |
| --- | --- |
| Research | `research_brief` from uploads, web tools, Crossref MCP or Vertex RAG |
| Writer | `summary_draft` based on the source and brief |
| External critic | A2A sends the current draft and evidence. The adapter stores `quality_review` or flags an unavailable review. |
| Editor | `final_summary` and optional versioned Markdown/PDF exports in Cloud Storage |

Google Search finds sources, URL Context reads specified URLs and load_web_page extracts HTML directly. Memory Bank stores requested preferences across sessions. RAG retrieves passages from three fictional course documents.
