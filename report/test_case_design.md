# Test Case Design - Water Stress Prediction System

## Scope
- Functional testing for authentication, prediction, dashboard, reports, settings, and support tickets
- API testing for Flask endpoints
- Data testing for CSV import and dataset retrieval
- Reliability and negative testing for invalid inputs

## Environment
- Backend: Flask app (`backend/app.py`)
- Frontend: Static HTML/CSS/JS pages in `frontend/`
- Model: `models/predict.py`
- Browser storage: `localStorage` (prediction history, settings, support tickets)
- Optional DB: MySQL for dataset APIs

## Test Case Table

| TC ID | Module | Objective | Preconditions | Test Data | Steps | Expected Result | Priority | Type |
|---|---|---|---|---|---|---|---|---|
| TC-001 | Auth | Validate admin login success | Backend running | username=admin, password=admin123 | POST /login with valid credentials | HTTP 200, `{success:true}`, name returned | P1 | Positive |
| TC-002 | Auth | Validate admin login failure | Backend running | username=admin, password=wrong | POST /login with invalid password | HTTP 401, `{success:false}` with message | P1 | Negative |
| TC-003 | Auth | Validate empty login payload handling | Backend running | `{}` | POST /login with empty JSON | HTTP 401, no server crash | P2 | Negative |
| TC-004 | Prediction API | Validate prediction success with valid features | Backend running, model loaded | crop=Cotton, electricity=High, tanker=10, gap=15 | POST /predict with valid features | HTTP 200 with `Water Stress Level` and `Probabilities` | P1 | Positive |
| TC-005 | Prediction API | Validate prediction with boundary zero values | Backend running | tanker=0, gap=0 | POST /predict | Valid prediction response, no crash | P1 | Boundary |
| TC-006 | Prediction API | Validate prediction with high numeric values | Backend running | tanker=9999, gap=365 | POST /predict | Valid JSON response, no timeout/crash | P2 | Boundary |
| TC-007 | Prediction API | Validate missing partial features handling | Backend running | omit crop_type | POST /predict with incomplete features | Graceful handling (response returned), no traceback | P1 | Negative |
| TC-008 | Prediction API | Validate malformed JSON request handling | Backend running | malformed payload | POST /predict with invalid JSON | Proper error response, no internal crash | P1 | Negative |
| TC-009 | DB Status API | Validate DB status when DB is available | MySQL configured and reachable | N/A | GET /api/db-status | HTTP 200, `connected:true`, host/db/table returned | P2 | Positive |
| TC-010 | DB Status API | Validate DB status when DB is unavailable | MySQL stopped or wrong config | N/A | GET /api/db-status | HTTP 500, `connected:false` with error | P2 | Negative |
| TC-011 | Dataset Import API | Validate local CSV import success | MySQL available, CSV exists | default CSV path | POST /api/dataset/import-local-csv | `success:true`, `inserted>0` | P1 | Positive |
| TC-012 | Dataset Import API | Validate CSV import with truncate=true | MySQL available | `{"truncate":true}` | Import twice with truncate true | Table reset then reloaded, clean row set | P2 | Positive |
| TC-013 | Dataset Import API | Validate CSV path not found | Backend running | invalid csv_path | POST import-local-csv with bad path | HTTP 404 with `CSV not found` | P1 | Negative |
| TC-014 | Dataset API | Validate default dataset fetch | MySQL table exists | N/A | GET /api/dataset | JSON with `count` and `rows` list | P2 | Positive |
| TC-015 | Dataset API | Validate limit lower bound | MySQL table exists | limit=0 | GET /api/dataset?limit=0 | Returns at least 1 bounded by API logic | P3 | Boundary |
| TC-016 | Dataset API | Validate limit upper cap | MySQL table exists | limit=99999 | GET /api/dataset?limit=99999 | Rows capped at 2000 max | P3 | Boundary |
| TC-017 | Home UI | Validate prediction form required fields | App opened at / | leave village empty | Submit form | Client shows validation error and blocks submit | P1 | Negative |
| TC-018 | Home UI | Validate prediction result panel display | App running | valid form values | Submit from index page | Result panel visible with prediction and confidence/probabilities | P1 | Positive |
| TC-019 | Home UI | Validate history persistence after prediction | Prediction completed | valid prediction done | Check localStorage `prediction_history` | New entry added at top with timestamp and fields | P1 | Positive |
| TC-020 | Dashboard UI | Validate dashboard card binding | localStorage contains prediction data | existing predicted values | Open dashboard.html | Village/crop/gap/electricity/tanker cards populated | P1 | Positive |
| TC-021 | Dashboard UI | Validate gauge and trend chart rendering | Dashboard opened | any prediction level | Open dashboard and observe visuals | Gauge and trend chart render without JS errors | P2 | Positive |
| TC-022 | Dashboard UI | Validate map load and locate status | Dashboard opened | known village (e.g., Pachora) | Open dashboard and trigger locate | Map loads, marker/circle shown, status updates | P2 | Positive |
| TC-023 | Reports UI | Validate reports stats counters | localStorage has multiple history entries | mixed High/Medium/Low entries | Open reports.html | Total and category counts match stored data | P1 | Positive |
| TC-024 | Reports UI | Validate reports table rendering | history exists | entries with all fields | Open reports.html | Table rows map correctly to saved predictions | P1 | Positive |
| TC-025 | Reports UI | Validate export CSV behavior | history exists | N/A | Click Export CSV | CSV download starts with expected columns | P2 | Positive |
| TC-026 | Reports UI | Validate clear history behavior | history exists | N/A | Click Clear | History removed and empty-state message shown | P2 | Negative |
| TC-027 | Settings UI | Validate save settings persistence | settings page opened | profile/defaults values | Save all settings and refresh page | Values persist from localStorage and reload correctly | P1 | Positive |
| TC-028 | Settings UI | Validate reset settings | settings already saved | N/A | Click Reset to Defaults | Stored keys removed, defaults restored | P2 | Negative |
| TC-029 | Support Chat | Validate urgent issue creates support ticket | Chat widget available | message includes “issue/error/help” | Send chat message with issue text | Ticket added to `support_tickets` with status `open` | P1 | Positive |
| TC-030 | Admin Support UI | Validate admin ticket response flow | support tickets exist | response text | Open admin_support.html, open ticket, send response | Response appended under ticket and status updates appropriately | P1 | Positive |

## Entry / Exit Criteria

### Entry Criteria
- Flask backend starts successfully
- Frontend pages are accessible
- Model artifact can be loaded
- Test data available (CSV and sample form inputs)

### Exit Criteria
- All P1 tests executed
- 100% pass for P1, and no unresolved blocker defects
- Critical APIs (`/login`, `/predict`) stable under negative tests

## Defect Severity Guide
- **Critical**: App crash, prediction endpoint unavailable, data loss
- **High**: Wrong prediction response format, login bypass/failure on valid credentials
- **Medium**: UI mismatch, chart/map partial failure
- **Low**: Minor text/layout issues, non-blocking warnings

## Notes
- Current expected login for success is `admin/admin123`.
- If MySQL is not configured, DB-related cases (TC-009 to TC-016) should be marked as **Blocked/Not Executed** for that run.
