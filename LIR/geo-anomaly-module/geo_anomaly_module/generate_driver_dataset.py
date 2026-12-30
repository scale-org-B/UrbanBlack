import pandas as pd
import random

OUTPUT_PATH = "data/raw/driver_locations_dataset.csv"
N = 5000
BASE_LAT = 18.5204
BASE_LNG = 73.8567

rows = []
for _ in range(N):
    lat = BASE_LAT + random.uniform(-0.05, 0.05)
    lng = BASE_LNG + random.uniform(-0.05, 0.05)
    rand = random.random()

    if rand < 0.70:
        speedKmh = random.uniform(30, 70)   # normal
    elif rand < 0.90:
        speedKmh = random.uniform(80, 120)  # high speed
    else:
        speedKmh = random.uniform(0, 5)     # stop

    bearing = random.uniform(0, 360)

    rows.append({
        "lat": round(lat, 6),
        "lng": round(lng, 6),
        "speedKmh": round(speedKmh, 2),
        "bearing": round(bearing, 2)
    })

df = pd.DataFrame(rows)
df.to_csv(OUTPUT_PATH, index=False)

print("Dataset created successfully")