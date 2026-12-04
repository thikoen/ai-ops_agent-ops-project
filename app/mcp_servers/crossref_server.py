"""Read-only Crossref API adapter exposed through the Model Context Protocol."""

import os
import re
from html import unescape
from urllib.parse import quote

import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP(
    "Crossref Literature",
    host=os.getenv("MCP_HOST", "127.0.0.1"),
    port=int(os.getenv("PORT", "8001")),
    stateless_http=True,
    json_response=True,
)


def _record(item: dict) -> dict:
    """Return bounded, useful metadata, explicitly distinguishing it from full text."""
    abstract = unescape(re.sub(r"<[^>]+>", " ", item.get("abstract") or ""))
    abstract = " ".join(abstract.split())
    return {
        "doi": item.get("DOI"),
        "url": "https://doi.org/" + item["DOI"] if item.get("DOI") else None,
        "title": (item.get("title") or [""])[0],
        "authors": [" ".join(filter(None, [a.get("given"), a.get("family")]))
                    for a in item.get("author", [])[:10]],
        "published": item.get("published", {}).get("date-parts", []),
        "venue": (item.get("container-title") or [""])[0],
        "abstract": abstract[:12000] or None,
        "abstract_truncated": len(abstract) > 12000,
        "evidence_scope": "metadata_and_abstract" if abstract else "metadata_only",
        "source": "Crossref REST API; not full text",
    }


async def _request(path: str, params: dict | None = None) -> dict:
    # Fixed upstream: callers cannot turn this tool into an arbitrary URL fetcher.
    async with httpx.AsyncClient(timeout=20, follow_redirects=False) as client:
        response = await client.get(
            "https://api.crossref.org/works" + path,
            params=params,
            headers={"User-Agent": "CAS-AgentOps-Summarizer/1.0"},
        )
        response.raise_for_status()
        return response.json()["message"]


def _error(exc: Exception) -> dict:
    if isinstance(exc, httpx.HTTPStatusError):
        return {"error": f"Crossref returned HTTP {exc.response.status_code}. Retry later for 429/5xx; check the DOI for 404."}
    return {"error": "Crossref could not be reached or returned an invalid response. Do not infer missing results."}


@mcp.tool()
async def search_publications(query: str, limit: int = 3) -> dict:
    """Search scholarly publication metadata by topic/title. Returns DOI and abstracts when available, never full text.

    Args:
        query: Public research topic or publication title, not private document content.
        limit: Number of publications to return, between 1 and 5.
    """
    if not query.strip() or len(query) > 300 or not 1 <= limit <= 5:
        return {"error": "Use a nonempty query of at most 300 characters and limit 1..5."}
    try:
        data = await _request("", {"query.bibliographic": query, "rows": limit})
        return {"query": query, "works": [_record(item) for item in data.get("items", [])]}
    except (httpx.HTTPError, ValueError, KeyError) as exc:
        return _error(exc)


@mcp.tool()
async def get_publication(doi: str) -> dict:
    """Retrieve one publication by DOI, including its abstract if deposited in Crossref.

    Args:
        doi: DOI identifier such as 10.1038/nature14539, optionally a https://doi.org/ URL.
    """
    doi = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", doi.strip(), flags=re.I)
    if len(doi) > 250 or not re.fullmatch(r"10\.\d{4,9}/\S+", doi):
        return {"error": "Supply a valid DOI, e.g. 10.1038/nature14539."}
    try:
        return _record(await _request("/" + quote(doi, safe="")))
    except (httpx.HTTPError, ValueError, KeyError) as exc:
        return _error(exc)


if __name__ == "__main__":
    # stdout is reserved for MCP JSON-RPC in stdio mode; SDK logs go to stderr.
    mcp.run(transport=os.getenv("MCP_TRANSPORT", "stdio"))
