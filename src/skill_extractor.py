"""Single-pass, longest-first skill recognition shared by both parsers."""
import json
import re
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
WEB_OR_EMAIL = re.compile(r"(?:https?://|www\.|(?:github|linkedin)\.com/)\S+|(?<!\S)\S+@\S+", re.I)


def load_data(name: str):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


CATEGORIES = {s: group for group, skills in load_data("skills.json").items() for s in skills}
ALIASES = {s.casefold(): s for s in CATEGORIES}
for canonical, variants in load_data("aliases.json").items():
    ALIASES.update({v.casefold(): canonical for v in variants})

# Match punctuation before tokenization. A dot before "js" can belong to an
# unknown library, and "Java" inside "JavaScript" is not separate evidence.
_PATTERN = re.compile(
    r"(?<![\w.])(?:"
    + "|".join(re.escape(k).replace(r"\ ", r"\s+") for k in sorted(ALIASES, key=len, reverse=True))
    + r")(?![\w+#])",
    re.I,
)


def skill_spans(text: str):
    # Preserve offsets but never credit a profile URL or email as a skill.
    masked = WEB_OR_EMAIL.sub(lambda m: " " * len(m[0]), text)
    for match in _PATTERN.finditer(masked):
        name = ALIASES.get(" ".join(match[0].casefold().split()))
        if not name or (name == "Go" and match[0] == "go"):
            continue
        yield match.start(), match.end(), name


def extract_skills(text: str) -> set[str]:
    return {name for _, _, name in skill_spans(text)}


def analyze_skills(resume, requested):
    requested = set(requested)
    matched = set(resume) & requested
    return {
        "matched": sorted(matched),
        "missing": sorted(requested - matched),
        "score": round(100 * len(matched) / len(requested), 2) if requested else None,
    }
