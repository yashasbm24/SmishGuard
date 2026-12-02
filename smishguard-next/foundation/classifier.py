"""Portable implementation of the project's custom weighted Naive Bayes scorer.

Training accumulates (1 + log count) * IDF as class token weights. Prediction
uses token counts and the resulting smoothed class likelihoods. This explicitly
preserves the original hybrid scoring rule, rather than claiming a standard
TF-IDF inference pipeline. Evaluation, CLI and GUI call this same implementation.
"""
import json
import math
from collections import Counter, defaultdict
from . import MODEL_PATH
from .preprocessing import clean_text_for_nlp, extract_ngrams

CLASSES = ["ham", "spam", "smishing"]


def train_model(texts, labels, min_df=2, alpha=1.0):
    if not texts or len(texts) != len(labels) or set(labels) != set(CLASSES):
        raise ValueError("Training requires nonempty aligned data with all three classes")
    normalized = [clean_text_for_nlp(t) for t in texts]
    df = Counter()
    for text in normalized:
        df.update(set(extract_ngrams(text)))
    vocab = sorted(t for t, count in df.items() if count >= min_df)
    vocab_set = set(vocab)
    idf = {t: math.log((len(texts) + 1) / (df[t] + 1)) + 1 for t in vocab}
    weights = {c: defaultdict(float) for c in CLASSES}
    totals = {c: 0.0 for c in CLASSES}
    counts = Counter(labels)
    for text, label in zip(normalized, labels):
        for token, count in Counter(t for t in extract_ngrams(text) if t in vocab_set).items():
            weight = (1 + math.log(count)) * idf[token]
            weights[label][token] += weight
            totals[label] += weight
    return {"schema_version": 1, "algorithm": "custom_weighted_naive_bayes",
            "classes": CLASSES, "vocab": vocab, "idf": idf,
            "class_priors": {c: math.log(counts[c] / len(labels)) for c in CLASSES},
            "class_token_weights": {c: dict(weights[c]) for c in CLASSES},
            "class_totals": totals, "alpha": alpha, "vocab_size": len(vocab)}


class TextClassifier:
    def __init__(self, bundle):
        if bundle.get("schema_version") != 1 or bundle.get("classes") != CLASSES:
            raise ValueError("Unsupported model format; run python -m smishguard.train")
        self.bundle = bundle
        self.vocab = set(bundle["vocab"])

    @classmethod
    def load(cls, path=MODEL_PATH):
        with open(path, encoding="utf-8") as stream:
            return cls(json.load(stream))

    def predict(self, text):
        if not isinstance(text, str):
            raise ValueError("Classifier input must be a string")
        tokens = Counter(t for t in extract_ngrams(clean_text_for_nlp(text)) if t in self.vocab)
        b = self.bundle
        scores = {}
        for c in CLASSES:
            denom = b["class_totals"][c] + b["alpha"] * b["vocab_size"]
            scores[c] = b["class_priors"][c] + sum(
                count * math.log((b["class_token_weights"][c].get(t, 0.0) + b["alpha"]) / denom)
                for t, count in tokens.items())
        top = max(scores.values())
        exp = {c: math.exp(v - top) for c, v in scores.items()}
        total = sum(exp.values())
        return {"label": max(scores, key=scores.get),
                "model_scores": {c: exp[c] / total for c in CLASSES},
                "recognized_token_count": sum(tokens.values()),
                "score_note": "Normalized model scores are not calibrated probabilities."}
