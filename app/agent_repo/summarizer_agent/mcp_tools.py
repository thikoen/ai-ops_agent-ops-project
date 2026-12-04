"""ADK client: auto-start locally, or connect to a container over HTTP."""

import os
from pathlib import Path
import sys

from mcp import StdioServerParameters
from google.adk.tools.mcp_tool.mcp_session_manager import (
    StdioConnectionParams,
    StreamableHTTPConnectionParams,
)
from google.adk.tools.mcp_tool.mcp_toolset import McpToolset

server_url = os.getenv("CROSSREF_MCP_URL")
connection = (
    StreamableHTTPConnectionParams(url=server_url)
    if server_url
    else StdioConnectionParams(
        server_params=StdioServerParameters(
            command=sys.executable,
            args=[str(Path(__file__).resolve().parents[2] / "mcp_servers" / "crossref_server.py")],
        ),
        timeout=30,
    )
)

literature_tools = McpToolset(
    connection_params=connection,
    tool_filter=["search_publications", "get_publication"],
)
