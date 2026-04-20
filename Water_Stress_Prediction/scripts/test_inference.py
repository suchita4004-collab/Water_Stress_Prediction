import sys
from pathlib import Path

# Fix path to allow importing from the parent directory
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from models import predict

model = predict.load_model()

sample = {
    "crop_type": "Cotton",
    "electricity_usage_level": "High",
    "tanker_demand_per_month": 10,
    "rainfall_gap_days": 15,
}

print('Single sample ->', predict.predict_risk(sample, model=model))

batch = [
    sample, 
    {"crop_type": "Banana", "electricity_usage_level": "Low", "tanker_demand_per_month": 12, "rainfall_gap_days": 20}
]
print('Batch ->', predict.predict_risk(batch, model=model))
