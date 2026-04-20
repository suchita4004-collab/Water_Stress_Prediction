import urllib.request, json
url='http://127.0.0.1:5000/predict'
data=json.dumps({'features':{'crop_type':'Cotton','electricity_usage_level':'High','tanker_demand_per_month':10,'rainfall_gap_days':15}}).encode()
req=urllib.request.Request(url, data=data, headers={'Content-Type':'application/json'})
with urllib.request.urlopen(req) as r:
    print('status', r.status)
    print(r.read().decode())
