import sqlite3
from pathlib import Path
import pandas as pd

DB_NAME = "stardew_fishing.db"
EXCEL_NAME = "stardew_fishing_dictionary.xlsx"

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / DB_NAME
EXCEL_PATH = BASE_DIR / EXCEL_NAME

print("Database okunuyor:")
print(DB_PATH)

connection = sqlite3.connect(DB_PATH)

query = """
SELECT
    fish_id,
    fish_name,
    description,
    where_to_catch,
    time,
    season,
    weather,
    size,
    difficulty_behavior,
    base_xp,
    category
FROM fish
ORDER BY fish_name ASC;
"""

df = pd.read_sql_query(query, connection)

connection.close()

df.to_excel(EXCEL_PATH, index=False, sheet_name="Fish Dictionary")

print("Excel dosyası oluşturuldu:")
print(EXCEL_PATH)
print("Toplam satır:", len(df))