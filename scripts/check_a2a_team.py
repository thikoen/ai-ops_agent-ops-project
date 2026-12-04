"""Focused live check: bad-summary critique followed by the actual sequential team."""

import asyncio
import json
import os
from uuid import uuid4

import httpx
from app import config
from app.agent_repo.summarizer_agent.agent import summarizer_agent
from app.agent_repo.summarizer_agent.mcp_tools import literature_tools
from google.adk.artifacts import InMemoryArtifactService
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai.types import Content, Part

SOURCE = "Im Pilot wurden 40 Tickets geprüft. Die Bearbeitungszeit sank von 12 auf 9 Minuten. Ein Rollout ist noch nicht beschlossen."


async def main():
    card_url = os.environ["CRITIC_AGENT_CARD_URL"]
    async with httpx.AsyncClient(timeout=110) as client:
        card = (await client.get(card_url)).json()
        assert card["name"] == "Summary Critic", card
        assert (await client.post(card["url"], json={})).status_code == 401
        print("Agent Card and auth OK", flush=True)
        request = {
            "jsonrpc": "2.0", "id": str(uuid4()), "method": "message/send",
            "params": {"message": {"role": "user", "messageId": str(uuid4()), "parts": [
                {"kind": "text", "text": json.dumps({
                    "user_request": SOURCE,
                    "summary": "400 Tickets wurden geprüft. Der Rollout ist beschlossen.",
                    "evidence": SOURCE,
                    "limitations": [],
                }, ensure_ascii=False)}
            ]}},
        }
        response = await client.post(card["url"], json=request,
                                     headers={"X-Critic-Key": os.environ["CRITIC_SHARED_TOKEN"]})
        response.raise_for_status()
        data = response.json()
        assert "error" not in data, data
        review = "\n".join(part.get("text", "")
                           for artifact in data["result"].get("artifacts", [])
                           for part in artifact.get("parts", []))
        assert "400" in review and "40" in review and "Rollout" in review, review
        assert "überarbeiten" in review.lower(), review
        print("BAD-SUMMARY REVIEW:", review, flush=True)

    sessions = InMemorySessionService()
    session = await sessions.create_session(app_name="a2a_check", user_id="test")
    runner = Runner(agent=summarizer_agent, app_name="a2a_check", session_service=sessions,
                    artifact_service=InMemoryArtifactService())
    authors = []
    called_tools = []
    try:
        async with asyncio.timeout(325):
            async for event in runner.run_async(
                user_id="test", session_id=session.id,
                new_message=Content(role="user", parts=[Part(text="Fasse in 2 Punkten zusammen: " + SOURCE)]),
            ):
                if event.content:
                    called_tools.extend(p.function_call.name for p in event.content.parts or [] if p.function_call)
                    text = "".join(p.text for p in event.content.parts or [] if p.text)
                    if text and event.is_final_response():
                        authors.append(event.author)
                        print(event.author + ": " + text, flush=True)
        assert not set(called_tools) & {"search_knowledge", "search_web", "search_publications", "load_memory"}, called_tools
        assert authors == ["research_analyst", "summary_writer", "external_critic", "final_editor"], authors
        print("Four-role research -> draft -> external A2A review -> final revision OK", flush=True)
    finally:
        await literature_tools.close()


if __name__ == "__main__":
    asyncio.run(main())
