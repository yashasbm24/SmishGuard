"""Reproduce the submitted split, model, baselines and evaluation files.

Run from the project root: python -m foundation.train.
The existing curated CSV is the reproducible input. Its earlier curation history
is not inferred or silently reconstructed from the original source CSV.
Training dependencies are optional; see requirements-train.txt. By default a
repeat run writes under reports/retrained_foundation and preserves the shipped
runtime model. Use --output to choose another destination.
"""
import argparse
import csv
import hashlib
import json
import platform
import sys
from collections import Counter, defaultdict
from pathlib import Path

from . import ROOT
from .classifier import CLASSES, TextClassifier, train_model
from .preprocessing import clean_text_for_nlp


def read_unique(path):
    with open(path, encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not {"LABEL", "TEXT"}.issubset(reader.fieldnames or []):
            raise ValueError("Training CSV must contain LABEL and TEXT columns")
        rows = list(reader)
    if not rows:
        raise ValueError("Training CSV contains no message rows")
    groups = defaultdict(list)
    for row in rows:
        label = row["LABEL"].strip().lower()
        if label not in CLASSES:
            raise ValueError(f"Unexpected dataset label: {label}")
        text = clean_text_for_nlp(row["TEXT"])
        # Punctuation-only messages can yield an empty feature vector. Keep that
        # group to reproduce the documented experiment; its prediction uses priors.
        groups[text].append(label)
    conflicts = {key: value for key, value in groups.items() if len(set(value)) > 1}
    pairs = [(key, labels[0]) for key, labels in groups.items() if key not in conflicts]
    return pairs, {"input_rows": len(rows), "normalized_groups": len(groups),
                   "conflicting_groups": len(conflicts),
                   "quarantined_rows": sum(len(v) for v in conflicts.values()),
                   "collapsed_same_label_duplicates": sum(len(v) - 1 for k, v in groups.items() if k not in conflicts),
                   "retained_rows": len(pairs), "class_counts": dict(Counter(label for _, label in pairs))}


def _write_csv(path, headers, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(headers)
        writer.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/processed/sms_cleaned.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "reports/retrained_foundation",
                        help="Output directory; default preserves the shipped runtime model")
    args = parser.parse_args(argv)
    if not args.data.is_file():
        print(f"Training data was not found: {args.data.resolve()}", file=sys.stderr)
        print("Provide a curated CSV with --data, or restore data/processed/sms_cleaned.csv:", file=sys.stderr)
        print("  python -m foundation.train --data path/to/sms_cleaned.csv", file=sys.stderr)
        return 2
    try:
        import sklearn
        from sklearn.model_selection import train_test_split
        from sklearn.pipeline import make_pipeline
        from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
        from sklearn.naive_bayes import MultinomialNB
        from sklearn.linear_model import LogisticRegression
        from sklearn.dummy import DummyClassifier
        from sklearn.metrics import accuracy_score, f1_score, classification_report, confusion_matrix
    except ImportError:
        print("Optional training dependencies are missing or incomplete.", file=sys.stderr)
        print("From the project root, using your selected Python environment, run:", file=sys.stderr)
        print("  python -m pip install -r requirements-train.txt", file=sys.stderr)
        print("  python -m foundation.train", file=sys.stderr)
        print("See README.md for explicit Windows and macOS/Linux virtual-environment commands.", file=sys.stderr)
        return 2
    try:
        pairs, audit = read_unique(args.data)
    except (OSError, ValueError, KeyError, TypeError, csv.Error) as exc:
        print(f"Could not read the curated training CSV: {exc}", file=sys.stderr)
        print("Expected LABEL and TEXT columns with ham, spam and smishing labels.", file=sys.stderr)
        return 2
    texts, labels = [p[0] for p in pairs], [p[1] for p in pairs]
    xtrain, xtest, ytrain, ytest = train_test_split(
        texts, labels, test_size=0.2, stratify=labels, random_state=42)
    overlap = len(set(xtrain) & set(xtest))
    if overlap:
        raise ValueError("Normalized training/test overlap detected")
    output = args.output.resolve()
    for name in ("models", "data/splits", "outputs/metrics"):
        (output / name).mkdir(parents=True, exist_ok=True)
    bundle = train_model(xtrain, ytrain)
    bundle["training_metadata"] = {"seed": 42, "train_rows": len(xtrain), "test_rows": len(xtest),
                                    "dataset_sha256": hashlib.sha256(args.data.read_bytes()).hexdigest()}
    model_path = output / "models/text_classifier.json"
    model_path.write_text(json.dumps(bundle, sort_keys=True, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    custom = TextClassifier.load(model_path)
    predictions = [custom.predict(t)["label"] for t in xtest]
    results = []

    def record(name, pred):
        report = classification_report(ytest, pred, labels=CLASSES, output_dict=True, zero_division=0)
        results.append({"name": name, "accuracy": accuracy_score(ytest, pred),
                        "macro_f1": f1_score(ytest, pred, average="macro"),
                        "smishing_recall": report["smishing"]["recall"], "report": report,
                        "confusion_matrix": confusion_matrix(ytest, pred, labels=CLASSES).tolist()})

    record("Project custom classifier", predictions)
    baselines = [
        ("Majority class", DummyClassifier(strategy="most_frequent")),
        ("Count + Naive Bayes", make_pipeline(CountVectorizer(ngram_range=(1, 2), min_df=2), MultinomialNB(alpha=1.0))),
        ("TF-IDF + Logistic Regression", make_pipeline(TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True),
                                                       LogisticRegression(max_iter=1000, random_state=42))),
    ]
    for name, estimator in baselines:
        estimator.fit(xtrain, ytrain)
        record(name, estimator.predict(xtest))
    summary = {"dataset_sha256": bundle["training_metadata"]["dataset_sha256"], "audit": audit,
               "seed": 42, "train_rows": len(xtrain), "test_rows": len(xtest),
               "train_class_counts": dict(Counter(ytrain)), "test_class_counts": dict(Counter(ytest)),
               "exact_normalized_overlap": overlap, "class_order": CLASSES,
               "model_sha256": hashlib.sha256(model_path.read_bytes()).hexdigest(),
               "python": sys.version.split()[0], "sklearn": sklearn.__version__, "platform": platform.platform(),
               "results": results, "limitations": ["One stratified holdout, no significance test",
                   "Exact normalization groups only; near-duplicate campaign templates may remain",
                   "Dataset includes LLM-generated content", "No independent real-world dataset or transformer benchmark",
                   "Text-only metrics; URL branch has no measured predictive uplift",
                   "Model scores are uncalibrated"]}
    metrics = output / "outputs/metrics"
    (metrics / "evaluation.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    (metrics / "dataset_audit.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    _write_csv(metrics / "comparison.csv", ["method", "accuracy", "macro_f1", "smishing_recall"],
               [(r["name"], r["accuracy"], r["macro_f1"], r["smishing_recall"]) for r in results])
    _write_csv(metrics / "custom_test_predictions.csv", ["true_label", "predicted_label", "normalized_text"],
               zip(ytest, predictions, xtest))
    for name, xs, ys in [("train", xtrain, ytrain), ("test", xtest, ytest)]:
        _write_csv(output / f"data/splits/{name}.csv", ["LABEL", "TEXT"], zip(ys, xs))
    manifest = {"seed": 42, "data_sha256": summary["dataset_sha256"],
                "train_text_sha256": [hashlib.sha256(t.encode()).hexdigest() for t in xtrain],
                "test_text_sha256": [hashlib.sha256(t.encode()).hexdigest() for t in xtest]}
    (output / "data/splits/manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Model saved: {model_path}")
    print(f"Rows: train={len(xtrain)}, test={len(xtest)}, normalized overlap={overlap}")
    for r in results:
        print(f"{r['name']}: accuracy={r['accuracy']:.4%}, macro-F1={r['macro_f1']:.4%}, smishing recall={r['smishing_recall']:.4%}")
    print("Protocol: one random stratified holdout after exact normalized deduplication; not a campaign-grouped evaluation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
