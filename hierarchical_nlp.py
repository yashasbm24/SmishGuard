
import sys
import joblib
import numpy as np
import pandas as pd

from pathlib import Path
from functools import lru_cache


MODEL_DIR = Path(__file__).resolve().parent / "hierarchical_models"

if str(MODEL_DIR) not in sys.path:
    sys.path.insert(0, str(MODEL_DIR))


MODEL_FILES = {
    "B": {
        "stage1": "model_b_stage1.joblib",
        "stage2": "model_b_stage2.joblib"
    },
    "D": {
        "stage1": "model_d_stage1.joblib",
        "stage2": "model_d_stage2.joblib"
    },
    # Same data and split as B, but links and email
    # addresses are replaced with placeholder words
    # (hierarchical_models/text_preprocessing.py)
    "E": {
        "stage1": "model_e_stage1.joblib",
        "stage2": "model_e_stage2.joblib"
    }
}


@lru_cache(maxsize=3)
def load_models(model_version="B"):

    if model_version not in MODEL_FILES:
        raise ValueError("Model version must be B, D or E.")

    files = MODEL_FILES[model_version]

    stage1 = joblib.load(
        MODEL_DIR / files["stage1"]
    )

    stage2 = joblib.load(
        MODEL_DIR / files["stage2"]
    )

    return stage1, stage2


def hierarchical_predict(messages, model_version="B"):

    stage1, stage2 = load_models(model_version)

    messages = pd.Series(messages).reset_index(drop=True)

    stage1_predictions = stage1.predict(messages)

    predictions = np.full(
        len(messages), "ham", dtype=object
    )

    mask = stage1_predictions == "non_ham"

    if mask.any():
        predictions[mask] = stage2.predict(messages[mask])

    return predictions


def analyze_text(text, model_version="B"):

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Message cannot be empty.")

    stage1, stage2 = load_models(model_version)

    stage1_prediction = stage1.predict([text])[0]

    stage1_probs = dict(zip(
        stage1.classes_,
        stage1.predict_proba([text])[0]
    ))

    result = {
        "model_version": model_version,
        "stage1_prediction": str(stage1_prediction),
        "stage1_scores": {
            str(k): float(v)
            for k, v in stage1_probs.items()
        },
        "stage2_prediction": None,
        "stage2_scores": None,
        "final_prediction": "ham"
    }

    if stage1_prediction == "non_ham":

        stage2_prediction = stage2.predict([text])[0]

        stage2_probs = dict(zip(
            stage2.classes_,
            stage2.predict_proba([text])[0]
        ))

        result["stage2_prediction"] = str(
            stage2_prediction
        )

        result["stage2_scores"] = {
            str(k): float(v)
            for k, v in stage2_probs.items()
        }

        result["final_prediction"] = str(
            stage2_prediction
        )

    return result


def get_feature_extractor(model_version="B"):

    stage1, _ = load_models(model_version)

    return stage1.named_steps["features"]
