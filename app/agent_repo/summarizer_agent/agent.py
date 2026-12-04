"""Summarize text and uploaded documents with the shared ADK runtime."""

from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.tools import load_artifacts, load_memory
from google.genai.types import GenerateContentConfig

from app import config
from .prompt import SUMMARIZER_INSTRUCTION
from .web_tools import load_web_page, read_url_context, search_web
from .mcp_tools import literature_tools
from .critique_step import CritiqueStep
from .storage_tools import memorize_session, save_markdown_artifact, save_pdf_artifact
from .knowledge_tools import search_knowledge

summary_writer = LlmAgent(
    name="summary_writer",
    model=config.DEFAULT_LLM_MODEL,
    description="Summarizes supplied texts and PDF documents, preserving key facts and uncertainties.",
    instruction=SUMMARIZER_INSTRUCTION,
    output_key="summary_draft",
    tools=[load_artifacts, load_memory, memorize_session, save_markdown_artifact,
           save_pdf_artifact, search_knowledge, search_web, read_url_context,
           load_web_page, literature_tools],
    generate_content_config=GenerateContentConfig(temperature=0.2, max_output_tokens=4096),
)

# Fixed orchestration: the model cannot elect to skip the evaluation stage.
summarizer_agent = SequentialAgent(
    name="summarizer_agent",
    description="Evidence-based summarization followed by independent external A2A critique.",
    sub_agents=[summary_writer, CritiqueStep(name="quality_review")],
)
