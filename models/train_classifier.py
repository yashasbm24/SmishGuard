import csv
import math
import pickle
import random
from collections import defaultdict, Counter
from sandbox.preprocessor import clean_text_for_nlp

# 1. Load Data
data_path = "data/processed/sms_cleaned.csv"
print(f"Loading dataset from {data_path}...")

data = []
with open(data_path, mode="r", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    for row in reader:
        label = row.get("LABEL", "").strip().lower()
        text = row.get("TEXT", "")
        if label and text:
            data.append((label, clean_text_for_nlp(text)))

print(f"Total samples loaded: {len(data)}")
counts = Counter(d[0] for d in data)
print("Class breakdown:", dict(counts))

# 2. Stratified Train / Test Split (80 / 20)
random.seed(42)
by_class = defaultdict(list)
for label, text in data:
    by_class[label].append(text)

train_data, test_data = [], []
for label, texts in by_class.items():
    random.shuffle(texts)
    split_idx = int(0.8 * len(texts))
    for t in texts[:split_idx]:
        train_data.append((label, t))
    for t in texts[split_idx:]:
        test_data.append((label, t))

# 3. TF-IDF & Multinomial Naive Bayes (Pure Python)
def extract_ngrams(text):
    words = text.split()
    # Unigrams + Bigrams
    unigrams = words
    bigrams = [f"{words[i]}_{words[i+1]}" for i in range(len(words)-1)]
    return unigrams + bigrams

print("\nComputing document frequencies and building vocabulary...")
doc_count = len(train_data)
df = defaultdict(int)
for _, text in train_data:
    unique_tokens = set(extract_ngrams(text))
    for tok in unique_tokens:
        df[tok] += 1

# Prune infrequent tokens to maintain performance
min_df = 2
vocab = {tok for tok, cnt in df.items() if cnt >= min_df}
idf = {tok: math.log((doc_count + 1) / (df[tok] + 1)) + 1.0 for tok in vocab}

# Train Naive Bayes with TF-IDF weights
class_doc_counts = Counter(label for label, _ in train_data)
class_priors = {c: math.log(cnt / doc_count) for c, cnt in class_doc_counts.items()}
class_token_weights = defaultdict(lambda: defaultdict(float))
class_totals = defaultdict(float)

for label, text in train_data:
    tokens = [t for t in extract_ngrams(text) if t in vocab]
    token_counts = Counter(tokens)
    for tok, count in token_counts.items():
        tf = 1 + math.log(count)
        weight = tf * idf[tok]
        class_token_weights[label][tok] += weight
        class_totals[label] += weight

vocab_size = len(vocab)
alpha = 1.0  # Laplace smoothing

def predict_single(text):
    tokens = [t for t in extract_ngrams(text) if t in vocab]
    token_counts = Counter(tokens)
    scores = {}
    for c in class_priors:
        log_prob = class_priors[c]
        denom = class_totals[c] + alpha * vocab_size
        for tok, count in token_counts.items():
            num = class_token_weights[c][tok] + alpha
            log_prob += count * math.log(num / denom)
        scores[c] = log_prob
    return max(scores, key=scores.get)

# 4. Evaluation
print("\n--- Evaluating on Test Set ---")
correct = 0
matrix = defaultdict(lambda: defaultdict(int))
for true_label, text in test_data:
    pred = predict_single(text)
    matrix[true_label][pred] += 1
    if pred == true_label:
        correct += 1

classes = sorted(list(class_priors.keys()))
print(f"Overall Accuracy: {correct / len(test_data):.4f}\n")
print(f"{'Class':<12} {'Precision':<12} {'Recall':<12} {'F1-Score':<12}")
for c in classes:
    tp = matrix[c][c]
    fp = sum(matrix[other][c] for other in classes if other != c)
    fn = sum(matrix[c][other] for other in classes if other != c)
    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
    print(f"{c:<12} {prec:<12.4f} {rec:<12.4f} {f1:<12.4f}")

# 5. Save Artifact
model_bundle = {
    "vocab": vocab,
    "idf": idf,
    "class_priors": class_priors,
    "class_token_weights": {label: dict(weights) for label, weights in class_token_weights.items()},
    "class_totals": dict(class_totals),
    "alpha": alpha,
    "vocab_size": vocab_size
}

with open("models/text_classifier.pkl", "wb") as f:
    pickle.dump(model_bundle, f)

print("\nModel saved successfully to models/text_classifier.pkl (No C-DLL dependencies)")