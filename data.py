import pandas as pd
import psycopg2
from psycopg2.extras import execute_values

# ================= CONFIG =================
DB_CONFIG = {
    "dbname": "urbanblack",
    "user": "postgres",
    "password": "root",
    "host": "localhost",
    "port": "5432"
}

EXCEL_FILE = r"LIR_DB_Schema.xlsx"   # ✅ MUST BE EXCEL

# ================= LOAD ALL SHEETS =================
try:
    sheets = pd.read_excel(EXCEL_FILE, sheet_name=None)
    print(f"Loaded {len(sheets)} sheets")
except Exception as e:
    print("FILE LOAD ERROR:", e)
    exit()

# ================= CONNECT DB =================
conn = psycopg2.connect(**DB_CONFIG)
cur = conn.cursor()

# ================= PROCESS EACH SHEET =================
for sheet_name, df in sheets.items():
    print(f"\nProcessing sheet: {sheet_name}")

    if df.empty:
        print("Skipping empty sheet")
        continue

    # Clean column names
    df.columns = [col.strip().lower().replace(" ", "_") for col in df.columns]

    # Replace NaN with None
    df = df.where(pd.notnull(df), None)

    table_name = sheet_name.strip().lower().replace(" ", "_")

    # Drop table if exists
    cur.execute(f"DROP TABLE IF EXISTS public.{table_name} CASCADE;")

    # Create table
    columns = [f"{col} TEXT" for col in df.columns]
    create_query = f"""
        CREATE TABLE public.{table_name} (
            {', '.join(columns)}
        );
    """
    cur.execute(create_query)

    # Insert data
    data_tuples = [tuple(row) for row in df.to_numpy()]
    cols = ','.join(df.columns)
    insert_query = f"INSERT INTO public.{table_name} ({cols}) VALUES %s"

    try:
        execute_values(cur, insert_query, data_tuples)
        print(f"Inserted {len(df)} rows into {table_name}")
    except Exception as e:
        print(f"INSERT ERROR in {table_name}:", e)
        conn.rollback()
        continue

    conn.commit()

# ================= CLOSE =================
cur.close()
conn.close()

print("\nALL SHEETS IMPORTED SUCCESSFULLY")