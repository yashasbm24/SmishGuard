
import joblib
import tokenizer

from pathlib import Path
from html import unescape

MODEL_PATH = Path(__file__).resolve().parent / "message_classifier.joblib"

message_classifier = joblib.load(MODEL_PATH)


def analyze_message_text(message):

    normalized_message = unescape(unescape(message))

    prediction = message_classifier.predict(
        [normalized_message]
    )[0]

    probabilities = message_classifier.predict_proba(
        [normalized_message]
    )[0]

    return {
        "prediction": str(prediction),
        "probabilities": {
            str(label): float(probability)
            for label, probability in zip(
                message_classifier.classes_,
                probabilities
            )
        }
    }
