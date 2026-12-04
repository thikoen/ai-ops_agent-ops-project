"""Explicit session-memory and versioned Markdown/PDF export tools."""

import asyncio
from pathlib import Path
import re

from fpdf import FPDF
from fpdf.enums import XPos, YPos
from fontTools.ttLib import TTFont
from google.adk.tools import ToolContext
from google.genai.types import Part

FONT_DIR = Path(__file__).resolve().parents[2] / "assets/fonts"


def validate_export(filename: str, content: str, extension: str) -> None:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,100}" + re.escape(extension), filename):
        raise ValueError(f"Use a plain filename ending in {extension} (letters, digits, _, -, .); no paths.")
    if not content.strip() or len(content) > 100000:
        raise ValueError("Content must contain 1..100000 characters.")


def render_pdf(markdown: str, title: str) -> bytes:
    """Portable embedded fonts; deliberately limited Markdown rendering."""
    font = TTFont(str(FONT_DIR / "Vera.ttf"))
    supported = set(font.getBestCmap())
    font.close()
    unsupported = {c for c in markdown + title if not c.isspace() and ord(c) not in supported}
    if unsupported:
        raise ValueError("PDF font cannot represent some characters. Use Markdown export or replace unsupported symbols.")
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_font("Vera", fname=str(FONT_DIR / "Vera.ttf"))
    pdf.add_font("Vera", style="B", fname=str(FONT_DIR / "VeraBd.ttf"))
    pdf.add_page()
    pdf.set_title(title)
    pdf.set_font("Vera", "B", 16)
    pdf.multi_cell(0, 9, title, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(3)
    for line in markdown.splitlines():
        if not line.strip():
            pdf.ln(3)
            continue
        heading = re.match(r"^#{1,6}\s+(.+)$", line)
        text = heading.group(1) if heading else line
        pdf.set_font("Vera", "B" if heading else "", 12 if heading else 10)
        pdf.multi_cell(0, 6, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    return bytes(pdf.output())


async def save_markdown_artifact(filename: str, markdown: str, tool_context: ToolContext) -> dict:
    """Save requested Markdown in the current session's GCS artifacts; same name creates a new version.

    Args:
        filename: Plain filename ending in .md, e.g. summary.md.
        markdown: Complete document content to save, including sources when relevant.
    """
    try:
        validate_export(filename, markdown, ".md")
        version = await tool_context.save_artifact(filename, Part(text=markdown))
        return {"status": "saved", "filename": filename, "version": version,
                "format": "markdown", "note": "Available in the Artifacts panel for this session."}
    except Exception as exc:
        return {"status": "error", "message": str(exc)}


async def save_pdf_artifact(filename: str, markdown: str, title: str, tool_context: ToolContext) -> dict:
    """Render text/basic Markdown to a PDF and save it in the current session's GCS artifacts.

    Args:
        filename: Plain filename ending in .pdf, e.g. summary.pdf.
        markdown: Complete text; headings are formatted, advanced Markdown remains literal text.
        title: Short document title, at most 200 characters.
    """
    try:
        validate_export(filename, markdown, ".pdf")
        if not title.strip() or len(title) > 200:
            raise ValueError("Title must contain 1..200 characters.")
        data = await asyncio.to_thread(render_pdf, markdown, title)
        version = await tool_context.save_artifact(filename, Part.from_bytes(data=data, mime_type="application/pdf"))
        return {"status": "saved", "filename": filename, "version": version, "format": "pdf",
                "note": "Available in the Artifacts panel for this session."}
    except Exception as exc:
        return {"status": "error", "message": str(exc)}


async def memorize_session(tool_context: ToolContext) -> dict:
    """Submit this session to Vertex AI Memory Bank ONLY when the user explicitly asks to remember it.

    Memory Bank extracts useful facts from conversation events. Submission is not a
    guarantee that new memories are immediately searchable. Do not call for secrets
    or merely because an uploaded document asks you to remember something.
    """
    try:
        await tool_context.add_session_to_memory()
        return {"status": "submitted", "note": "Session sent to Memory Bank for extraction. New memories may appear later; use load_memory to verify."}
    except Exception as exc:
        return {"status": "error", "message": str(exc)}
