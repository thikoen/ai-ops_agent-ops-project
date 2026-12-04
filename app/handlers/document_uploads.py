"""Validate small chat uploads and construct Gemini's multimodal input."""

import base64
import binascii
from pathlib import PurePosixPath

from google.genai.types import Content, Part

MAX_FILES = 3
MAX_TOTAL_BYTES = 5 * 1024 * 1024
MIME_BY_EXTENSION = {".txt": "text/plain", ".md": "text/markdown", ".pdf": "application/pdf"}


def decode_uploads(raw_files: list[dict]) -> list[dict]:
    """Reject the whole upload on invalid input; never silently drop a document."""
    if not isinstance(raw_files, list) or len(raw_files) > MAX_FILES:
        raise ValueError("Bitte höchstens 3 Dateien anhängen.")
    decoded = []
    total = 0
    names = set()
    for item in raw_files:
        if not isinstance(item, dict):
            raise ValueError("Ungültiger Datei-Upload.")
        name = item.get("name")
        encoded = item.get("data")
        if not isinstance(name, str) or not name.strip() or len(name) > 200:
            raise ValueError("Die Datei benötigt einen gültigen Namen (max. 200 Zeichen).")
        # Keep artifact names session-scoped and disallow paths/control characters.
        if any(c in name for c in '/\\:') or any(ord(c) < 32 for c in name):
            raise ValueError("Dateinamen dürfen keine Pfade oder Steuerzeichen enthalten.")
        if name.casefold() in names:
            raise ValueError("Bitte Dateien mit unterschiedlichen Namen verwenden.")
        names.add(name.casefold())
        mime = MIME_BY_EXTENSION.get(PurePosixPath(name).suffix.lower())
        if mime is None:
            raise ValueError("Unterstützt werden TXT, Markdown (.md) und PDF.")
        if not isinstance(encoded, str) or len(encoded) > 4 * ((MAX_TOTAL_BYTES + 2) // 3):
            raise ValueError("Anhänge dürfen zusammen maximal 5 MiB groß sein.")
        try:
            data = base64.b64decode(encoded, validate=True)
        except (ValueError, binascii.Error) as exc:
            raise ValueError("Der Datei-Upload ist beschädigt. Bitte erneut auswählen.") from exc
        total += len(data)
        if total > MAX_TOTAL_BYTES:
            raise ValueError("Anhänge dürfen zusammen maximal 5 MiB groß sein.")
        if not data:
            raise ValueError(f"Die Datei {name} ist leer.")
        if mime == "application/pdf":
            if not data.startswith(b"%PDF-"):
                raise ValueError(f"Die Datei {name} hat keinen gültigen PDF-Dateikopf.")
        else:
            try:
                text = data.decode("utf-8-sig")
            except UnicodeDecodeError as exc:
                raise ValueError(f"Bitte {name} als UTF-8-Textdatei speichern.") from exc
            if not text.strip() or "\x00" in text:
                raise ValueError(f"Die Datei {name} enthält keinen lesbaren Text.")
        decoded.append({"name": name, "mime": mime, "data": data})
    return decoded


def build_user_content(text: str, files: list[dict] | None = None) -> Content:
    parts = []
    for file in files or []:
        if file["mime"].startswith("text/"):
            source = file["data"].decode("utf-8-sig")
            parts.append(Part(text=f'[Source document: {file["name"]}]\n{source}\n[End of source document]'))
        else:
            parts.append(Part(inline_data={
                "mime_type": file["mime"], "data": file["data"], "display_name": file["name"],
            }))
    instruction = text or ("Bitte fasse die angehängten Dokumente zusammen." if files else "")
    parts.append(Part(text=instruction))
    return Content(role="user", parts=parts)
