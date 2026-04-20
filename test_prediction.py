import requests
import json

# Test the prediction endpoint with login
session = requests.Session()
url = 'http://localhost:5000'

# First, login
login_response = session.post(f'{url}/login', json={'username': 'admin', 'password': 'admin123'})
print(f"Login Status Code: {login_response.status_code}")
if login_response.status_code != 200:
    print(f"Login failed: {login_response.text}")
    exit(1)

# Now test the prediction
features = {
    "crop_type": "Cotton",
    "electricity_usage_level": "High",
    "tanker_demand_per_month": 10.0,
    "rainfall_gap_days": 15.0
}

response = session.post(f'{url}/predict', json={"features": features})
print(f"Prediction Status Code: {response.status_code}")
print(f"Response: {response.json()}")