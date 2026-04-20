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

    Returns: str (label) for single sample or list[str] for multiple samples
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

    return preds[0] if len(preds) == 1 else preds.tolist()

