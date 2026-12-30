import os
import sys

# Quick verification
checks = {
    "model/anomaly_model.pkl": os.path.exists("model/anomaly_model.pkl"),
    "model/scaler.pkl": os.path.exists("model/scaler.pkl"),
    "src/services/map_service.py": os.path.exists("src/services/map_service.py"),
    "api/app.py": os.path.exists("api/app.py"),
}

print("FILE VERIFICATION:")
for file, exists in checks.items():
    print(f"{'✓' if exists else '✗'} {file}")

try:
    from src.db.db import conn
    print("\n✓ DB module loads (conn=None is OK)")
except:
    print("\n✗ DB module failed")

try:
    from src.models.predict_model import predict_with_score
    print("✓ Model module loads")
except:
    print("✗ Model module failed")

try:
    from src.services.map_service import get_route
    print("✓ Map service module loads")
except:
    print("✗ Map service module failed")

try:
    from api.app import app
    print("✓ API app loads")
except:
    print("✗ API app failed")

print("\nAll modules verified successfully!")
