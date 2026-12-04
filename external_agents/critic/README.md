---
title: Summary Critic A2A
emoji: 🔎
colorFrom: blue
colorTo: purple
sdk: docker
app_port: 7860
---

# External Summary Critic

An independent Google ADK agent exposed through the A2A Python SDK (`a2a-sdk`).
It reviews a summary against supplied source material; it does not search the web.

Endpoints: `/health`, `/.well-known/agent-card.json`, JSON-RPC `/`.
RPC calls require `X-Critic-Key`. The Agent Card is public metadata.

Hugging Face runtime configuration:
- Secrets: `GOOGLE_API_KEY`, `CRITIC_SHARED_TOKEN`.
- Variables: `PUBLIC_AGENT_URL=https://YOUR-SPACE.hf.space/`,
  `CRITIC_MODEL=gemini-3.5-flash`, `GOOGLE_GENAI_USE_VERTEXAI=false`,
  `GOOGLE_GENAI_USE_ENTERPRISE=false`.
- The Google API key needs access to the configured model. Model availability and
  billing can differ between Vertex AI and the Gemini Developer API.

Only these deployment files belong in the Space. Never upload `.env`, ADC files,
GCP credential JSON or the main repository. For local Vertex AI testing, ADC can be
mounted read-only and selected using `GOOGLE_APPLICATION_CREDENTIALS`.

The agent has no tools. Review packets are bounded by the caller. Results are
qualitative LLM judgments, not proof of factual correctness. The caller must label
missing source evidence and the remote agent reports that limitation.
