"""Protect the A2A boundary: current-turn evidence only, with explicit truncation."""

import json
from types import SimpleNamespace

import pytest
from google.genai.types import Content, Part

from app.agent_repo.summarizer_agent.critique_step import build_review_parts, MAX_EVIDENCE_CHARS


@pytest.mark.asyncio
async def test_previous_turn_tool_data_is_not_forwarded():
    def event(turn, value):
        return SimpleNamespace(invocation_id=turn, content=Content(parts=[
            Part(function_response={"name": "get_publication", "response": {"abstract": value}})
        ]))
    ctx = SimpleNamespace(user_content=Content(parts=[Part(text="Current request")]),
                          invocation_id="now", artifact_service=None,
                          session=SimpleNamespace(events=[event("old", "PRIVATE_OLD_VALUE"), event("now", "Current abstract")]))
    parts = await build_review_parts(ctx, "Draft")
    packet = json.loads(parts[0].root.text)
    assert "Current abstract" in packet["evidence"]
    assert "PRIVATE_OLD_VALUE" not in parts[0].root.text


@pytest.mark.asyncio
async def test_truncation_is_disclosed():
    ctx = SimpleNamespace(user_content=Content(parts=[Part(text="x" * (MAX_EVIDENCE_CHARS + 1))]),
                          invocation_id="now", artifact_service=None,
                          session=SimpleNamespace(events=[]))
    packet = json.loads((await build_review_parts(ctx, "Draft"))[0].root.text)
    assert len(packet["user_request"]) == MAX_EVIDENCE_CHARS
    assert any("truncated" in item for item in packet["limitations"])


@pytest.mark.asyncio
async def test_attached_pdf_is_loaded_without_forwarding_gcs_uri():
    loaded = []
    class Artifacts:
        async def load_artifact(self, **kwargs):
            loaded.append(kwargs["filename"])
            return Part(inline_data={"mime_type": "application/pdf", "data": b"%PDF-test"})
    ctx = SimpleNamespace(
        user_content=Content(parts=[Part(text='[Uploaded Artifact: "source.pdf"]'),
                                   Part(file_data={"file_uri": "gs://private-bucket/source.pdf", "mime_type": "application/pdf"})]),
        invocation_id="now", artifact_service=Artifacts(), app_name="app", user_id="user",
        session=SimpleNamespace(events=[], id="session"),
    )
    parts = await build_review_parts(ctx, "Draft")
    assert loaded == ["source.pdf"]
    assert len(parts) == 2 and parts[1].root.kind == "file"
    assert "private-bucket" not in str(parts)
