import re
import sqlite3
import requests
from bs4 import BeautifulSoup
from pathlib import Path

DB_NAME = "stardew_fishing.db"
URL = "https://stardewvalleywiki.com/Fish"

# Database dosyasını bu Python dosyasının bulunduğu klasöre kaydeder.
try:
    BASE_DIR = Path(__file__).resolve().parent
except NameError:
    BASE_DIR = Path.cwd()

DB_PATH = BASE_DIR / DB_NAME

print("Database dosyası burada oluşacak:")
print(DB_PATH)


def clean_text(text):
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def clean_cell(cell):
    return clean_text(cell.get_text(" ", strip=True))


def normalize_header(text):
    text = clean_text(text).lower()

    if "name" in text:
        return "name"
    if "description" in text:
        return "description"
    if "location" in text:
        return "location"
    if "time" in text:
        return "time"
    if "season" in text:
        return "season"
    if "weather" in text:
        return "weather"
    if "size" in text:
        return "size"
    if "difficulty" in text:
        return "difficulty_behavior"
    if "base xp" in text:
        return "base_xp"

    return text


def expanded_cells(row):
    cells = []

    for cell in row.find_all(["th", "td"], recursive=False):
        colspan = int(cell.get("colspan", 1))

        for _ in range(colspan):
            cells.append(cell)

    return cells


def find_fish_name(name_cell):
    for link in name_cell.find_all("a", title=True):
        title = link.get("title", "").strip()

        if title.startswith("File:") or title.startswith("Category:"):
            continue

        name = clean_cell(link)

        if name:
            return name

        if title:
            return title

    return None


def get_section_title(table):
    heading = table.find_previous(["h2", "h3"])

    if not heading:
        return "Unknown"

    title = clean_cell(heading)
    title = title.replace("[edit]", "").strip()

    return title


connection = sqlite3.connect(DB_PATH)
cursor = connection.cursor()

cursor.execute("DROP TABLE IF EXISTS fish;")

cursor.execute("""
CREATE TABLE fish (
    fish_id INTEGER PRIMARY KEY AUTOINCREMENT,
    fish_name TEXT NOT NULL UNIQUE,
    description TEXT,
    where_to_catch TEXT,
    time TEXT,
    season TEXT,
    weather TEXT,
    size TEXT,
    difficulty_behavior TEXT,
    base_xp TEXT,
    category TEXT
);
""")

request_headers = {
    "User-Agent": "Mozilla/5.0"
}

response = requests.get(URL, headers=request_headers, timeout=20)
response.raise_for_status()

paper = BeautifulSoup(response.text, "html.parser")

fish_count = 0

tables = paper.find_all("table", class_="wikitable")

for table in tables:
    rows = table.find_all("tr")

    if not rows:
        continue

    header_cells = expanded_cells(rows[0])
    headers = [normalize_header(clean_cell(cell)) for cell in header_cells]

    if "name" not in headers or "location" not in headers:
        continue

    header_index = {}

    for index, header in enumerate(headers):
        if header not in header_index:
            header_index[header] = index

    name_idx = header_index["name"]
    location_idx = header_index["location"]

    category = get_section_title(table)

    for row in rows[1:]:
        cells = expanded_cells(row)

        if len(cells) <= max(name_idx, location_idx):
            continue

        name_cell = cells[name_idx]
        fish_name = find_fish_name(name_cell)

        if not fish_name:
            continue

        def get_value(column_name, default=""):
            idx = header_index.get(column_name)

            if idx is None or idx >= len(cells):
                return default

            value = clean_cell(cells[idx])
            return value if value else default

        description = get_value("description", "No description")
        where_to_catch = get_value("location", "Unknown")
        time = get_value("time", "Anytime")
        season = get_value("season", "Any Season")
        weather = get_value("weather", "Any Weather")
        size = get_value("size", "Unknown")
        difficulty_behavior = get_value("difficulty_behavior", "Unknown")
        base_xp = get_value("base_xp", "Unknown")

        cursor.execute("""
            INSERT OR REPLACE INTO fish (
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
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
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
        ))

        fish_count += 1

connection.commit()

print("\nFirst 10 fish:")

cursor.execute("""
SELECT fish_name, where_to_catch, time, season, weather, category
FROM fish
LIMIT 10;
""")

rows = cursor.fetchall()

for row in rows:
    print(row)

cursor.execute("SELECT COUNT(*) FROM fish;")
total_in_database = cursor.fetchone()[0]

connection.close()

print("\nTotal fish processed:", fish_count)
print("Total fish inside database:", total_in_database)
print("Database saved at:", DB_PATH)