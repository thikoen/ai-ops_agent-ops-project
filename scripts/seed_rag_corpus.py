"""Upload only our synthetic sample knowledge and import it into Vertex AI RAG."""

import asyncio
from pathlib import Path

from dotenv import set_key
from google.cloud import storage

from app import config
from app.context.rag.rag_engine_handler import rag_engine_handler


async def main():
    corpus = await asyncio.to_thread(lambda: rag_engine_handler.corpus_name)
    if not corpus:
        raise SystemExit("RAG corpus unavailable; inspect the service error.")
    set_key(Path(__file__).resolve().parents[1] / ".env", "RAG_CORPUS", corpus)
    bucket = storage.Client(project=config.GOOGLE_CLOUD_PROJECT).bucket(config.GOOGLE_CLOUD_STORAGE_BUCKET)
    folder = Path(__file__).resolve().parents[1] / "app/knowledge"
    uris = []
    for path in sorted(folder.glob("*.md")):
        name = "knowledge/agent-ops-v1/" + path.name
        await asyncio.to_thread(bucket.blob(name).upload_from_filename, str(path), content_type="text/markdown")
        uris.append(f"gs://{bucket.name}/{name}")
    result = await rag_engine_handler.import_files(uris)
    print("Corpus:", corpus, flush=True)
    print("Import:", result, flush=True)
    assert result["status"] == "ok", result
    from app.agent_repo.summarizer_agent.knowledge_tools import search_knowledge
    found = await search_knowledge("Borealis: Wie viele Tickets und ist der Rollout beschlossen?", 3)
    print("Retrieval:", found, flush=True)
    assert found.get("contexts"), found
    assert "40" in str(found["contexts"]), found


if __name__ == "__main__":
    asyncio.run(main())
