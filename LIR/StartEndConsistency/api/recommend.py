from fastapi import FastAPI
import pandas as pd
import joblib
import googlemaps

from utils.db import fetch_data
from config.settings import GOOGLE_MAPS_API_KEY, MODEL_PATH

app = FastAPI()

# Load model
model = joblib.load(MODEL_PATH)

# Google Maps client
gmaps = googlemaps.Client(key=GOOGLE_MAPS_API_KEY)


@app.get("/")
def home():
    return {"message": "API Running 🚀"}


@app.get("/recommend/{driver_id}")
def recommend(driver_id: str):

    # ================= QUERY =================
    query = f"""
    SELECT 
        r.id AS ride_id,
        r.driver_id,
        r.ride_km,
        r.duration_min,
        r.fare,
        r.requested_at,
        ds.shift_end,
        r.pickup_lat,
        r.pickup_lng,
        r.drop_lat,
        r.drop_lng
    FROM rides r
    JOIN driver_shifts ds ON r.driver_id = ds.driver_id
    WHERE r.driver_id = '{driver_id}'
    LIMIT 100
    """

    df = fetch_data(query)

    if df.empty:
        return {"message": "No data found for this driver"}

    # ================= FEATURE ENGINEERING =================
    df["requested_at"] = pd.to_datetime(df["requested_at"])
    df["shift_end"] = pd.to_datetime(df["shift_end"])

    df["hour"] = df["requested_at"].dt.hour

    df["remaining_time"] = (
        (df["shift_end"] - df["requested_at"]).dt.total_seconds() / 60
    )

    # IMPORTANT: must match training
    df["distance_proxy"] = df["ride_km"]

    features = [
        "ride_km",
        "duration_min",
        "fare",
        "hour",
        "remaining_time",
        "distance_proxy"
    ]

    # ================= MODEL PREDICTION =================
    df["score"] = model.predict(df[features])

    # Sort best rides
    df = df.sort_values(by="score", ascending=False)

    # ================= GOOGLE MAPS =================
    results = []

    for _, row in df.head(5).iterrows():
        try:
            origin = f"{row['pickup_lat']},{row['pickup_lng']}"
            destination = f"{row['drop_lat']},{row['drop_lng']}"

            directions = gmaps.directions(origin, destination)

            if directions:
                leg = directions[0]["legs"][0]
                distance = leg["distance"]["text"]
                duration = leg["duration"]["text"]
            else:
                distance = None
                duration = None

        except Exception:
            distance = None
            duration = None

        results.append({
            "ride_id": row["ride_id"],
            "driver_id": row["driver_id"],
            "score": float(row["score"]),
            "fare": float(row["fare"]),
            "ride_km": float(row["ride_km"]),
            "estimated_distance": distance,
            "estimated_time": duration,
            "reason": f"Recommended due to good distance ({row['ride_km']} km) and available shift time ({row['remaining_time']:.1f} mins)"
        })

    return results