# Employee Directory

A small internal tool to search employees by **name** or **department**.

- **Frontend:** React + Vite
- **Backend:** Python + FastAPI (SQLAlchemy)
- **Database:** SQLite

## How it works (in one picture)

```text
Browser (React)                          Backend (FastAPI)                    SQLite
SearchBar -> useEmployeeSearch -> api ── GET /api/employees?search=rah ──> router -> service -> repository ──> employees table
             (debounce + cancel)                                           (HTTP)    (rules)   (SQL only)
```

## Setup

### Option 1: Docker (one image: frontend + backend + SQLite)

```bash
docker build -t employee-directory .
docker run -p 8000:8000 -v employee_data:/app/data employee-directory
```

- **App:** http://localhost:8000
- **Interactive API Docs:** http://localhost:8000/docs
- **Health Check:** http://localhost:8000/health

The root `Dockerfile` builds the React app, then serves it and the API from one FastAPI process.
The SQLite file lives in `/app/data` (the `employee_data` volume keeps it between runs) and is seeded with 20 sample employees on first start.

---

### Option 2: Local / Manual Setup

#### 1. Backend

```bash
cd backend
python -m venv venv
# Windows: venv\Scripts\activate     Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

The SQLite file (`backend/data/employees.db`) is created on first start with 20 sample employees. API docs: http://localhost:8000/docs

#### 2. Frontend

```bash
cd frontend
npm install
cp .env.example .env              # VITE_API_BASE_URL=http://localhost:8000/api
npm run dev
```

Open http://localhost:5173

### Tests

```bash
cd backend
python -m pytest tests -v
```

The tests use a temporary SQLite file, so no setup is needed.

## Project structure

```text
backend/app/
  routers/employees.py              HTTP layer: reads query params, calls the service
  routers/health.py                 GET /health: checks the database connection
  services/employee_service.py      business rules (e.g. "search can't be empty")
  repositories/employee_repository.py  the only place with database queries
  models/employee.py                employees table (SQLAlchemy)
  schemas/employee.py               response shape (Pydantic)
  core/config.py                    settings from environment variables
  core/database.py                  SQLite engine + one session per request
  core/exceptions.py                turns errors into clear JSON + status codes
  seed.py                           sample data

frontend/src/
  api/employeeApi.js                the only file that calls the backend
  hooks/useDebounce.js              waits until the user stops typing
  hooks/useEmployeeSearch.js        search state + API calls (loading / error / results)
  components/SearchBar.jsx          input box (spinner while loading, clear button)
  components/EmployeeList.jsx       shows loading (skeletons) / error / empty / results (grid or table)
  components/EmployeeCard.jsx       one employee card (search match highlighted)
  components/ErrorBoundary.jsx      catches unexpected UI crashes
  App.jsx                           navbar (count, grid/list toggle, dark mode) + search + list
```

## Database choice

**SQLite**: the data is one small, structured table, and a file database means the whole app ships as a single container with nothing else to run.

The `employees` table has `id` as the primary key, `email` as `UNIQUE`, and **indexes on `name` and `department`**, the two columns we search.

**How we connect** (`backend/app/core/database.py`): a SQLAlchemy engine and **one session per request**.
Queries are parameterized, which prevents SQL injection, and the database location is only in `DATABASE_URL`.

## How search performance is optimized

**Frontend: fewer requests**

1. **Debounce (300 ms):** a request is sent only after the user stops typing.
   Typing "Rah" sends **1** request, not 3.
2. **Cancel old requests:** if a new search starts, the old request is aborted (`AbortController`),
   so slow, outdated responses can't overwrite newer results.
3. Old results stay on screen while new ones load, so the list doesn't flicker. Skeleton cards show only when there are no results on screen yet.

**Backend: cheaper queries**

1. **Word-prefix search:** every term must start a word in the name or department, so "Sharma" finds "Rahul Sharma" and "resources" finds "Human Resources". Matching is case-insensitive.
2. **Pagination:** results are paginated (`limit` is at most 100, `offset`), and the total is counted with `COUNT()` in SQL (`count` in the response).
3. **Safe input:** the search is split into plain word tokens, and `%` / `_` typed by the user are escaped, so they can't change the query.

Note: the search needs at least 2 characters (shorter returns 400; the UI just shows the full list).

## API

`GET /api/employees?search=rahul&limit=50&offset=0`

| Param | Rules |
|---|---|
| `search` | optional, 2–100 characters; every word must start a word in the name or department (1-2 character words match the start only) |
| `limit` | 1–100, default 50 |
| `offset` | 0 or more, default 0 |

```json
{ "count": 1, "employees": [ { "id": 1, "name": "Rahul Sharma", "email": "rahul.sharma@company.com",
  "department": "Engineering", "designation": "Staff Software Engineer", "date_of_joining": "2021-03-15" } ] }
```

`GET /health` returns `200 {"status":"healthy","database":"ok"}`, or `503 {"status":"unhealthy","database":"unreachable"}` when the database can't be reached.

Errors always come back as `{ "detail": "message" }`:

| Status | When |
|---|---|
| 400 | `search` is empty, only spaces, or shorter than 2 characters |
| 422 | invalid parameters (e.g. `limit=abc`, `limit=500`) |
| 503 | the database can't be reached |
| 500 | any other database error (internal details are not shown) |

## Configuration

Nothing is hardcoded. Each app reads a `.env` file; copy the `.env.example` files to create them.

| Variable | App | Purpose |
|---|---|---|
| `DATABASE_URL` | backend | SQLite URL (default `sqlite:///./data/employees.db`) |
| `CORS_ORIGINS` | backend | frontend URL(s) allowed to call the API |
| `VITE_API_BASE_URL` | frontend | backend API URL |
| `STATIC_DIR` | backend | optional: folder with the built frontend to serve (set in the Docker image) |
| `SEED_ON_STARTUP` | backend | optional: add sample data when the table is empty (default `true`) |

To run in another environment (dev, staging, prod), change these values. No code changes are needed.

## Extending

To add a feature such as "create employee", add one method in each layer:
`repository.create()` → `service.create_employee()` → a `POST` route in the router.
Nothing else has to change.

## Assignment checklist

| Requirement | Where |
|---|---|
| FE1: debounced, controlled search | `hooks/useDebounce.js`, `hooks/useEmployeeSearch.js` (debounce + abort) |
| FE2: loading / results / no results / error | `components/EmployeeList.jsx` |
| FE3: reusable components, no API logic in UI | `SearchBar`, `EmployeeCard`, `EmployeeList`; API calls are only in `api/` + `hooks/` |
| FE4: API URL from env | `VITE_API_BASE_URL` in `api/employeeApi.js` |
| BE1: SQLite table + safe connection | `models/employee.py`, `core/database.py` |
| BE2: efficient `GET /employees?search=` | `repositories/employee_repository.py` (word-prefix search, pagination) |
| BE3: validation + clear errors | `routers/employees.py` (param rules), `core/exceptions.py` (400/422/503/500) |
| BE4: routers / services / repository | `routers/`, `services/`, `repositories/` |
