import sys
from pathlib import Path
import os
import csv
import re
from typing import Optional
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from models.predict import load_model, predict_risk

try:
    import mysql.connector
except Exception:
    mysql = None

app = Flask(__name__)
CORS(app)

# Load model lazily so server startup is fast and robust.
_MODEL_CACHE = None

STATIC_DIR = Path(__file__).resolve().parent.parent / "frontend"
DATASET_DIR = Path(__file__).resolve().parent.parent / "dataset"


def _db_table_name() -> str:
    table = os.getenv("DB_TABLE", "water_stress_records")
    if not re.fullmatch(r"[A-Za-z0-9_]+", table):
        raise ValueError("Invalid DB_TABLE. Use only letters, numbers, underscore.")
    return table


def _db_predictions_table_name() -> str:
    table = os.getenv("DB_PREDICTIONS_TABLE", "water_stress_predictions")
    if not re.fullmatch(r"[A-Za-z0-9_]+", table):
        raise ValueError("Invalid DB_PREDICTIONS_TABLE. Use only letters, numbers, underscore.")
    return table


def _get_db_connection():
    if mysql is None:
        raise RuntimeError("mysql-connector-python is not installed.")

    host = os.getenv("DB_HOST", "127.0.0.1")
    port = int(os.getenv("DB_PORT", "3306"))
    user = os.getenv("DB_USER", "root")
    password = os.getenv("DB_PASSWORD", "")
    database = os.getenv("DB_NAME", "water_stress")

    try:
        return mysql.connector.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database=database,
        )
    except Exception as exc:
        if "Unknown database" not in str(exc):
            raise

        bootstrap = mysql.connector.connect(
            host=host,
            port=port,
            user=user,
            password=password,
        )
        cur = bootstrap.cursor()
        cur.execute(f"CREATE DATABASE IF NOT EXISTS `{database}`")
        bootstrap.commit()
        cur.close()
        bootstrap.close()

        return mysql.connector.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database=database,
        )


