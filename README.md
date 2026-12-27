# Recipe Collection Manager
AI Skill Lab | 1BCSK307 | Shrihari | 1TE25CS277

A personal recipe database with an analytics dashboard. All database access is performed by the FastAPI backend, not the Streamlit frontend.

## Setup (Windows PowerShell)
From this project directory:
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Start the backend in terminal 1:
```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```
Start the frontend in terminal 2:
```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8501
```
Visit http://127.0.0.1:8501. Swagger API docs: http://127.0.0.1:8000/docs.
The backend creates recipes.db automatically on startup.

## Functional coverage
- Add and view recipes; total count; most common cuisine (including ties); cuisine-wise counts.
- Search and filter, update, delete with confirmation, average cooking time.
- Empty-state feedback, server and client input validation, parameterized SQL, persistent SQLite data.

## Architecture
Streamlit UI -> HTTP JSON requests -> FastAPI service -> SQLite repository -> recipes.db.
The API owns validation, HTTP status codes, SQL queries and analytics.

| Method | Route | Result |
|---|---|---|
| GET | /health | Connection check |
| POST | /recipes | 201 Create |
| GET | /recipes | 200 List/search/filter |
| GET | /recipes/{id} | 200 Read or 404 |
| PUT | /recipes/{id} | 200 Update or 404 |
| DELETE | /recipes/{id} | 204 Delete or 404 |
| GET | /analytics | 200 Summary |

Invalid input returns 422; SQL errors return 503. Recipe columns: recipe_id (integer primary key), recipe_name, cuisine, difficulty, cooking_time_minutes.

## Run tests
```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
Tests use isolated temporary databases; the UI workflow starts its own backend.
See docs/TEST_RESULTS.txt for the latest test result.

## GitHub submission
Create an empty GitHub repository, then run:
```powershell
git remote add origin YOUR_REPOSITORY_URL
git push -u origin main
```
No remote has been configured yet. Include the resulting URL in the final report.
