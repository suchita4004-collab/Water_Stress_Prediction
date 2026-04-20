# Water_Stress_Prediction_Jalgaon

Project skeleton for water stress prediction in Jalgaon.

- `dataset/` : source CSV data
- `src/` : training and preprocessing code
- `models/` : trained model artifact
- `backend/` : Flask API
- `frontend/` : simple UI
- `outputs/` : example outputs
- `report/` : final report (placeholder)

---

## Local development

1. Create and activate a virtual environment (recommended):

   - Windows (PowerShell):
     ```powershell
     py -3 -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```

2. Install backend dependencies:

   ```bash
   pip install -r backend/requirements.txt
   ```

3. Train the model (optional):

   ```bash
   python -m src.model.train_model
   ```

4. Run the backend (serves frontend at `/`):

   ```bash
   python -u backend/app.py
   ```

5. Open the app in your browser at: http://localhost:5000

---

## Store data in XAMPP MySQL

1. Start **Apache** and **MySQL** in XAMPP Control Panel.

2. Create the database in phpMyAdmin SQL tab:

   ```sql
   CREATE DATABASE IF NOT EXISTS water_stress;
   ```

3. Set environment variables (PowerShell) before starting Flask:

   ```powershell
   $env:DB_HOST="127.0.0.1"
   $env:DB_PORT="3306"
   $env:DB_USER="root"
   $env:DB_PASSWORD=""
   $env:DB_NAME="water_stress"
   $env:DB_TABLE="water_stress_records"
   $env:DB_PREDICTIONS_TABLE="water_stress_predictions"
   ```

4. Run backend:

   ```powershell
   python -u backend/app.py
   ```

5. Verify DB connection:

   - Open: `http://127.0.0.1:5000/api/db-status`
   - Should return `"connected": true`

6. Import CSV dataset into MySQL (optional, one-time):

   ```powershell
   Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:5000/api/dataset/import-local-csv" -ContentType "application/json" -Body "{}"
   ```

7. Every `/predict` call is now auto-saved into `water_stress_predictions`.

---

Quick tests:

- `scripts/test_inference.py` runs example predictions using the saved model.

Notes:

- If Flask or other packages are missing, install them using the requirements file.
- The backend serves the static frontend files so you can access the UI and invoke `/predict` from it.

