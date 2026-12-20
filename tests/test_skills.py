from pathlib import Path

from src.jd_parser import parse_job
from src.resume_parser import parse_resume, review_resume
from src.skill_extractor import analyze_skills, extract_skills


def test_sample_job():
    job = parse_job((Path(__file__).parents[1] / "samples/sample_jd.txt").read_text())
    assert set(job["required"]) == {"Python", "FastAPI", "SQL", "Docker", "AWS", "Git", "REST API"}
    assert job["preferred"] == ["CI/CD", "Kubernetes"]
    assert len(job["manual"]) == 2
    sample = Path(__file__).parents[1] / "samples/sample_resume.pdf"
    resume = parse_resume(sample.name, sample.read_bytes())
    skills = review_resume(resume.text)["evidence"]
    assert analyze_skills(skills, job["required"])["missing"] == ["AWS", "Docker"]
    assert set(skills) - set(job["required"]) == {"React"}


def test_unique_aliases_and_punctuation():
    assert extract_skills("C++ C# .NET NodeJS Node.js React.js ReactJS React Postgres RESTful APIs JS K8s") == {
        "C++", "C#", ".NET", "Node.js", "React", "PostgreSQL", "REST API", "JavaScript", "Kubernetes"
    }
    assert extract_skills("JavaScript NoSQL GitHub Actions go home") == {"JavaScript", "NoSQL", "GitHub Actions"}


def test_coverage():
    assert analyze_skills(["React"], ["Python"])["score"] == 0
    assert analyze_skills(["React"], [])["score"] is None
    assert analyze_skills(["React"], ["React", "React", "Python"])["score"] == 50
