"""SQLite repository: only the API layer calls this module."""
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(os.environ.get("RECIPE_DB_PATH", Path(__file__).resolve().parents[1] / "recipes.db"))

@contextmanager
def connection():
    conn = sqlite3.connect(DB_PATH, timeout=5)
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            yield conn
    finally:
        conn.close()

def initialize():
    with connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS recipes (
                recipe_id INTEGER PRIMARY KEY AUTOINCREMENT,
                recipe_name TEXT NOT NULL CHECK(length(trim(recipe_name)) BETWEEN 1 AND 120),
                cuisine TEXT NOT NULL COLLATE NOCASE CHECK(length(trim(cuisine)) BETWEEN 1 AND 80),
                difficulty TEXT NOT NULL CHECK(difficulty IN ('Easy', 'Medium', 'Hard')),
                cooking_time_minutes INTEGER NOT NULL CHECK(typeof(cooking_time_minutes) = 'integer' AND cooking_time_minutes BETWEEN 1 AND 1440)
            )
        """)

def create(data):
    with connection() as conn:
        cur = conn.execute(
            "INSERT INTO recipes (recipe_name, cuisine, difficulty, cooking_time_minutes) VALUES (?, ?, ?, ?)",
            tuple(data[k] for k in ("recipe_name", "cuisine", "difficulty", "cooking_time_minutes")))
        return dict(conn.execute("SELECT * FROM recipes WHERE recipe_id = ?", (cur.lastrowid,)).fetchone())

def get(recipe_id):
    with connection() as conn:
        row = conn.execute("SELECT * FROM recipes WHERE recipe_id = ?", (recipe_id,)).fetchone()
        return dict(row) if row else None

def list_all(search="", cuisine="", difficulty=""):
    conditions, parameters = [], []
    if search:
        conditions.append("instr(lower(recipe_name), lower(?)) > 0")
        parameters.append(search)
    if cuisine:
        conditions.append("cuisine = ? COLLATE NOCASE")
        parameters.append(cuisine)
    if difficulty:
        conditions.append("difficulty = ?")
        parameters.append(difficulty)
    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    with connection() as conn:
        return [dict(row) for row in conn.execute("SELECT * FROM recipes" + where + " ORDER BY recipe_id DESC", parameters)]

def update(recipe_id, data):
    with connection() as conn:
        cur = conn.execute(
            "UPDATE recipes SET recipe_name=?, cuisine=?, difficulty=?, cooking_time_minutes=? WHERE recipe_id=?",
            (*[data[k] for k in ("recipe_name", "cuisine", "difficulty", "cooking_time_minutes")], recipe_id))
        return dict(conn.execute("SELECT * FROM recipes WHERE recipe_id=?", (recipe_id,)).fetchone()) if cur.rowcount else None

def delete(recipe_id):
    with connection() as conn:
        return conn.execute("DELETE FROM recipes WHERE recipe_id=?", (recipe_id,)).rowcount > 0

def analytics():
    with connection() as conn:
        conn.execute("BEGIN")
        stats = conn.execute("SELECT COUNT(*) total, AVG(cooking_time_minutes) average_time FROM recipes").fetchone()
        groups = [dict(row) for row in conn.execute("""
            SELECT MIN(cuisine) cuisine, COUNT(*) count FROM recipes
            GROUP BY cuisine COLLATE NOCASE ORDER BY count DESC, cuisine COLLATE NOCASE
        """)]
        common = [g["cuisine"] for g in groups if g["count"] == groups[0]["count"]] if groups else []
        return {"total_recipes": stats["total"], "average_cooking_time": round(stats["average_time"], 1) if stats["total"] else None,
                "most_common_cuisines": common, "cuisine_counts": groups}
