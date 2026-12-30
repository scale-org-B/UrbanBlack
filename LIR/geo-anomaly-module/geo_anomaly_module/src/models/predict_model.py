import os
import pandas as pd
import joblib
from src.models.evaluate_model import engineer_features, rule_based_override

model = None
scaler = None
metadata = None

if os.path.exists("model/anomaly_model.pkl"):
    model = joblib.load("model/anomaly_model.pkl")

if os.path.exists("model/scaler.pkl"):
    scaler = joblib.load("model/scaler.pkl")

if os.path.exists("model/model_metadata.pkl"):
    metadata = joblib.load("model/model_metadata.pkl")


def predict_with_score(data):
    if model is None or scaler is None or metadata is None:
        return 1, 0.0

    df = pd.DataFrame([data])

    if "speedKmh" in df.columns:
        df.rename(columns={"speedKmh": "speed"}, inplace=True)

    features = engineer_features(df)
    scaled = scaler.transform(features)

    prob = model.predict_proba(scaled)[0][1] if hasattr(model, "predict_proba") else 0.0

    threshold = metadata.get("threshold", 0.5)

    final_pred = 1 if prob > threshold else 0

    return final_pred, float(prob)
