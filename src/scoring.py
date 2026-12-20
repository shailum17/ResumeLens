"""Score a reviewed pair of documents. All consumers share the same breakdown."""
from dataclasses import dataclass
from datetime import date

from .jd_parser import parse_job
from .preprocessing import role_keywords, tokens
from .recommendations import suggest_revisions
from .resume_parser import CORE, SECTIONS, InputError, Resume, review_resume
from .similarity import calculate_similarity
from .skill_extractor import analyze_skills

WEIGHTS = {
    "Required skills": 40, "Text similarity": 30, "Preferred skills": 10,
    "Keyword coverage": 10, "Section completeness": 10,
}


@dataclass(frozen=True)
class Component:
    name: str
    score: float | None
    weight: int
    points: float | None


def weighted_score(scores: dict[str, float | None]) -> tuple[float, list[Component]]:
    available = sum(w for k, w in WEIGHTS.items() if scores[k] is not None)
    if not available:
        raise InputError("Add more detail to the resume and job posting before scoring.")
    rows = []
    for name, weight in WEIGHTS.items():
        score = scores[name]
        points = score * weight / available if score is not None else None
        rows.append(Component(name, score, weight, points))
    return round(sum(row.points or 0 for row in rows), 2), rows


def interpretation(score: float) -> str:
    for minimum, label in [
        (90, "Excellent alignment"), (75, "Strong alignment"), (60, "Moderate alignment"),
        (40, "Significant revisions may help"),
    ]:
        if score >= minimum:
            return label
    return "Limited overlap with the posting"


@dataclass
class Analysis:
    created: date
    score: float
    label: str
    components: list[Component]
    required: dict
    preferred: dict
    additional: list[str]
    keywords: dict
    health: dict
    job: dict
    tips: list[tuple[str, str]]
    pages: int | None
    warnings: tuple[str, ...]

    @property
    def available_weight(self):
        return sum(c.weight for c in self.components if c.score is not None)

    @property
    def matched(self):
        return self.required["matched"] + self.preferred["matched"]

    @property
    def missing(self):
        return self.required["missing"] + self.preferred["missing"]


def analyze(resume: Resume, posting: str, *, required=None, preferred=None, sections=None) -> Analysis:
    if not tokens(resume.text):
        raise InputError("Check the preview and add readable resume text before analyzing.")
    if not tokens(posting):
        raise InputError("Paste the job description, including specific duties or skills.")
    job = parse_job(posting)
    req = set(job["required"] if required is None else required)
    pref = set(job["preferred"] if preferred is None else preferred)
    if req & pref:
        raise InputError("Assign each skill to only one group. Check " + ", ".join(sorted(req & pref)) + ".")
    job["unclear"] = sorted(set(job["sources"]) - req - pref)
    job["required"], job["preferred"] = sorted(req), sorted(pref)
    health = review_resume(resume.text)
    if sections is not None:
        health["sections"] = sorted(set(sections) & set(SECTIONS))
    skills = set(health["evidence"])
    required_match = analyze_skills(skills, req)
    preferred_match = analyze_skills(skills, pref)
    keywords = role_keywords(posting, resume.text)
    term_count = len(keywords["matched"]) + len(keywords["missing"])
    core_count = len(set(CORE) & set(health["sections"]))
    scores = {
        "Required skills": required_match["score"],
        "Text similarity": calculate_similarity(resume.text, posting),
        "Preferred skills": preferred_match["score"],
        "Keyword coverage": round(len(keywords["matched"]) * 100 / term_count, 2) if term_count else None,
        "Section completeness": round(core_count * 100 / len(CORE), 2),
    }
    total, components = weighted_score(scores)
    tips = suggest_revisions(health, required_match, preferred_match, keywords)
    return Analysis(
        date.today(), total, interpretation(total), components, required_match, preferred_match,
        sorted(skills - req - pref), keywords, health, job, tips, resume.pages, resume.warnings,
    )
