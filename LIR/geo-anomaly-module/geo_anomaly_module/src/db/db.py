import psycopg2
from src.config.config import DB_CONFIG

try:
    conn = psycopg2.connect(**DB_CONFIG)
except Exception as e:
    print(f"DB connection failed: {e}")
    conn = None