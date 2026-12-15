# MovieMaestro

Backend API for MovieMaestro.

**Tech stack:** Python, Flask, SQLAlchemy (Flask-SQLAlchemy), Flask-Migrate

## Setup

1. Clone the repository and enter it:

   ```bash
   git clone <your-repo-url>
   cd MovieMaestro
   ```

2. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Create your local `.env` from the template, then fill in your own values:

   ```bash
   cp moviemaestro/.env.example .env
   ```

5. Run the app from the project root:

   ```bash
   flask --app "moviemaestro:create_app('development')" run --debug
   ```

   Or run it as a module:

   ```bash
   python -m moviemaestro
   ```

   The app runs at http://127.0.0.1:5000.

## Environment variables

Set these in `.env` in the project root. `.env` is git-ignored. Never commit real values.

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | Database connection string. Development falls back to `sqlite:///dev.db` (stored in `instance/`) if unset. Testing and production require it. |
| `JWT_SECRET` | Secret used to sign JWTs. Required in every environment. |

`moviemaestro/.env.example` lists every variable name with placeholder values.

## Migrations

Database migrations use Flask-Migrate. The `migrations/` folder doesn't exist yet. Once it's created and committed, set up the database with:

```bash
flask --app moviemaestro:create_app db upgrade
```

Until then there is nothing to run. To create the first migration (maintainers only):

```bash
flask --app moviemaestro:create_app db init
flask --app moviemaestro:create_app db migrate -m "Describe the change"
flask --app moviemaestro:create_app db upgrade
```

## Docker Compose

Run MovieMaestro and its Postgres database together with one command.

### Prerequisites

- Docker Desktop (or Docker Engine) with Docker Compose v2.
- Python and a virtualenv are optional. You only need them to run Flask outside Docker.

### Environment variables

The app reads its settings from a `.env` file in the project root. This file is required, but it is **not** committed to git because it holds secrets. Copy the template and fill it in:

```bash
cp .env.example .env
```

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | SQLAlchemy connection string for Postgres |
| `JWT_SECRET` | Secret used to sign login tokens |
| `FLASK_CONFIG` | Config name, e.g. `production` or `development` |

Example values (use your own secret, never these):
DATABASE_URL=postgresql+psycopg://movie:change_me@localhost:5432/moviemaestro
JWT_SECRET=replace-with-a-long-random-string
FLASK_CONFIG=development

text

Inside Compose, `docker-compose.yml` overrides `DATABASE_URL` to point at the `db` service, so the `localhost` value above only applies when you run Flask directly on your machine.

### Start the stack

```bash
docker compose up --build      # foreground
docker compose up -d           # background
```

### Run migrations

The database starts empty. Create the tables once:

```bash
docker compose exec web flask --app moviemaestro:create_app db upgrade
```

### Verify it works

```bash
BASE=http://localhost:8000

curl -i $BASE/health

curl -i -X POST $BASE/auth/register -H "Content-Type: application/json" \
  -d '{"username":"demo","email":"demo@example.com","password":"supersecret"}'

curl -s -X POST $BASE/auth/login -H "Content-Type: application/json" \
  -d '{"username":"demo","password":"supersecret"}'

TOKEN='<token from login>'

curl -i -X POST $BASE/movies -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" -d '{"title":"Demo Movie","release_year":1999}'

curl -i $BASE/movies -H "Authorization: Bearer $TOKEN"
```

Expected: health returns `200`; register returns `201` (or `409` if the user already exists); login returns a token; creating a movie returns `201`; the list includes the new movie.

### Stop and restart

```bash
docker compose down
docker compose up -d
curl -i $BASE/movies -H "Authorization: Bearer $TOKEN"
```

The movie is still there because Postgres stores its data in the named volume `db_data`, which `docker compose down` keeps. Running `docker compose down -v` deletes the volume and all data. If the token has expired, log in again.

### Git and secrets safety

- `.env` is listed in `.gitignore` and `.dockerignore`, so it is never committed or copied into the image.
- `.env.example` lists every required variable with placeholder values.
- Check that nothing is tracked: `git ls-files | grep -x .env` should print no