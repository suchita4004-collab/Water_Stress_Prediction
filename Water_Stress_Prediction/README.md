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

Quick tests:

- `scripts/test_inference.py` runs example predictions using the saved model.

Notes:

- If Flask or other packages are missing, install them using the requirements file.
- The backend serves the static frontend files so you can access the UI and invoke `/predict` from it.

