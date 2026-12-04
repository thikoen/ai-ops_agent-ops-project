import base64

import pytest

from app.handlers import document_uploads as uploads
from app.agent_repo import get_agent, list_agents


def file(name, data, mime="application/octet-stream"):
    return {"name": name, "data": base64.b64encode(data).decode(), "mime": mime}


def test_utf8_text_and_markdown_are_readable_despite_missing_browser_mime():
    files = uploads.decode_uploads([file("Notizen.MD", "\ufeffGröße: 25 %".encode())])
    content = uploads.build_user_content("Fasse es kurz zusammen.", files)
    assert content.role == "user"
    assert "Größe: 25 %" in content.parts[0].text
    assert "Notizen.MD" in content.parts[0].text
    assert content.parts[-1].text == "Fasse es kurz zusammen."


def test_pdf_bytes_and_filename_reach_artifact_plugin():
    data = b"%PDF-1.7\nexample"
    content = uploads.build_user_content("", uploads.decode_uploads([file("Bericht.pdf", data)]))
    blob = content.parts[0].inline_data
    assert blob.data == data
    assert blob.mime_type == "application/pdf"
    assert blob.display_name == "Bericht.pdf"
    assert "zusammen" in content.parts[-1].text


@pytest.mark.parametrize("item", [
    file("report.docx", b"not-supported"),
    file("report.pdf", b"not-a-pdf"),
    file("empty.txt", b""),
    file("blank.md", b"   \n"),
    file("binary.txt", b"\xff\x00"),
    file("../report.pdf", b"%PDF-1.7"),
    file("user:shared.pdf", b"%PDF-1.7"),
    {"name": "test.txt", "data": "not base64!"},
    {"name": "test.txt", "data": None},
])
def test_invalid_upload_is_rejected_instead_of_silently_omitted(item):
    with pytest.raises(ValueError):
        uploads.decode_uploads([file("valid.txt", b"Keep me"), item])


def test_count_and_duplicate_name_limits():
    with pytest.raises(ValueError):
        uploads.decode_uploads([file(f"{n}.txt", b"text") for n in range(4)])
    with pytest.raises(ValueError):
        uploads.decode_uploads([file("same.txt", b"a"), file("SAME.txt", b"b")])


def test_total_size_limit_is_enforced_across_files(monkeypatch):
    monkeypatch.setattr(uploads, "MAX_TOTAL_BYTES", 10)
    with pytest.raises(ValueError):
        uploads.decode_uploads([file("a.txt", b"123456"), file("b.txt", b"123456")])
    assert len(uploads.decode_uploads([file("a.txt", b"1234567890")])) == 1


def test_pasted_text_needs_no_file():
    content = uploads.build_user_content("Ein kurzer Ausgangstext.")
    assert len(content.parts) == 1
    assert content.parts[0].text == "Ein kurzer Ausgangstext."


def test_registry_exposes_upload_and_artifact_capabilities():
    agents = {a["id"]: a for a in list_agents()}
    assert agents["summarizer_agent"]["supports_uploads"]
    assert agents["summarizer_agent"]["has_artifacts"]
    assert not agents["greeting_agent"]["supports_uploads"]
    assert get_agent("summarizer_agent").name == "summarizer_agent"
