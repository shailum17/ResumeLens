from io import BytesIO

import pymupdf
import pytest
from docx import Document

from src.jd_parser import parse_job
from src.resume_parser import MAX_BYTES, InputError, parse_resume, review_resume


def pdf_bytes(text=""):
    with pymupdf.open() as pdf:
        page = pdf.new_page()
        if text:
            page.insert_text((50, 50), text)
        pdf.new_page()
        return pdf.tobytes()


def test_pdf_handles_partly_blank_document():
    resume = parse_resume("RESUME.PDF", pdf_bytes("Software developer"))
    assert resume.pages == 2 and "Software developer" in resume.text
    assert "Page 2" in resume.warnings[0]


def test_docx_extracts_paragraphs_and_tables():
    doc = Document()
    doc.add_paragraph("Projects")
    doc.add_table(rows=1, cols=1).cell(0, 0).text = "Python REST API"
    output = BytesIO()
    doc.save(output)
    assert parse_resume("r.docx", output.getvalue()).text == "Projects\nPython REST API"


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "utf-16"])
def test_plain_text(encoding):
    assert parse_resume("r.txt", "Développeur".encode(encoding)).text == "Développeur"


@pytest.mark.parametrize("name,data,message", [
    ("r.pdf", pdf_bytes(), "OCR"), ("r.pdf", b"%PDF-bad", "Could not read"),
    ("r.pdf", b"text", "valid PDF"), ("r.docx", b"text", "Could not read"),
    ("r.txt", b"", "empty"), ("r.txt", b"  ", "no readable"),
    ("r.txt", b"%PDF-content", "extension"), ("r.txt", b"\x00\x01", "binary"),
    ("r.txt", b"a" * (MAX_BYTES + 1), "5 MB"), ("r.exe", b"a", "PDF, DOCX"),
])
def test_rejects_invalid_inputs(name, data, message):
    with pytest.raises(InputError, match=message):
        parse_resume(name, data)


def test_health_and_evidence():
    result = review_resume(
        "alex@example.org  github.com/alex\nTechnical Skills: Python, SQL\n"
        "Work Experience\n- Built a Python API\n- Responsible for fixing bugs\n"
        "Education\nBSc\nSelected projects\nBuilt a ReactJS site"
    )
    assert set(result["sections"]) == {"Contact", "Profile links", "Skills", "Experience", "Education", "Projects"}
    assert set(result["evidence"]["Python"]) == {"Skills", "Experience"}
    assert result["evidence"]["React"]["Projects"] == "Built a ReactJS site"
    assert result["verbs"] == ["built"]
    assert result["generic"]


def test_heading_scopes_and_unclear_requirements():
    job = parse_job("ReactJS\nMust have:\nPython\nSQL\nNice-to-haves\nDocker\nAWS\n"
                    "Responsibilities\nUse Excel\nBachelor's degree and 3 years of experience.")
    assert job["required"] == ["Python", "SQL"]
    assert job["preferred"] == ["AWS", "Docker"]
    assert job["unclear"] == ["Excel", "React"]
    assert len(job["manual"]) == 1


def test_explicit_requirement_takes_priority():
    job = parse_job("Python preferred. Python and Java required.")
    assert job["required"] == ["Java", "Python"]
    assert not job["preferred"]