def _ensure_dataset_table(conn, table: str):
    cur = conn.cursor()
    cur.execute(
        f"""
        CREATE TABLE IF NOT EXISTS `{table}` (
            id INT AUTO_INCREMENT PRIMARY KEY,
            village_name VARCHAR(120) NOT NULL,
            crop_type VARCHAR(60) NOT NULL,
            electricity_usage_level VARCHAR(30) NOT NULL,
            rainfall_gap_days FLOAT NOT NULL,
            tanker_demand_per_month FLOAT NOT NULL,
            water_stress_risk VARCHAR(20) NOT NULL,
            water_stress_index FLOAT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()
    cur.close()


def _ensure_predictions_table(conn, table: str):
    cur = conn.cursor()
    cur.execute(
        f"""
        CREATE TABLE IF NOT EXISTS `{table}` (
            id INT AUTO_INCREMENT PRIMARY KEY,
            village_name VARCHAR(120),
            crop_type VARCHAR(60) NOT NULL,
            electricity_usage_level VARCHAR(30) NOT NULL,
            rainfall_gap_days FLOAT NOT NULL,
            tanker_demand_per_month FLOAT NOT NULL,
            predicted_water_stress_level VARCHAR(20) NOT NULL,
            prediction_confidence FLOAT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()
    cur.close()


def _extract_prediction_confidence(probabilities) -> Optional[float]:
    if isinstance(probabilities, dict) and probabilities:
        try:
            return float(max(probabilities.values()))
        except Exception:
            return None
    return None


def _save_prediction_to_db(features: dict, result: dict):
    table = _db_predictions_table_name()
    conn = _get_db_connection()
    _ensure_predictions_table(conn, table)

    village_name = features.get("village_name")
    crop_type = features.get("crop_type")
    electricity_usage_level = features.get("electricity_usage_level")
    tanker_demand_per_month = float(features.get("tanker_demand_per_month", 0))
    rainfall_gap_days = float(features.get("rainfall_gap_days", 0))

    predicted_level = result.get("prediction")
    confidence = _extract_prediction_confidence(result.get("probabilities"))

    cur = conn.cursor()
    cur.execute(
        f"""
        INSERT INTO `{table}`
        (village_name, crop_type, electricity_usage_level, rainfall_gap_days,
         tanker_demand_per_month, predicted_water_stress_level, prediction_confidence)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        (
            village_name,
            crop_type,
            electricity_usage_level,
            rainfall_gap_days,
            tanker_demand_per_month,
            predicted_level,
            confidence,
        ),
    )
    conn.commit()
    cur.close()
    conn.close()


def _fetch_predictions_from_db(limit: int = 1000):
    table = _db_predictions_table_name()
    conn = _get_db_connection()
    _ensure_predictions_table(conn, table)
    cur = conn.cursor(dictionary=True)
    cur.execute(
        f"""
        SELECT id, village_name, crop_type, electricity_usage_level,
               rainfall_gap_days, tanker_demand_per_month,
               predicted_water_stress_level, prediction_confidence, created_at
        FROM `{table}`
        ORDER BY id DESC
        LIMIT %s
        """,
        (limit,),
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


def _get_model():
    global _MODEL_CACHE
    if _MODEL_CACHE is None:
        _MODEL_CACHE = load_model()
    return _MODEL_CACHE

@app.route("/")
def home():
    return send_from_directory(STATIC_DIR, "index.html")

# Named page routes (matches sidebar links)
@app.route("/dashboard")
def dashboard():
    return send_from_directory(STATIC_DIR, "dashboard.html")

@app.route("/prediction")
def prediction():
    return send_from_directory(STATIC_DIR, "index.html")

@app.route("/reports")
def reports():
    return send_from_directory(STATIC_DIR, "reports.html")

@app.route("/settings")
def settings():
    return send_from_directory(STATIC_DIR, "settings.html")

@app.route("/logout")
def logout():
    return send_from_directory(STATIC_DIR, "login.html")

@app.route("/login", methods=["POST"])
def login():
    data = request.get_json(force=True) or {}
    username = data.get("username", "").strip()
    password = data.get("password", "")
    # Simple admin credential check (extend with a DB for production)
    if username == "admin" and password == "admin123":
        return jsonify({"success": True,  "name": "Admin"})
    return jsonify({"success": False, "message": "Invalid username or password."}), 401


@app.route("/api/db-status", methods=["GET"])
def db_status():
    try:
        conn = _get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT 1")
        cur.fetchone()
        cur.close()
        conn.close()
        return jsonify(
            {
                "connected": True,
                "host": os.getenv("DB_HOST", "127.0.0.1"),
                "port": int(os.getenv("DB_PORT", "3306")),
                "database": os.getenv("DB_NAME", "water_stress"),
                "table": os.getenv("DB_TABLE", "water_stress_records"),
            }
        )
    except Exception as exc:
        return jsonify({"connected": False, "error": str(exc)}), 500


@app.route("/api/dataset/import-local-csv", methods=["POST"])
def import_local_csv_to_mysql():
    payload = request.get_json(silent=True) or {}
    csv_path = payload.get("csv_path") or str(DATASET_DIR / "water_stress_preprocessed.csv")
    truncate = bool(payload.get("truncate", False))

    if not Path(csv_path).exists():
        return jsonify({"error": f"CSV not found: {csv_path}"}), 404

    try:
        table = _db_table_name()
        conn = _get_db_connection()
        _ensure_dataset_table(conn, table)
        cur = conn.cursor()

        if truncate:
            cur.execute(f"TRUNCATE TABLE `{table}`")

        rows = []
        with open(csv_path, "r", encoding="utf-8") as fp:
            reader = csv.DictReader(fp)
            for row in reader:
                rows.append(
                    (
                        row["village_name"],
                        row["crop_type"],
                        row["electricity_usage_level"],
                        float(row["rainfall_gap_days"]),
                        float(row["tanker_demand_per_month"]),
                        row["water_stress_risk"],
                        float(row["water_stress_index"]),
                    )
                )

        if rows:
            cur.executemany(
                f"""
                INSERT INTO `{table}`
                (village_name, crop_type, electricity_usage_level, rainfall_gap_days,
                 tanker_demand_per_month, water_stress_risk, water_stress_index)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                rows,
            )
            conn.commit()

        inserted = len(rows)
        cur.close()
        conn.close()
        return jsonify({"success": True, "inserted": inserted, "table": table})
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 500


@app.route("/api/dataset", methods=["GET"])
def get_dataset_rows():
    try:
        limit = int(request.args.get("limit", 100))
        if limit < 1:
            limit = 1
        if limit > 2000:
            limit = 2000

        table = _db_table_name()
        conn = _get_db_connection()
        _ensure_dataset_table(conn, table)

        cur = conn.cursor(dictionary=True)
        cur.execute(
            f"""
            SELECT id, village_name, crop_type, electricity_usage_level,
                   rainfall_gap_days, tanker_demand_per_month,
                   water_stress_risk, water_stress_index, created_at
            FROM `{table}`
            ORDER BY id DESC
            LIMIT %s
            """,
            (limit,),
        )
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return jsonify({"count": len(rows), "rows": rows})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/predictions", methods=["GET"])
def get_predictions_rows():
    try:
        limit = int(request.args.get("limit", 1000))
        if limit < 1:
            limit = 1
        if limit > 5000:
            limit = 5000

        rows = _fetch_predictions_from_db(limit=limit)
        data = []
        for row in rows:
            confidence = row.get("prediction_confidence")
            probs = {}
            level = row.get("predicted_water_stress_level")
            if confidence is not None and level in {"High", "Medium", "Low"}:
                probs[level] = float(confidence)

            data.append(
                {
                    "id": row.get("id"),
                    "timestamp": row.get("created_at"),
                    "village": row.get("village_name"),
                    "crop_type": row.get("crop_type"),
                    "electricity_usage_level": row.get("electricity_usage_level"),
                    "rainfall_gap_days": row.get("rainfall_gap_days"),
                    "tanker_demand_per_month": row.get("tanker_demand_per_month"),
                    "water_stress_level": level,
                    "probabilities": probs,
                }
            )

        return jsonify({"count": len(data), "rows": data})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500

@app.route("/<path:filename>")
def frontend_assets(filename):
    target = STATIC_DIR / filename
    if target.exists() and target.is_file():
        return send_from_directory(STATIC_DIR, filename)
    return jsonify({"error": "Not found"}), 404

@app.route("/predict", methods=["POST"])
def predict():
    data = request.get_json(silent=True) or {}
    features = data.get('features', {}) if isinstance(data, dict) else {}

    if isinstance(data, dict) and isinstance(features, dict):
        if not features.get("village_name") and data.get("village_name"):
            features["village_name"] = data.get("village_name")
        if not features.get("village_name") and data.get("village"):
            features["village_name"] = data.get("village")

    # Extract features
    crop_type = features.get("crop_type")
    electricity_usage_level = features.get("electricity_usage_level")
    tanker_demand_per_month = float(features.get("tanker_demand_per_month", 0))
    rainfall_gap_days = float(features.get("rainfall_gap_days", 0))

    # Add default water_stress_index
    water_stress_index = 20.0

    feature_dict = {
        "village_name": features.get("village_name"),
        "crop_type": crop_type,
        "electricity_usage_level": electricity_usage_level,
        "tanker_demand_per_month": tanker_demand_per_month,
        "rainfall_gap_days": rainfall_gap_days,
        "water_stress_index": water_stress_index
    }

    result = predict_risk(feature_dict, _get_model())

    db_saved = False
    db_error = None
    try:
        _save_prediction_to_db(feature_dict, result)
        db_saved = True
    except Exception as exc:
        db_error = str(exc)

    response = {
        "Water Stress Level": result['prediction'],
        "Probabilities": result['probabilities'],
        "db_saved": db_saved,
    }
    if db_error:
        response["db_error"] = db_error
    return jsonify(response)

if __name__ == "__main__":
    debug_mode = os.getenv("FLASK_DEBUG", "0") == "1"
    app.run(host="127.0.0.1", port=5000, debug=debug_mode, use_reloader=False)
