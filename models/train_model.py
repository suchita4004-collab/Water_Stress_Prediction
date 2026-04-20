import pandas as pd
from pathlib import Path
import joblib

from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import OneHotEncoder, StandardScaler, LabelEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.ensemble import GradientBoostingClassifier

# -------------------------------------------------
# Paths
# -------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "dataset" / "water_stress_preprocessed.csv"
MODEL_PATH = Path(__file__).resolve().parent / "model.pkl"

# -------------------------------------------------
# Load dataset
# -------------------------------------------------
df = pd.read_csv(DATA_PATH)

# -------------------------------------------------
# 🔥 HIGH-ACCURACY TARGET ENGINEERING
# -------------------------------------------------
df["binary_risk"] = df["water_stress_risk"].map(
    {
        "Low": "Low",
        "Medium": "High",   # merge
        "High": "High"
    }
)

# -------------------------------------------------
# Features & Target
# -------------------------------------------------
FEATURES = [
    "crop_type",
    "electricity_usage_level",
    "rainfall_gap_days",
    "tanker_demand_per_month",
    "water_stress_index"
]

X = df[FEATURES]
y = df["binary_risk"]

# -------------------------------------------------
# Encode target
# -------------------------------------------------
label_encoder = LabelEncoder()
y_encoded = label_encoder.fit_transform(y)

# -------------------------------------------------
# Preprocessing
# -------------------------------------------------
numeric_features = [
    "rainfall_gap_days",
    "tanker_demand_per_month",
    "water_stress_index"
]

categorical_features = [
    "crop_type",
    "electricity_usage_level"
]

preprocessor = ColumnTransformer(
    transformers=[
        ("num", StandardScaler(), numeric_features),
        ("cat", OneHotEncoder(handle_unknown="ignore"), categorical_features),
    ]
)

# -------------------------------------------------
# Gradient Boosting (optimized for accuracy)
# -------------------------------------------------
model = GradientBoostingClassifier(
    n_estimators=400,
    learning_rate=0.04,
    max_depth=3,
    subsample=0.9,
    random_state=42
)

pipeline = Pipeline(
    steps=[
        ("preprocessor", preprocessor),
        ("classifier", model),
    ]
)

# -------------------------------------------------
# Train / Test Split
# -------------------------------------------------
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y_encoded,
    test_size=0.25,
    stratify=y_encoded,
    random_state=42
)

# -------------------------------------------------
# Cross Validation
# -------------------------------------------------
cv_scores = cross_val_score(pipeline, X_train, y_train, cv=5)

print(f"\nCross-validation Accuracy (mean): {cv_scores.mean():.3f}")
print(f"Cross-validation Accuracy (std):  {cv_scores.std():.3f}")

# -------------------------------------------------
# Train model
# -------------------------------------------------
pipeline.fit(X_train, y_train)

# -------------------------------------------------
# Evaluation
# -------------------------------------------------
preds = pipeline.predict(X_test)

print(f"\nTest Accuracy: {accuracy_score(y_test, preds):.3f}\n")

print("Confusion Matrix:")
print(confusion_matrix(y_test, preds))

print("\nClassification Report:")
print(
    classification_report(
        y_test,
        preds,
        target_names=label_encoder.classes_
    )
)

# -------------------------------------------------
# Save model
# -------------------------------------------------
joblib.dump(
    {
        "pipeline": pipeline,
        "label_encoder": label_encoder
    },
    MODEL_PATH
)

print("\n✅  model trained and saved")
print(f"📁 Saved at → {MODEL_PATH}")
