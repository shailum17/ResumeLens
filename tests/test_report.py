from pathlib import Path

import pymupdf

from src.report_generator import generate_report
from src.resume_parser import Resume, parse_resume
from src.scoring import analyze


def test_report_matches_analysis(tmp_path):
    samples = Path(__file__).parents[1] / "samples"
    resume = parse_resume("sample.pdf", (samples / "sample_resume.pdf").read_bytes())
    result = analyze(resume, (samples / "sample_jd.txt").read_text())
    data = generate_report(result)
    (tmp_path / "report.pdf").write_bytes(data)
    with pymupdf.open(stream=data, filetype="pdf") as report:
        assert len(report) == 2
        text = "\n".join(page.get_text() for page in report)
    assert f"{result.score:.2f} / 100" in text
    assert result.created.strftime("%d %B %Y") in text
    for part in result.components:
        assert part.name in text and f"{part.score:.2f}%" in text and f"{part.points:.2f}" in text
    assert all(skill in text for skill in result.matched + result.missing)
    assert result.tips[0][0] in text and "alex@example.org" not in text


def test_missing_components_and_long_manual_checks():
    job = "Python preferred.\n" + "\n".join(f"{i} years of experience in <design> & analytics." for i in range(50))
    data = generate_report(analyze(Resume("Skills: Python"), job))
    with pymupdf.open(stream=data, filetype="pdf") as report:
        assert "Excluded" in report[0].get_text()
        assert "49 years" in report[-1].get_text()
