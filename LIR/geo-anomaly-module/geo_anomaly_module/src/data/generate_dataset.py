import pandas as pd
import random

random.seed(42)

data = []

BASE_LAT = 18.5204
BASE_LNG = 73.8567

for i in range(10000):
    # Base position, with location noise for realism
    lat = BASE_LAT + random.uniform(-0.05, 0.05) + random.gauss(0, 0.001)
    lng = BASE_LNG + random.uniform(-0.05, 0.05) + random.gauss(0, 0.001)

    # Add speed noise to base random speed
    base_speed = random.uniform(20, 100)
    speed_noise = random.gauss(0, 2)
    speed = max(0, min(140, base_speed + speed_noise))

    # Harder anomalies / borderline
    rand = random.random()
    if rand < 0.72:
        # normal plus noise
        is_anomaly = 0
    elif rand < 0.82:
        # borderline high or low speeds
        speed = random.uniform(70, 95)
        is_anomaly = 1
    elif rand < 0.91:
        # clear high speed anomaly
        speed = random.uniform(95, 140)
        is_anomaly = 1
    else:
        # stop/near stop anomaly
        speed = random.uniform(0, 8)
        is_anomaly = 1

    # partial anomaly (minor route deviation, not speed)
    if 0.91 <= rand < 0.95:
        lat += random.uniform(0.1, 0.2)
        lng += random.uniform(0.1, 0.2)
        is_anomaly = 1

    bearing = random.randint(0, 360)

    data.append({
        "driverId": f"D{random.randint(1, 50)}",
        "lat": round(lat, 6),
        "lng": round(lng, 6),
        "speed": float(round(speed, 2)),
        "bearing": bearing,
        "is_anomaly": int(is_anomaly)
    })

# Save to files

df = pd.DataFrame(data)
df.to_csv("data/raw/large_driver_data.csv", index=False)
df.to_csv("data/raw/labeled_driver_data.csv", index=False)

print("✅ Large dataset generated (10,000 rows) with noise and edge anomaly cases")