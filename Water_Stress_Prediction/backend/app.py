# app.py - Flask API (Rule-based, NO ML MODEL)

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import pandas as pd
from datetime import date

# ---------------- App Setup ----------------
STATIC_DIR = Path(__file__).resolve().parent.parent / "frontend"
app = Flask(__name__, static_folder=str(STATIC_DIR), static_url_path="")
CORS(app)

# ---------------- Validation ----------------
EXPECTED_FIELDS = {
    'crop_type': str,
    'electricity_usage_level': str,
    'rainfall_gap_days': (int, float),
}

def validate_feature_dict(d):
    if not isinstance(d, dict):
        return False, "Each feature entry must be a JSON object"
    missing = [f for f in EXPECTED_FIELDS if f not in d]
    if missing:
        return False, f"Missing fields: {missing}"
    try:
        d['rainfall_gap_days'] = float(d['rainfall_gap_days'])
    except Exception:
        return False, "rainfall_gap_days must be numeric"
    return True, d

# ---------------- Rule-based Logic ----------------
def estimate_tanker(crop_type, rainfall_gap_days):
    base = {
        'sugarcane': 8,
        'cotton': 5,
        'soybean': 3,
        'wheat': 2,
        'rice': 6,
        'other': 4
    }
    crop = str(crop_type).lower()
    base_val = base.get(crop, 4)
    factor = max(0.5, rainfall_gap_days / 10)
    return round(base_val * factor, 1)

def rule_based_prediction(tanker, rainfall_gap):
    if rainfall_gap > 30 or tanker > 8:
        return "High"
    if rainfall_gap > 15 or tanker > 4:
        return "Medium"
    return "Low"

# ---------------- Routes ----------------
@app.route('/')
def index():
    return send_from_directory(app.static_folder, 'index.html')

@app.route('/predict', methods=['POST'])
def predict():
    data = request.json or {}
    features = data.get('features')

    if not features:
        return jsonify({'error': "Missing 'features'"}), 400

    single = isinstance(features, dict)
    features_list = [features] if single else features

    results = []
    for f in features_list:
        ok, f = validate_feature_dict(f)
        if not ok:
            return jsonify({'error': f}), 422

        tanker = estimate_tanker(f['crop_type'], f['rainfall_gap_days'])
        prediction = rule_based_prediction(tanker, f['rainfall_gap_days'])

        results.append({
            'prediction': prediction,
            'estimated_tanker': tanker
        })

    return jsonify(results[0] if single else {'results': results})

# ---------------- Dataset Helpers ----------------
def find_dataset_csv():
    base = Path(__file__).resolve().parents[1]
    csvs = list((base / 'dataset').glob('*.csv'))
    return csvs[0] if csvs else None

@app.route('/villages')
def villages():
    csv = find_dataset_csv()
    if not csv:
        return jsonify({'error': 'Dataset missing'}), 500

    df = pd.read_csv(csv)
    base_lat, base_lon = 21.0167, 75.5667
    out = []

    for i, r in df.iterrows():
        out.append({
            'village_name': str(r.get('village_name')),
            'crop_type': r.get('crop_type', ''),
            'rainfall_gap_days': float(r.get('rainfall_gap_days', 0)),
            'lat': base_lat + (i % 10) * 0.01,
            'lon': base_lon + (i % 10) * 0.01
        })
        if len(out) >= 200:
            break

    return jsonify({'villages': out})

@app.route('/village/<name>')
def village(name):
    csv = find_dataset_csv()
    if not csv:
        return jsonify({'error': 'Dataset missing'}), 500

    df = pd.read_csv(csv)
    row = df[df['village_name'].astype(str).str.lower() == name.lower()]
    if row.empty:
        return jsonify({'error': 'Village not found'}), 404

    r = row.iloc[0]
    tanker = estimate_tanker(r['crop_type'], r['rainfall_gap_days'])
    prediction = rule_based_prediction(tanker, r['rainfall_gap_days'])

    return jsonify({
        'features': {
            'crop_type': r['crop_type'],
            'rainfall_gap_days': r['rainfall_gap_days'],
            'estimated_tanker': tanker
        },
        'prediction': prediction
    })

# ---------------- Trend ----------------
def last_n_months(n=6):
    today = date.today()
    out = []
    for i in range(n):
        m = today.month - (n - 1 - i)
        y = today.year
        while m <= 0:
            m += 12
            y -= 1
        out.append(f"{y}-{m:02d}-01")
    return out

@app.route('/village/<name>/trend')
def trend(name):
    csv = find_dataset_csv()
    if not csv:
        return jsonify({'error': 'Dataset missing'}), 500

    df = pd.read_csv(csv)
    row = df[df['village_name'].astype(str).str.lower() == name.lower()]
    if row.empty:
        return jsonify({'error': 'Village not found'}), 404

    r = row.iloc[0]
    months = last_n_months()
    trend = []

    for i, m in enumerate(months):
        tanker = estimate_tanker(r['crop_type'], max(0, r['rainfall_gap_days'] - i))
        trend.append({
            'month': m,
            'prediction': rule_based_prediction(tanker, r['rainfall_gap_days']),
            'estimated_tanker': tanker
        })

    return jsonify({'trend': trend})

# ---------------- Run ----------------
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
