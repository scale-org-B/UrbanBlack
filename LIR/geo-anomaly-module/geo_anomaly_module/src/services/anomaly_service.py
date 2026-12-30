from src.models.predict_model import predict_with_score
from src.services.map_service import get_route
from src.utils.geo_utils import deviation_from_route
from src.config.config import (
    SPEED_THRESHOLD,
    DETOUR_DISTANCE_THRESHOLD,
    STOP_THRESHOLD
)
from src.db.db_queries import save_anomaly
from src.utils.logger import logger
from datetime import datetime


def detect_anomaly(data, route_points=None):

    # ✅ Input validation
    required_fields = ["lat", "lng", "speed"]
    for field in required_fields:
        if field not in data:
            raise ValueError(f"{field} is required")

    # Extract metadata
    ride_id = data.get("ride_id", "unknown")
    driver_id = data.get("driver_id", "unknown")

    # Example usage
    if data.get("destination"):
        route = get_route(
            (data["lat"], data["lng"]),
            data["destination"]
        )

    # 🤖 ML prediction
    prediction, score = predict_with_score(data)

    # 🎯 Decision logic (ALL INSIDE FUNCTION)
    if data["speed"] > SPEED_THRESHOLD:
        anomaly = "SPEED"
        severity = "HIGH"
        anomaly_type = "SPEED_ANOMALY"

    elif data["speed"] < STOP_THRESHOLD:
        anomaly = "STOP"
        severity = "MEDIUM"
        anomaly_type = "STOP_ANOMALY"

    elif route_points:
        deviation = deviation_from_route(
            (data["lat"], data["lng"]),
            route_points
        )
        if deviation > DETOUR_DISTANCE_THRESHOLD:
            anomaly = "DETOUR"
            severity = "HIGH"
            anomaly_type = "DETOUR_ANOMALY"
        else:
            anomaly = "NORMAL"
            severity = "LOW"
            anomaly_type = "NORMAL"

    elif prediction == -1:
        anomaly = "ML_ANOMALY"
        severity = "MEDIUM"
        anomaly_type = "ML_DETECTED_ANOMALY"

    else:
        anomaly = "NORMAL"
        severity = "LOW"
        anomaly_type = "NORMAL"

    result = {
        "ride_id": ride_id,
        "driver_id": driver_id,
        "lat": data["lat"],
        "lng": data["lng"],
        "anomaly": anomaly,
        "anomaly_type": anomaly_type,
        "severity": severity,
        "score": float(score),
        "description": f"Detected {anomaly_type} at ({data['lat']},{data['lng']})",
        "detected_at": datetime.now().isoformat(),
        "status": "new"
    }

    # 💾 Save to DB (optional)
    try:
        save_anomaly(result)
        logger.info(f"Anomaly saved: {result}")
    except Exception as e:
        logger.warning(f"DB save failed (continuing): {e}")
        result["db_error"] = str(e)

    return result