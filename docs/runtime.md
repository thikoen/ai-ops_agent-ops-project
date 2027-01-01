# Verification

Run `uv run pytest -q` for the 20 local tests. For ADK Web, run these commands from the project root in PowerShell.

```powershell
$env:PYTHONPATH = (Get-Location).Path
uv run adk web evals --host 127.0.0.1 --port 8010
```

In [ADK Web](http://127.0.0.1:8010), select **writer → Evals → pilot**. Set response_match_score and tool_trajectory_avg_score to 1.0. All three structured cases passed via the Web API (numbers, negation, embedded instruction). They test the writer in isolation. Run `uv run python -m scripts.check_a2a_team` for the full local pipeline.
