import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from models.predict import load_model, predict_risk

# Test model loading
print("Loading model...")
model = load_model()
print("Model loaded successfully")

# Test prediction
features = {
    "crop_type": "Cotton",
    "electricity_usage_level": "High",
    "tanker_demand_per_month": 10.0,
    "rainfall_gap_days": 15.0,
    "water_stress_index": 20.0
}

print("Testing prediction...")
result = predict_risk(features, model)
print(f"Result type: {type(result)}")
print(f"Result: {result}")