import psycopg2
import pandas as pd
from config.settings import DB_CONFIG


def get_connection():
    return psycopg2.connect(**DB_CONFIG)


def fetch_data(query):
    conn = get_connection()
    df = pd.read_sql(query, conn)
    conn.close()
    return df