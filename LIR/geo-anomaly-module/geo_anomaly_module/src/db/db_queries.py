from src.db.db import conn
from src.utils.logger import logger


def save_anomaly(data):
    if conn is None:
        logger.error("DB connection failed, skipping insert")
        return

    try:
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO lir_geo_anomaly_events 
            (ride_id, driver_id, anomaly_type, severity, score, lat, lng, description, detected_at, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            data.get("ride_id", "unknown"),
            data.get("driver_id", "unknown"), 
            data["anomaly_type"],
            data["severity"],
            data["score"],
            data.get("lat", None),
            data.get("lng", None),
            data.get("description", ""),
            data["detected_at"],
            data.get("status", "new")
        ))

        conn.commit()
        cur.close()

        logger.info("Anomaly saved to DB")

    except Exception as e:
        logger.error(f"DB Insert Error: {e}")