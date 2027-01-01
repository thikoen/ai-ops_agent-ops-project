"""Deterministic review stage with an explicit, current-turn A2A evidence packet."""

import asyncio
import json
import os
import re

from a2a.types import Part as A2APart, TextPart
import httpx
from google.adk.agents import BaseAgent
from google.adk.a2a.agent import RemoteA2aAgent
from google.adk.a2a.converters.part_converter import convert_genai_part_to_a2a_part
from google.adk.events import Event, EventActions
from google.genai.types import Content, Part
import structlog

logger = structlog.get_logger(__name__)
MAX_EVIDENCE_CHARS = 60000


async def build_review_parts(ctx, summary: str):
    """Do not send arbitrary history, state, secrets, or private GCS URLs to the peer."""
    evidence, limits, files = [], [], []
    user_parts = ctx.user_content.parts if ctx.user_content and ctx.user_content.parts else []
    request = "\n".join(p.text for p in user_parts if p.text)
    artifact_names = re.findall(r'\[Uploaded Artifact: "([^"\r\n]+)"\]', request)
    for p in user_parts:
        if p.inline_data:
            files.append(p)
    # Resolve only explicitly attached files in this turn, not the entire bucket/session.
    for name in dict.fromkeys(artifact_names):
        if ctx.artifact_service:
            try:
                artifact = await ctx.artifact_service.load_artifact(
                    app_name=ctx.app_name, user_id=ctx.user_id,
                    session_id=ctx.session.id, filename=name,
                )
                if artifact and artifact.inline_data:
                    files.append(artifact)
                else:
                    limits.append(f"Attachment {name} could not be provided to the critic.")
            except Exception:
                limits.append(f"Attachment {name} could not be loaded for review.")
    for event in ctx.session.events:
        if event.invocation_id != ctx.invocation_id or not event.content:
            continue
        for part in event.content.parts or []:
            if part.function_response:
                response = part.function_response
                evidence.append({"tool": response.name, "result": response.response})
    encoded = json.dumps(evidence, ensure_ascii=False, default=str)
    if len(request) > MAX_EVIDENCE_CHARS or len(encoded) > MAX_EVIDENCE_CHARS:
        limits.append("Text/tool evidence was truncated to the review size limit.")
    if not evidence and not files:
        limits.append("Only the current user text is available; earlier sources are not forwarded.")
    packet = {
        "user_request": request[:MAX_EVIDENCE_CHARS],
        "summary": summary[:24000],
        "evidence": encoded[:MAX_EVIDENCE_CHARS],
        "limitations": limits,
    }
    parts = [A2APart(root=TextPart(text=json.dumps(packet, ensure_ascii=False)))]
    total_bytes = 0
    for part in files:
        total_bytes += len(part.inline_data.data or b"")
        if total_bytes > 5 * 1024 * 1024:
            parts.append(A2APart(root=TextPart(text="Review limitation: attachment size limit exceeded.")))
            break
        converted = convert_genai_part_to_a2a_part(part)
        if converted:
            parts.append(converted)
    return parts


class CritiqueStep(BaseAgent):
    """Run after the writer; retain its answer if the remote service is unavailable."""

    async def _run_async_impl(self, ctx):
        # Select a final writer event from THIS invocation, never stale output_key state.
        drafts = [e for e in ctx.session.events
                  if e.invocation_id == ctx.invocation_id and e.author == "summary_writer"
                  and e.is_final_response() and e.content]
        if not drafts:
            return
        summary = "\n".join(p.text for p in drafts[-1].content.parts or [] if p.text)
        if not summary.strip():
            return
        card_url = os.getenv("CRITIC_AGENT_CARD_URL", "http://127.0.0.1:8002/.well-known/agent-card.json")
        headers = {"X-Critic-Key": os.getenv("CRITIC_SHARED_TOKEN", "")}
        if os.getenv("CRITIC_HF_TOKEN"):
            headers["Authorization"] = "Bearer " + os.environ["CRITIC_HF_TOKEN"]
        try:
            async with asyncio.timeout(100):
                if audience := os.getenv("CRITIC_AUDIENCE"):
                    from google.auth.transport.requests import Request
                    from google.oauth2.id_token import fetch_id_token
                    token = await asyncio.to_thread(fetch_id_token, Request(), audience)
                    headers["X-Serverless-Authorization"] = "Bearer " + token
                parts = await build_review_parts(ctx, summary)
                async with httpx.AsyncClient(headers=headers, timeout=90) as client:
                    remote = RemoteA2aAgent(
                        name="external_critic", agent_card=card_url, httpx_client=client,
                        context_builder=lambda *_: (parts, None),
                    )
                    review_chunks = []
                    async for event in remote.run_async(ctx):
                        if event.content and any(p.text for p in event.content.parts or []):
                            if not event.partial:
                                review_chunks.extend(p.text for p in event.content.parts or [] if p.text)
                            yield event
                    if not review_chunks:
                        raise RuntimeError("No critique returned")
                    yield Event(author=self.name, invocation_id=ctx.invocation_id,
                                actions=EventActions(state_delta={
                                    "quality_review": "\n".join(review_chunks)}))
        except Exception as exc:
            logger.warning("External critique unavailable", error_type=type(exc).__name__)
            yield Event(author=self.name, invocation_id=ctx.invocation_id,
                        content=Content(role="model", parts=[Part(text=
                            "**Qualitätsprüfung nicht verfügbar.** Die Zusammenfassung bleibt "
                            "sichtbar, wurde aber nicht extern geprüft. Bitte Critique-Agent/"
                            "Verbindung prüfen und erneut versuchen.")]))
