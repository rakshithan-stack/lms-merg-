# AI LMS Feedback System - SQLite Local Mode

This backend runs locally on SQLite, without PostgreSQL or Docker.
It keeps SQLAlchemy + Alembic structure so PostgreSQL can be re-enabled later via `DATABASE_URL`.

## Local Database

- Default database: `sqlite:///./lms.db`
- Runtime driver used by app: `sqlite+aiosqlite:///./lms.db`
- Alembic URL: `sqlite:///./lms.db`

## API Endpoints

- `POST /save-summary` (PDF upload + DB save)
- `GET /get-summary/{course_id}` (latest summary from DB)
- `POST /regenerate-summary` (PDF upload + new DB row)
- `GET /health`

## Local Run (Windows/No Docker)

1. Create and activate virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Copy env file:

```bash
copy .env.example .env
```

4. Run migrations:

```bash
alembic upgrade head
```

5. Start API:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Sample Requests

### Save Summary From PDF

PowerShell:

```powershell
Invoke-RestMethod -Method Post -Uri "http://localhost:8000/save-summary" -Form @{
  course_id = "CSE101"
  file = Get-Item "C:\Users\verginia_a\Downloads\AI_Powered_Course_Feedback_Analysis_Requirement.docx (1).pdf"
}
```

### Get Latest Summary

```powershell
Invoke-RestMethod -Method Get -Uri "http://localhost:8000/get-summary/CSE101"
```

## PostgreSQL Re-enable Later

Set `DATABASE_URL` in `.env` to a PostgreSQL URL, for example:

```env
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/lms_feedback
```

The app auto-normalizes that URL to async/sync driver variants for runtime and Alembic.
