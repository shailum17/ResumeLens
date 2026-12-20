"""Keep original documents intact. Generate separate terms and skill tokens."""
import re
from collections import Counter

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

from .skill_extractor import WEB_OR_EMAIL, skill_spans

FILLER = set(ENGLISH_STOP_WORDS) | set("""
ability additional applicants application apply based benefits candidate candidates careers
company competitive description desired duties employer employment equal excellent experience
experienced familiar familiarity full good having highly include including job join knowledge
looking minimum need nice offer opportunity optional plus position preferred qualifications
qualification required requirement requirements responsibilities responsibility relevant role
salary seeking skills strong team time understanding using want work working years year
have must ideal demonstrated proven proficiency proficient bonus remote location office
""".split())
WORD = re.compile(r"[^\W\d_]{2,}", re.UNICODE)


def tokens(text: str, *, skills=True) -> list[str]:
    text = WEB_OR_EMAIL.sub(" ", text)
    output = []
    last = 0
    for start, end, name in skill_spans(text):
        output.extend(WORD.findall(text[last:start].casefold()))
        if skills:
            # Keep C++, C# and .NET distinct even through TF-IDF tokenization.
            output.append("skill_" + name.casefold().replace(" ", "_"))
        last = end
    output.extend(WORD.findall(text[last:].casefold()))
    return [w for w in output if w not in FILLER]


def role_keywords(job: str, resume: str):
    counts = Counter(w for w in tokens(job, skills=False) if len(w) > 2)
    found = set(tokens(resume, skills=False))
    terms = [word for word, _ in counts.most_common(15)]
    return {"matched": [t for t in terms if t in found], "missing": [t for t in terms if t not in found]}
