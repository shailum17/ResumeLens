"""Bounded in-memory document parsing and evidence by resume section."""
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pymupdf
from docx import Document
from docx.table import Table

from .skill_extractor import ALIASES, extract_skills, load_data, skill_spans

MAX_BYTES = 5 * 1024 * 1024
MAX_TEXT = 150_000
ACTION_VERBS = set(load_data("action_verbs.json"))
CORE = ("Contact", "Skills", "Education", "Experience")
SECTIONS = CORE + ("Summary", "Projects", "Certifications", "Profile links")
HEADINGS = {
    "Skills": r"(?:(?:technical|professional|core|key|soft|programming) )?skills(?: & tools)?|technologies|tech stack|competencies",
    "Summary": r"(?:(?:professional|career|personal|executive) )?(?:summary|objective|profile)|about me",
    "Experience": r"(?:(?:work|professional|relevant|industry|employment|internship) )?experience|employment(?: history)?|work history|internships?",
    "Education": r"education(?:al (?:details|background|qualifications))?|academics?|qualifications",
    "Projects": r"(?:(?:selected|personal|key|academic|technical|relevant) )?projects?(?: experience)?",
    "Certifications": r"certifications?|certificates?|licenses (?:&|and) certifications",
}
HEADER = re.compile(
    r"^(?:" + "|".join(f"(?P<{s}>{p})" for s, p in HEADINGS.items()) + r")\s*(?:[:|–—-]\s*|$)", re.I
)


class InputError(ValueError):
    """Safe for display without exposing document contents."""


@dataclass(frozen=True)
class Resume:
    text: str
    pages: int | None = None
    warnings: tuple[str, ...] = ()


def _pdf(data: bytes) -> Resume:
    if not data.startswith(b"%PDF-"):
        raise InputError("This file does not contain a valid PDF.")
    # Avoid printing parser diagnostics with potentially sensitive content.
    pymupdf.TOOLS.mupdf_display_errors(False)
    pymupdf.TOOLS.mupdf_display_warnings(False)
    with pymupdf.open(stream=data, filetype="pdf") as pdf:
        if pdf.needs_pass:
            raise InputError("Upload an unlocked PDF so the text can be read.")
        if len(pdf) > 100:
            raise InputError("Please upload a shorter PDF (up to 100 pages).")
        pages, warnings = [], []
        for n, page in enumerate(pdf, 1):
            pages.append(page.get_text("text", sort=True).strip())
            if sum(map(len, pages)) > MAX_TEXT:
                raise InputError("The extracted resume is too long. Upload a shorter version.")
            if not pages[-1]:
                warnings.append(f"Page {n} has no readable text. It may need OCR.")
        if not any(pages):
            raise InputError("No selectable text found. Scanned PDFs need OCR before upload.")
        return Resume("\n\n".join(pages), len(pages), tuple(warnings))


def _docx(data: bytes) -> Resume:
    with ZipFile(BytesIO(data)) as archive:
        if "word/document.xml" not in archive.namelist():
            raise InputError("This file does not contain a Word document.")
        if sum(i.file_size for i in archive.infolist()) > 32 * 1024 * 1024:
            raise InputError("This Word document expands to more than 32 MB. Try a PDF.")
        if any(i.lower().endswith("vbaproject.bin") for i in archive.namelist()):
            raise InputError("Please upload a macro-free DOCX.")
    doc = Document(BytesIO(data))
    lines = []
    for section in doc.sections:
        for region in (section.header, section.footer):
            lines.extend(p.text for p in region.paragraphs if p.text and p.text not in lines)
    for block in doc.iter_inner_content():
        if isinstance(block, Table):
            lines.extend(" | ".join(c.text for c in row.cells) for row in block.rows)
        else:
            lines.append(block.text)
    return Resume("\n".join(lines).strip())


def _txt(data: bytes) -> Resume:
    if data.startswith((b"%PDF-", b"PK\x03\x04", b"MZ\x90")):
        raise InputError("The file contents do not match the TXT extension.")
    encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    try:
        text = data.decode(encoding).strip()
    except UnicodeError:
        raise InputError("Save the TXT file as UTF-8 or UTF-16 and upload it again.") from None
    if re.search(r"[\x00-\x08\x0b\x0e-\x1f\x7f]", text):
        raise InputError("This file contains binary data. Upload plain text.")
    return Resume(text)


def parse_resume(name: str, data: bytes) -> Resume:
    parser = {".pdf": _pdf, ".docx": _docx, ".txt": _txt}.get(Path(name).suffix.lower())
    if not parser:
        raise InputError("Choose a PDF, DOCX or TXT resume.")
    if not data:
        raise InputError("This file is empty. Choose a resume with readable text.")
    if len(data) > MAX_BYTES:
        raise InputError("The resume exceeds 5 MB. Choose a smaller file.")
    try:
        result = parser(data)
    except InputError:
        raise
    except Exception:
        raise InputError("Could not read this document. Check the format or export it again.") from None
    if not result.text.strip():
        raise InputError("This document contains no readable text.")
    if len(result.text) > MAX_TEXT:
        raise InputError("The extracted resume is too long. Upload a shorter version.")
    if "\ufffd" in result.text or "\x00" in result.text:
        return Resume(result.text.replace("\x00", ""), result.pages,
                      result.warnings + ("Some characters could not be read. Check the preview.",))
    return result


def review_resume(text: str):
    """Use headings as clues, keeping short quotes for review in the UI."""
    sections = set()
    if re.search(r"\b[\w.+-]+@[\w.-]+\.\w+\b|(?<!\d)(?:\+?\d[ ()-]*){9,15}(?!\d)", text):
        sections.add("Contact")
    if re.search(r"(?:linkedin\.com/in/|github\.com/)[\w-]+", text, re.I):
        sections.add("Profile links")
    evidence = defaultdict(dict)
    current = "Other"
    generic = False
    for raw in text.splitlines():
        line = raw.strip(" \t•-*|")
        header = HEADER.match(line)
        if header:
            current = header.lastgroup
            sections.add(current)
        if current == "Experience" and re.match(r"(?:responsible for|worked on|helped with|duties included)\b", line, re.I):
            generic = True
        for skill in extract_skills(line):
            evidence[skill].setdefault(current, line)
    words = re.findall(r"\b[\w'-]+\b", text.lower())
    counts = Counter(name for _, _, name in skill_spans(text))
    counts.update(w for w in words if len(w) >= 5 and w not in ALIASES)
    return {
        "sections": sorted(sections), "evidence": dict(evidence),
        "words": len(words), "verbs": sorted(set(words) & ACTION_VERBS),
        "repeated": {w: n for w, n in counts.most_common(8) if n >= 4},
        "generic": generic,
    }
