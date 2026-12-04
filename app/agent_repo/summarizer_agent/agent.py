"""Four-role pipeline: research -> draft -> external A2A critique -> revision."""

from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.tools import load_artifacts, load_memory
from google.genai.types import GenerateContentConfig

from app import config
from .prompt import RESEARCH_INSTRUCTION, SUMMARIZER_INSTRUCTION, EDITOR_INSTRUCTION
from .web_tools import load_web_page, read_url_context, search_web
from .mcp_tools import literature_tools
from .critique_step import CritiqueStep
from .storage_tools import memorize_session, save_markdown_artifact, save_pdf_artifact
from .knowledge_tools import search_knowledge


def reset_turn_outputs(callback_context):
    """Prevent a failed/skipped stage from reusing outputs from an earlier turn."""
    for key in ("research_brief", "summary_draft", "final_summary"):
        callback_context.state[key] = ""
    callback_context.state["quality_review"] = "External review unavailable for this turn."


research_analyst = LlmAgent(
    name="research_analyst", model=config.DEFAULT_LLM_MODEL,
    description="Collects relevant evidence and identifies source limitations.",
    instruction=RESEARCH_INSTRUCTION, output_key="research_brief",
    tools=[load_artifacts, load_memory, search_knowledge, search_web,
           read_url_context, load_web_page, literature_tools],
    generate_content_config=GenerateContentConfig(temperature=0.1, max_output_tokens=3072),
)

summary_writer = LlmAgent(
    name="summary_writer", model=config.DEFAULT_LLM_MODEL,
    description="Writes a concise source-grounded draft from the research brief.",
    instruction=SUMMARIZER_INSTRUCTION, output_key="summary_draft",
    tools=[load_artifacts],
    generate_content_config=GenerateContentConfig(temperature=0.2, max_output_tokens=4096),
)

final_editor = LlmAgent(
    name="final_editor", model=config.DEFAULT_LLM_MODEL,
    description="Revises the draft using the critique and exports the final result on request.",
    instruction=EDITOR_INSTRUCTION, output_key="final_summary",
    tools=[load_artifacts, memorize_session, save_markdown_artifact, save_pdf_artifact],
    generate_content_config=GenerateContentConfig(temperature=0.1, max_output_tokens=4096),
)

# CritiqueStep is an adapter; the actual fourth LLM runs in the external container.
summarizer_agent = SequentialAgent(
    name="summarizer_agent",
    description="Research, drafting, external A2A critique and final revision.",
    before_agent_callback=reset_turn_outputs,
    sub_agents=[research_analyst, summary_writer,
                CritiqueStep(name="quality_review"), final_editor],
)
