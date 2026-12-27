"""End-to-end Streamlit testing with a temporary SQLite DB and real HTTP API."""
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
import requests
from streamlit.testing.v1 import AppTest

class StreamlitTests(unittest.TestCase):
    def test_workflow(self):
        with tempfile.TemporaryDirectory() as folder:
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                port = sock.getsockname()[1]
            url = f"http://127.0.0.1:{port}"
            env = dict(os.environ, RECIPE_DB_PATH=str(Path(folder)/"recipes.db"))
            process = subprocess.Popen([sys.executable, "-m", "uvicorn", "backend.main:app", "--port", str(port)], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            old = os.environ.get("RECIPE_API_URL")
            os.environ["RECIPE_API_URL"] = url
            try:
                for _ in range(60):
                    try:
                        if requests.get(url+"/health", timeout=1).ok:
                            break
                    except requests.RequestException:
                        time.sleep(.2)
                else:
                    self.fail("API failed to start")
                at = AppTest.from_file("app.py", default_timeout=15).run()
                self.assertFalse(at.exception)
                self.assertEqual(at.metric[0].value, "0")
                at.radio[0].set_value("Add recipe").run()
                at.text_input[0].set_value("Dosa")
                at.text_input[1].set_value("Indian")
                at.number_input[0].set_value(20)
                at.button[0].click().run()
                self.assertFalse(at.exception)
                self.assertEqual(requests.get(url+"/analytics").json()["total_recipes"],1)
                at.radio[0].set_value("Dashboard").run()
                self.assertFalse(at.exception)
                self.assertEqual(at.metric[0].value,"1")
                at.radio[0].set_value("Manage recipes").run()
                self.assertFalse(at.exception)
                at.text_input(key="edit-1name").set_value("Masala Dosa")
                next(b for b in at.button if b.label=="Update recipe").click().run()
                self.assertFalse(at.exception)
                self.assertEqual(requests.get(url+"/recipes/1").json()["recipe_name"],"Masala Dosa")
                at.checkbox[0].check().run()
                next(b for b in at.button if b.label=="Delete selected recipe").click().run()
                self.assertFalse(at.exception)
                self.assertEqual(requests.get(url+"/analytics").json()["total_recipes"],0)
            finally:
                if old is None:
                    os.environ.pop("RECIPE_API_URL", None)
                else:
                    os.environ["RECIPE_API_URL"] = old
                process.terminate()
                process.wait(timeout=10)
