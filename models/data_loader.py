import pandas as pd

def load_data():
    # Load proxy datasets
    crop = pd.read_csv("data/crop_data.csv")
    electricity = pd.read_csv("data/electricity_usage.csv")
    tanker = pd.read_csv("data/tanker_demand.csv")
    rainfall = pd.read_csv("data/rainfall_data.csv")

    # Merge all datasets on village_id
    df = crop.merge(electricity, on="village_id")
    df = df.merge(tanker, on="village_id")
    df = df.merge(rainfall, on="village_id")

    return df
