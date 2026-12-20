from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .preprocessing import tokens


def calculate_similarity(resume: str, job_description: str) -> float:
    documents = [" ".join(tokens(text)) for text in (resume, job_description)]
    if not all(documents):
        return 0.0
    vectorizer = TfidfVectorizer(
        analyzer="word", tokenizer=str.split, token_pattern=None,
        lowercase=False, ngram_range=(1, 2), sublinear_tf=True,
    )
    vectors = vectorizer.fit_transform(documents)
    return round(float(cosine_similarity(vectors[0], vectors[1])[0, 0]) * 100, 2)
