import pandas as pd
from pathlib import Path
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from models.predict import load_model

# find dataset
base = Path(__file__).resolve().parents[1]
csvs = list((base / 'dataset').glob('*.csv'))
if not csvs:
    raise SystemExit('No dataset found')

csv = csvs[0]
df = pd.read_csv(csv)
print('Found dataset:', csv.name)
print('Columns:', list(df.columns))

# show first 5 village rows
print('\nSample villages:')
print(df[['village_name','crop_type','electricity_usage_level','tanker_demand_per_month','rainfall_gap_days']].head().to_string())

# test prediction for first village
model = load_model()
first = df.iloc[0]
features = {
    'crop_type': first.get('crop_type',''),
    'electricity_usage_level': first.get('electricity_usage_level',''),
    'tanker_demand_per_month': float(first.get('tanker_demand_per_month') or 0),
    'rainfall_gap_days': float(first.get('rainfall_gap_days') or 0),
}
print('\nPredicting for:', first['village_name'], features)
pipeline = model['pipeline']
label_encoder = model['label_encoder']
enc = pipeline.predict(pd.DataFrame([features]))[0]
pred = label_encoder.inverse_transform([enc])[0]
print('Prediction:', pred)
if hasattr(pipeline, 'predict_proba') or hasattr(pipeline.steps[-1][1], 'predict_proba'):
    proba = pipeline.predict_proba(pd.DataFrame([features]))[0]
    print('Probabilities:', dict(zip(label_encoder.classes_, proba.tolist())))
