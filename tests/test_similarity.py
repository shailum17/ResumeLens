from src.preprocessing import role_keywords
from src.similarity import calculate_similarity


def test_similarity():
    assert calculate_similarity("ReactJS and AWS", "React Amazon Web Services") == 100
    assert calculate_similarity("C++", "C#") == 0
    assert calculate_similarity("   ", "Python") == 0
    assert calculate_similarity("the and a", "the and a") == 0


def test_keywords_exclude_skills_and_fillers():
    assert role_keywords("Required: Python, SQL and analytics, analytics reporting", "Python analytics") == {
        "matched": ["analytics"], "missing": ["reporting"]
    }
