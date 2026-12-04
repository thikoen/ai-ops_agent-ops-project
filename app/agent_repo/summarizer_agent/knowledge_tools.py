"""Retrieve bounded evidence from our configured Vertex AI RAG corpus."""

import asyncio

from agentplatform import types
from google.genai import types as genai_types

from app.context.rag.rag_engine_handler import rag_engine_handler, _rag


def _retrieve(query: str, top_k: int) -> dict:
    corpus = rag_engine_handler.corpus_name
    if not corpus:
        return {"status": "error", "message": "Vertex AI RAG corpus is unavailable."}
    result = _rag().retrieve_contexts(
        vertex_rag_store=genai_types.VertexRagStore(rag_resources=[
            genai_types.VertexRagStoreRagResource(rag_corpus=corpus)
        ]),
        query=types.RagQuery(text=query, rag_retrieval_config=genai_types.RagRetrievalConfig(top_k=top_k)),
    )
    data = result.model_dump(exclude_none=True, mode="json")
    # Keep the API's source/title/score fields so the model can cite the retrieved evidence.
    contexts = [{key: value for key, value in context.items()
                 if key in {"text", "source_uri", "source_display_name", "score"}}
                for context in (data.get("contexts") or {}).get("contexts", [])[:top_k]]
    for context in contexts:
        if len(context.get("text", "")) > 12000:
            context["text"] = context["text"][:12000]
            context["truncated"] = True
    return {"status": "ok", "query": query, "corpus": corpus, "contexts": contexts,
            "note": "Retrieved excerpts, not complete documents. Scores are retrieval signals, not truth probabilities."}


async def search_knowledge(query: str, top_k: int = 3) -> dict:
    """Search the internal Agent Ops knowledge corpus for summary rules, evaluation criteria or the Borealis sample project.

    Args:
        query: Specific question to retrieve relevant source passages for.
        top_k: Number of passages to return, between 1 and 5.
    """
    if not query.strip() or len(query) > 1000 or not 1 <= top_k <= 5:
        return {"status": "error", "message": "Use a query of 1..1000 characters and top_k 1..5."}
    try:
        return await asyncio.to_thread(_retrieve, query, top_k)
    except Exception as exc:
        return {"status": "error", "message": str(exc)}
