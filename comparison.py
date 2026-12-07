
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from url_investigator import investigate_message


# 1. Compare message with individual website sections
def compare_website(message, content):

    sections = []

    for key in ["title", "description"]:
        if content.get(key):
            sections.append((key, content[key]))

    for key in ["headings", "paragraphs", "buttons"]:
        for text in content.get(key, []):
            if text.strip():
                sections.append((key, text))

    columns = ["SECTION", "TEXT", "SIMILARITY"]

    if not sections or not message.strip():
        return pd.DataFrame(columns=columns)

    texts = [message] + [
        text for section, text in sections
    ]

    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        stop_words="english"
    )

    try:
        vectors = vectorizer.fit_transform(texts)

    except ValueError as error:

        if "empty vocabulary" in str(error):
            return pd.DataFrame(columns=columns)

        raise

    similarities = cosine_similarity(
        vectors[0:1],
        vectors[1:]
    ).flatten()

    results = pd.DataFrame({
        "SECTION": [s[0] for s in sections],
        "TEXT": [s[1] for s in sections],
        "SIMILARITY": similarities
    })

    return results.sort_values(
        "SIMILARITY",
        ascending=False
    ).reset_index(drop=True)


# 2. Investigate URLs and compare website content
def analyze_message_urls(message, api_key=None):

    report = investigate_message(message, api_key)

    for investigation in report["investigations"]:

        investigation["comparison"] = {
            "status": "unavailable",
            "highest_similarity": None,
            "best_match": None,
            "top_matches": []
        }

        if investigation["status"] != "completed":
            continue

        content = investigation.get("content")

        if not content:
            continue

        comparison = compare_website(message, content)

        if comparison.empty:
            continue

        best = comparison.iloc[0]

        investigation["comparison"] = {
            "status": "completed",
            "method": "TF-IDF Cosine Similarity",

            "highest_similarity": float(
                best["SIMILARITY"]
            ),

            "best_match": {
                "section": best["SECTION"],
                "text": best["TEXT"]
            },

            "top_matches": comparison.head(5).to_dict(
                orient="records"
            )
        }

    return report
