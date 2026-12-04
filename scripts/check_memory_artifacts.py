"""Live storage check, using an isolated test user/session rather than the chat's history."""

import asyncio
from uuid import uuid4

from google.adk.events import Event
from google.adk.sessions import Session
from google.genai.types import Content, Part

from app.context.memory.memory_bank_handler import memory_bank_handler
from app.context.artifacts.artifact_service_handler import artifact_service_handler
from app.agent_repo.summarizer_agent.storage_tools import save_markdown_artifact, save_pdf_artifact, memorize_session


async def main():
    scope = {"app_name": "storage_check", "user_id": "cas-smoke-test", "session_id": str(uuid4())}
    session = Session(id=scope["session_id"], app_name=scope["app_name"], user_id=scope["user_id"], events=[
        Event(author="user", invocation_id="fixture", content=Content(role="user", parts=[Part(text=
            "Für meine CAS-Übungen bevorzuge ich deutsche Zusammenfassungen mit genau drei Stichpunkten. "
            "Mein fiktives Übungsprojekt heißt Borealis. Bitte merke dir diese Präferenzen.")]))
    ])
    memory = memory_bank_handler.service
    assert memory is not None

    class Context:
        async def save_artifact(self, filename, artifact):
            return await artifact_service_handler.service.save_artifact(**scope, filename=filename, artifact=artifact)

        async def add_session_to_memory(self):
            await memory.add_session_to_memory(session)

    ctx = Context()
    markdown = "# Borealis\n\n40 Tickets, von 12 auf 9 Minuten.\n\nMira prüft die Qualität; Rollout noch offen."
    first = await save_markdown_artifact("summary.md", markdown, ctx)
    second = await save_markdown_artifact("summary.md", markdown + "\nVersion 2.", ctx)
    pdf = await save_pdf_artifact("summary.pdf", markdown, "Borealis – Zusammenfassung", ctx)
    assert first["status"] == second["status"] == pdf["status"] == "saved", (first, second, pdf)
    assert second["version"] > first["version"]
    loaded = await artifact_service_handler.service.load_artifact(**scope, filename="summary.md")
    assert "Version 2" in loaded.text
    loaded_pdf = await artifact_service_handler.service.load_artifact(**scope, filename="summary.pdf")
    assert loaded_pdf.inline_data.data.startswith(b"%PDF-")
    print("GCS Markdown/PDF save, versioning and reload OK", flush=True)
    submitted = await memorize_session(ctx)
    assert submitted["status"] == "submitted", submitted
    print("Vertex Memory Bank session submitted", flush=True)
    for attempt in range(12):
        result = await memory.search_memory(app_name=scope["app_name"], user_id=scope["user_id"],
                                            query="Welche Sprache und wie viele Stichpunkte bevorzugt der Nutzer?")
        if result.memories:
            text = "\n".join(p.text for m in result.memories for p in m.content.parts or [] if p.text)
            print("Memory retrieved across session scope:", text, flush=True)
            return
        print(f"Waiting for memory extraction ({attempt + 1}/12)", flush=True)
        await asyncio.sleep(5)
    raise AssertionError("Memory was submitted but not retrieved within this check's window.")


if __name__ == "__main__":
    asyncio.run(main())
