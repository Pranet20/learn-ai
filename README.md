# LearnAI

LearnAI helps students turn quiz results into a study plan. A student can take a subject quiz, see gaps in their scores, find a study partner who scores well in a weak subject, and ask a Gemini tutor for an explanation.

Built independently by [Pranet Pallati](https://github.com/Pranet20) with Next.js, TypeScript, FastAPI and PostgreSQL.

## Try the workflow

1. Register a student account and open **Assessments**. Take a quiz in Mathematics, Physics, Chemistry or Literature.
2. Open **StudySync ML** to see subjects below 70% and a recommended peer. The API ranks candidates by score in the largest gap and includes sample peers. The displayed match percentage is a heuristic.
3. Save a textbook note, sign in again and reopen the book. Notes and scores belong to the signed-in student.
4. Ask the optional tutor a question. Without a Gemini key the app returns an offline message.

## Architecture

```mermaid
flowchart LR
  Browser --> Next[Next.js / React]
  Next -->|/api/v1| API[FastAPI]
  API -->|SQLAlchemy| DB[(PostgreSQL)]
  API -->|Tutor prompts| Gemini[Gemini API]
  API --> Match[StudySync scoring]
```

The Next.js server proxies API calls. FastAPI verifies bearer tokens, loads roles from the database and restricts admin analytics to admins. New accounts receive the student role. Course examples, career suggestions and admin statistics use sample data. The separate experimental ml-service is outside this request path.

## Local setup

Use Python 3.12, Node.js 24 with npm, and Docker Compose for PostgreSQL 15. Run the commands from the repository root in a POSIX shell.

### Database and API

```bash
cp backend/.env.example backend/.env
python3 -c 'import secrets; print(secrets.token_hex(32))'
```

Put the generated value in JWT_SECRET in backend/.env. Generate a different value for the database and replace both CHANGE_ME placeholders with that value. For an existing database, use its actual connection settings. Optionally set GEMINI_API_KEY and choose an available GEMINI_MODEL for your account. Keep these settings on the server.

```bash
docker compose --env-file backend/.env up -d postgres
docker compose --env-file backend/.env exec postgres pg_isready -U postgres
```

Once PostgreSQL accepts connections, start the API.

```bash
cd backend
python3 -m venv venv
. venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Open [API docs](http://127.0.0.1:8000/docs). Startup creates missing tables.

### Web app

In a second terminal from the repository root, run

```bash
cd frontend
npm ci
npm run dev
```

Open [LearnAI](http://localhost:3000). The proxy defaults to http://127.0.0.1:8000. Set API_ORIGIN in frontend/.env.local before starting or building to change it. Use an origin without a trailing slash. CORS_ORIGINS in backend/.env controls direct browser access to FastAPI.

## Verification

From backend with the virtual environment active, run

```bash
python -m pip install -r requirements-test.txt
python -m pytest -q
```

The suite uses temporary SQLite by default, mocks Gemini and checks registration, login, token expiry, role checks, note and assessment isolation, matching and CORS. Only point TEST_DATABASE_URL at an empty disposable database. GitHub Actions runs these tests with PostgreSQL and runs npm ci and npm run build in frontend.

## Existing installations and limits

- Generate a fresh signing secret and sign in again. Existing bcrypt password hashes remain readable. New passwords use Argon2. Access tokens expire after one hour.
- Earlier note records were saved with a fixed owner. The application leaves the old notes table and browser cache untouched. New notes use student_notes. Verify ownership before any manual recovery.
- The browser stores the session token, timetable, reminders and peer connections locally. Use separate browser profiles on shared devices. Scores are self-reported practice results.
- Tutor prompts go to Google when configured. Keep personal data out of prompts. Live responses depend on your key, model access and quota.
