import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from backend.main import app
from backend import database

class RecipeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old = database.DB_PATH
        database.DB_PATH = Path(self.temp.name) / "recipes.db"
        self.client = TestClient(app)
        self.client.__enter__()
        self.addCleanup(self.cleanup_db)

    def cleanup_db(self):
        self.client.__exit__(None, None, None)
        database.DB_PATH = self.old
        self.temp.cleanup()

    def add(self, name="Dosa", cuisine="Indian", difficulty="Easy", time=20):
        return self.client.post("/recipes", json={"recipe_name":name, "cuisine":cuisine,
             "difficulty":difficulty, "cooking_time_minutes":time})

    def test_empty(self):
        self.assertEqual(self.client.get("/recipes").json(), [])
        self.assertEqual(self.client.get("/analytics").json(), {"total_recipes":0, "average_cooking_time":None, "most_common_cuisines":[], "cuisine_counts":[]})

    def test_create_and_read(self):
        r = self.add()
        self.assertEqual(r.status_code, 201)
        self.assertEqual(self.client.get("/recipes/1").json(), r.json())
        self.assertEqual(self.client.get("/recipes").json(), [r.json()])

    def test_analytics(self):
        self.add()
        self.add("Idli", "indian", time=30)
        self.add("Pizza", "Italian", time=40)
        stats = self.client.get("/analytics").json()
        self.assertEqual(stats["total_recipes"], 3)
        self.assertEqual(stats["average_cooking_time"], 30)
        self.assertEqual(stats["most_common_cuisines"], ["Indian"])
        self.assertEqual(stats["cuisine_counts"], [{"cuisine":"Indian","count":2},{"cuisine":"Italian","count":1}])

    def test_tie(self):
        self.add()
        self.add("Pizza", "Italian")
        self.assertEqual(set(self.client.get("/analytics").json()["most_common_cuisines"]), {"Indian","Italian"})

    def test_search_filter(self):
        self.add()
        self.add("Pizza", "Italian", "Hard")
        self.assertEqual(len(self.client.get("/recipes", params={"search":"DOS","cuisine":"indian","difficulty":"Easy"}).json()), 1)
        self.assertEqual(self.client.get("/recipes", params={"search":"missing"}).json(), [])

    def test_update(self):
        self.add()
        r = self.client.put("/recipes/1", json={"recipe_name":"Masala Dosa","cuisine":"Indian","difficulty":"Medium","cooking_time_minutes":25})
        self.assertEqual(r.status_code,200)
        self.assertEqual(self.client.get("/recipes/1").json()["recipe_name"], "Masala Dosa")
        self.assertEqual(self.client.get("/analytics").json()["average_cooking_time"],25)

    def test_delete(self):
        self.add()
        self.assertEqual(self.client.delete("/recipes/1").status_code, 204)
        self.assertEqual(self.client.get("/recipes/1").status_code,404)
        self.assertEqual(self.client.get("/analytics").json()["total_recipes"],0)

    def test_not_found(self):
        self.assertEqual(self.client.delete("/recipes/9").status_code,404)
        self.assertEqual(self.client.put("/recipes/9", json={"recipe_name":"Dosa","cuisine":"Indian","difficulty":"Easy","cooking_time_minutes":20}).status_code,404)

    def test_validation(self):
        for kwargs in [{"name":"  "},{"cuisine":""},{"difficulty":"Unknown"},{"time":0},{"time":1441},{"time":1.5},{"time":"20"},{"name":"x"*121}]:
            with self.subTest(kwargs=kwargs):
                self.assertEqual(self.add(**kwargs).status_code,422)
        self.assertEqual(self.client.get("/analytics").json()["total_recipes"],0)

    def test_sql_injection_literal(self):
        payload = "x'); DROP TABLE recipes;--"
        self.assertEqual(self.add(name=payload).status_code,201)
        self.assertEqual(self.client.get("/recipes/1").json()["recipe_name"],payload)

    def test_persistence(self):
        self.add()
        with database.connection() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM recipes").fetchone()[0],1)

if __name__ == "__main__":
    unittest.main()
