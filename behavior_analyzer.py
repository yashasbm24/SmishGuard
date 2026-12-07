
import json
import os

from pathlib import Path
from collections import Counter, defaultdict
from datetime import datetime
from sklearn.metrics.pairwise import cosine_similarity

from action_analyzer import (
    detect_actions,
    detect_context_signals
)

from hierarchical_nlp import get_feature_extractor


MAX_HISTORY = 50
MIN_HISTORY = 3

HISTORY_DIR = Path.home() / "SmishGuard_private"
HISTORY_DIR.mkdir(exist_ok=True)

HISTORY_PATH = HISTORY_DIR / "sender_history.json"


def load_history():

    if not HISTORY_PATH.exists():
        return defaultdict(list)

    with open(HISTORY_PATH, encoding="utf-8") as f:
        return defaultdict(list, json.load(f))


sender_history = load_history()


def save_history():

    temp_path = HISTORY_PATH.with_suffix(".tmp")

    with open(temp_path, "w", encoding="utf-8") as f:

        json.dump(
            dict(sender_history),
            f,
            indent=2,
            ensure_ascii=False
        )

    os.replace(temp_path, HISTORY_PATH)


def add_to_history(
    sender_id,
    text,
    prediction,
    verified=False
):

    record = {
        "text": text,
        "prediction": prediction,
        "actions": detect_actions(text),
        "signals": detect_context_signals(text),
        "verified": verified,
        "timestamp": datetime.now().isoformat()
    }

    sender_history[sender_id].append(record)

    sender_history[sender_id] = (
        sender_history[sender_id][-MAX_HISTORY:]
    )

    save_history()


def analyze_sender_behavior(sender_id, text):

    history = sender_history.get(sender_id, [])

    trusted_history = [
        record for record in history
        if record["verified"]
    ]

    result = {
        "message_count": len(history),
        "verified_count": len(trusted_history),
        "classification_distribution": {},
        "average_similarity": None,
        "maximum_similarity": None,
        "unfamiliar_actions": [],
        "unusual_signals": [],
        "behavior_status": "insufficient_history"
    }

    if len(trusted_history) < MIN_HISTORY:
        return result

    previous_texts = [
        record["text"]
        for record in trusted_history
    ]

    features = get_feature_extractor("B")

    previous_vectors = features.transform(previous_texts)
    current_vector = features.transform([text])

    similarities = cosine_similarity(
        current_vector,
        previous_vectors
    )[0]

    result["average_similarity"] = round(
        float(similarities.mean()), 4
    )

    result["maximum_similarity"] = round(
        float(similarities.max()), 4
    )

    result["classification_distribution"] = dict(
        Counter(
            record["prediction"]
            for record in trusted_history
        )
    )

    previous_actions = {
        action
        for record in trusted_history
        for action in record["actions"]
        if action != "no_action_detected"
    }

    current_actions = set(detect_actions(text))
    current_actions.discard("no_action_detected")

    previous_signals = {
        signal
        for record in trusted_history
        for signal in record["signals"]
    }

    current_signals = set(
        detect_context_signals(text)
    )

    result["unfamiliar_actions"] = sorted(
        current_actions - previous_actions
    )

    result["unusual_signals"] = sorted(
        current_signals - previous_signals
    )

    if (
        result["unfamiliar_actions"]
        or result["unusual_signals"]
    ):

        result["behavior_status"] = "new_behavior"

    elif result["maximum_similarity"] >= 0.50:

        result["behavior_status"] = "consistent"

    else:

        result["behavior_status"] = "low_similarity"

    return result


def get_sender_history(sender_id):

    return sender_history.get(sender_id, [])


def clear_sender_history(sender_id):

    sender_history.pop(sender_id, None)
    save_history()
