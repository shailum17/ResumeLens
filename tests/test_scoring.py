from pathlib import Path

import pytest

from src.resume_parser import InputError, Resume, parse_resume
from src.scoring import WEIGHTS, analyze, interpretation, weighted_score


def test_worked_example_and_weight_normalization():
    scores = dict(zip(WEIGHTS, [80, 70, 60, 90, 100]))
    total, rows = weighted_score(scores)
    assert total == 78 and [r.points for r in rows] == [32, 21, 6, 9, 10]
    scores["Preferred skills"] = None
    assert weighted_score(scores)[0] == 80
    with pytest.raises(InputError):
        weighted_score(dict.fromkeys(WEIGHTS))


@pytest.mark.parametrize("score,label", [(90, "Excellent"), (89.99, "Strong"), (75, "Strong"),
                                         (60, "Moderate"), (40, "Significant"), (39.99, "Limited")])
def test_thresholds(score, label):
    assert interpretation(score).startswith(label)


@pytest.mark.parametrize("resume,job", [("", "Python"), ("Python", " "), ("the and", "SQL"), ("SQL", "!!")])
def test_no_usable_evidence(resume, job):
    with pytest.raises(InputError):
        analyze(Resume(resume), job)


def test_absent_skills_are_excluded_and_unclear_stays_visible():
    result = analyze(Resume("Built analytics using SQL"), "Analytics with SQL")
    assert result.job["unclear"] == ["SQL"]
    assert result.required["score"] is None and result.preferred["score"] is None
    assert result.available_weight == 50
    assert result.score == round(sum(c.points or 0 for c in result.components), 2)


def test_review_overrides_and_optional_sections():
    r = Resume("Skills: SQL and Python")
    result = analyze(r, "SQL Python Java", required=["SQL"], preferred=["Python"],
                     sections=["Contact", "Education", "Skills", "Experience"])
    assert result.job["unclear"] == ["Java"]
    assert result.preferred["score"] == result.required["score"] == 100
    assert result.components[-1].score == 100
    assert result.additional == []
    assert any("SQL" in body for _, body in result.tips)
    with pytest.raises(InputError):
        analyze(r, "SQL", required=["SQL"], preferred=["SQL"])


def test_sample_analysis():
    samples = Path(__file__).parents[1] / "samples"
    resume = parse_resume("r.pdf", (samples / "sample_resume.pdf").read_bytes())
    result = analyze(resume, (samples / "sample_jd.txt").read_text())
    assert result.required["score"] == 71.43
    assert result.preferred["score"] == 0
    assert result.additional == ["React"]
    assert result.components[-1].score == 100
    assert any("Git" in text for _, text in result.tips)
    assert any("bullets" in title for title, _ in result.tips)
