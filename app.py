from pathlib import Path
import sqlite3

from flask import Flask, render_template, request


app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "data" / "stardew_fishing.db"


def get_database_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


@app.route("/")
def index():
    search_text = request.args.get("q", "").strip()

    connection = get_database_connection()

    if search_text:
        search_pattern = f"%{search_text}%"

        fishes = connection.execute(
            """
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
            WHERE fish_name LIKE ?
               OR description LIKE ?
               OR where_to_catch LIKE ?
               OR season LIKE ?
               OR weather LIKE ?
               OR category LIKE ?
            ORDER BY fish_name
            """,
            (
                search_pattern,
                search_pattern,
                search_pattern,
                search_pattern,
                search_pattern,
                search_pattern,
            ),
        ).fetchall()

    else:
        fishes = connection.execute(
            """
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
            ORDER BY fish_name
            """
        ).fetchall()

    connection.close()

    return render_template(
        "index.html",
        fishes=fishes,
        search_text=search_text,
    )


if __name__ == "__main__":
    app.run(debug=True)