import joblib
import pandas as pd
from pathlib import Path

# Load model saved by training script
MODEL_PATH = Path(__file__).resolve().parent / "model.pkl"


def to_dense(X):
    """Convert sparse matrix to dense array if needed."""
    try:
        return X.toarray()
    except AttributeError:
        return X


def load_model():
    """Load and return the saved objects dict (contains 'pipeline' and 'label_encoder')."""
    obj = joblib.load(MODEL_PATH)
    return obj


def predict_risk(features, model=None):
    """Predict water stress risk.

    features: dict (single sample) or list[dict]
    model: object returned by load_model() (optional)

    Returns: dict with 'prediction' and 'probabilities' for single sample, or list[dict] for multiple samples
    """
    if model is None:
        model = load_model()

    pipeline = model["pipeline"]
    label_encoder = model["label_encoder"]

    if isinstance(features, dict):
        df = pd.DataFrame([features])
    elif isinstance(features, list):
        df = pd.DataFrame(features)
    else:
        raise ValueError("features must be a dict or a list of dicts")

    preds_enc = pipeline.predict(df)
    preds = label_encoder.inverse_transform(preds_enc)
    
    # Get probabilities
    probs_enc = pipeline.predict_proba(df)
    # Create probability dict with class labels
    class_names = label_encoder.classes_
    probabilities = {}
    for i, class_name in enumerate(class_names):
        probabilities[class_name] = float(probs_enc[0][i]) if len(probs_enc) == 1 else [float(p[i]) for p in probs_enc]

    if len(preds) == 1:
        return {
            'prediction': preds[0],
            'probabilities': probabilities
        }
    else:
        return [{'prediction': pred, 'probabilities': prob} for pred, prob in zip(preds, probabilities)]

