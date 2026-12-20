"""Rule-based cues are editable suggestions, never inferred qualifications."""
import re

from .skill_extractor import extract_skills

PREFERRED = re.compile(
    r"\b(?:prefer(?:red|ence|able|ably)?|nice[- ]to[- ]haves?|bonus|desirable|optional|a plus|advantageous|not required)\b", re.I
)
REQUIRED = re.compile(
    r"\b(?:require(?:d|ments?|s)?|must(?:[- ]haves?)?|essential|minimum|mandatory|core skills|"
    r"qualifications|experience (?:in|with)|proficien(?:cy|t) (?:in|with)|need(?:ed)?)\b", re.I
)
MANUAL = re.compile(
    r"\b(?:\d+\+?\s*(?:years?|yrs?)|bachelor\w*|master\w*|degree|education|ph\.?d|diploma|graduate|certifi(?:cation|ed))\b", re.I
)
RESET = re.compile(r"^(?:about|benefits|responsibilities|what (?:you|we)|the role|duties|our team)\b", re.I)


def parse_job(text: str) -> dict:
    skills = {"required": set(), "preferred": set(), "unclear": set()}
    manual, sources = [], {}
    section = "unclear"
    for raw in text.splitlines():
        line = raw.strip(" \t#•*-")
        if not line:
            continue
        if RESET.match(line):
            section = "unclear"
        heading, sep, tail = line.partition(":")
        if sep or (len(line.split()) < 6 and not extract_skills(line)):
            if PREFERRED.search(heading):
                section = "preferred"
            elif REQUIRED.search(heading):
                section = "required"
        for sentence in re.split(r"(?<=[.!?;])\s+|,\s*(?:but\s+)?(?=(?:preferred|nice to have|required|must have)\b)", line, flags=re.I):
            if MANUAL.search(sentence) and sentence not in manual:
                manual.append(sentence)
            group = section
            if PREFERRED.search(sentence):
                group = "preferred"
            elif REQUIRED.search(sentence) and (section != "preferred" or re.search(r"\b(required|must|mandatory)\b", sentence, re.I)):
                group = "required"
            for name in extract_skills(sentence):
                skills[group].add(name)
                sources.setdefault(name, sentence)
    # If a posting repeats a skill, an explicit requirement takes precedence.
    skills["preferred"] -= skills["required"]
    skills["unclear"] -= skills["required"] | skills["preferred"]
    return {**{k: sorted(v) for k, v in skills.items()}, "manual": manual, "sources": sources}
