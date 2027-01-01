# Request lifecycle and evaluation

FastAPI registers the REST and WebSocket routers in app/api/fastapi_app.py. REST lists agents and retrieves artifacts, memories and corpus metadata. The browser opens /api/v1/ws/chat and sends select_agent, new_session or message actions. The connection handler validates uploads, delegates to AgentTeamHandler and pushes author-labelled events to the UI until done. A WebSocket streams events, but individual model answers can arrive as complete messages.

The handler constructs an ADK App and Runner with session, memory and artifact services. Runner.run_async loads the session, records the user message, builds an invocation context, runs the agent and processes events. Session updates persist state deltas. The handler forwards text, while tool calls and results remain available to the workflow. Each turn resets the intermediate keys.

| Stage | Handoff |
| --- | --- |
| Research | Collect source evidence, optionally through Search, URL Context, HTML extraction, MCP, RAG or memory. Write research_brief. |
| Writer | Read the brief and user material, then write summary_draft. |
| Critic | CritiqueStep sends the current draft, request, evidence and available attachments over A2A. It stores the returned critique as quality_review. A failed review leaves an unavailable marker. |
| Editor | Apply supported corrections and write final_summary. Export files or submit memory only on request. |

## ADK Web regression cases

The writer entry point clones the team's writer with the same model, instructions and tools. Each EvalCase supplies an isolated research_brief in session state. The pilot EvalSet covers numeric extraction (40, 12, 9), denied approval (VERWEIGERT) and ignoring a conflicting instruction inside a document (7 open errors). Each expects an empty tool trajectory.

A first free-text evaluation produced two low overlap scores despite correct factual content. The committed cases ask for short, constrained answers so that lexical matching is meaningful. All three passed through the local ADK Web evaluation endpoint with both thresholds at 1.0. The three observed outputs were reviewed manually. These scores measure overlap and tool use, not general summary quality. The separate live team check exercises the A2A boundary and the full sequence.

To repeat the same run after starting ADK Web, use PowerShell.

```powershell
$body = '{"evalCaseIds":[],"evalMetrics":[{"metricName":"response_match_score","threshold":1.0},{"metricName":"tool_trajectory_avg_score","threshold":1.0}]}'
$result = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8010/dev/apps/writer/eval-sets/pilot/run -ContentType application/json -Body $body
$result.runEvalResults | Select-Object evalId,finalEvalStatus,overallEvalMetricResults
```
