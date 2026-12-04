"""Live smoke test: python -m scripts.check_crossref_mcp [--agent]."""

import asyncio
from contextlib import AsyncExitStack
import json
import os
from pathlib import Path
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamablehttp_client
from app import config  # Load the same .env configuration as the application.

ABSTRACT_DOI = "10.70675/5843c57fz6729z4c8fzbbd4zbbb636b02630"


async def main():
    server = Path(__file__).resolve().parents[1] / "app/mcp_servers/crossref_server.py"
    params = StdioServerParameters(command=sys.executable, args=[str(server)])
    async with AsyncExitStack() as stack:
        url = os.getenv("CROSSREF_MCP_URL")
        transport = streamablehttp_client(url) if url else stdio_client(params)
        streams = await stack.enter_async_context(transport)
        read, write = streams[:2]
        print("MCP transport:", url or "stdio", flush=True)
        async with ClientSession(read, write) as session:
            await session.initialize()
            names = {t.name for t in (await session.list_tools()).tools}
            assert names == {"search_publications", "get_publication"}, names
            print("MCP discovery OK:", sorted(names), flush=True)
            for name, args in [
                ("search_publications", {"query": "Deep learning LeCun Bengio Hinton", "limit": 2}),
                ("get_publication", {"doi": "10.1038/nature14539"}),
                ("get_publication", {"doi": ABSTRACT_DOI}),
                ("get_publication", {"doi": "invalid"}),
            ]:
                result = await session.call_tool(name, args)
                assert not result.isError, result
                data = json.loads(result.content[0].text)
                if args.get("doi") == "invalid":
                    assert "error" in data
                elif name == "search_publications":
                    assert len(data["works"]) == 2, data
                    print("Search titles:", [w["title"] for w in data["works"]], flush=True)
                else:
                    if args["doi"] == ABSTRACT_DOI:
                        assert data["abstract"], data
                    else:
                        assert data["title"] == "Deep learning", data
                    print("DOI lookup OK:", data["title"], data["evidence_scope"], flush=True)

    from app.agent_repo.summarizer_agent.agent import summarizer_agent
    from app.agent_repo.summarizer_agent.agent import summary_writer
    from app.agent_repo.summarizer_agent.mcp_tools import literature_tools
    try:
        tools = await summary_writer.canonical_tools()
        names = [t.name for t in tools]
        assert "get_publication" in names and "search_publications" in names, names
        print("ADK tool discovery OK:", names, flush=True)
        if "--agent" in sys.argv:
            from google.adk.runners import Runner
            from google.adk.artifacts import InMemoryArtifactService
            from google.adk.sessions import InMemorySessionService
            from google.genai.types import Content, Part

            sessions = InMemorySessionService()
            session = await sessions.create_session(app_name="mcp_check", user_id="smoke")
            runner = Runner(agent=summarizer_agent, app_name="mcp_check", session_service=sessions,
                            artifact_service=InMemoryArtifactService())
            called, answer = [], []
            async with asyncio.timeout(110):
                async for event in runner.run_async(
                    user_id="smoke", session_id=session.id,
                    new_message=Content(role="user", parts=[Part(text=
                        f"Rufe mit get_publication die DOI {ABSTRACT_DOI} ab. "
                        "Fasse den Abstract auf Deutsch in 3 kurzen Punkten zusammen. "
                        "Nenne Titel, DOI und ob du Volltext oder Abstract gelesen hast. "
                        "Verwende keine anderen Tools.")]),
                ):
                    called.extend(c.name for c in event.get_function_calls())
                    if event.is_final_response() and event.content:
                        answer.extend(p.text for p in event.content.parts if p.text)
            assert "get_publication" in called, called
            assert answer, "Missing final response"
            print("AGENT TOOL CALLS:", called, flush=True)
            print("AGENT ANSWER:\n" + "\n".join(answer), flush=True)
    finally:
        await literature_tools.close()


if __name__ == "__main__":
    asyncio.run(main())
