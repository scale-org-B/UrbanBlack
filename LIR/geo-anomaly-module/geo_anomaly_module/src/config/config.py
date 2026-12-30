import os
from dotenv import load_dotenv

load_dotenv()

# ================= DATABASE =================
DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "port": os.getenv("DB_PORT"),
    "dbname": os.getenv("DB_NAME"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
}

# ================= MAP APIs =================
GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")

OSRM_BASE_URL = os.getenv("OSRM_BASE_URL")
VALHALLA_BASE_URL = os.getenv("VALHALLA_BASE_URL")

# ================= REAL-TIME =================
KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS")
REDIS_URL = os.getenv("REDIS_URL")

# ================= APP =================
ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# ================= MODEL CONFIG =================
SPEED_THRESHOLD = 80
STOP_THRESHOLD = 2
DETOUR_DISTANCE_THRESHOLD = 200