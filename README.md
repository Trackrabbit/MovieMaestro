# MovieMaestro

Backend API for MovieMaestro: user accounts, JWT login and per-user movie records.

**Tech stack:** Python 3.12, Flask, SQLAlchemy (Flask-SQLAlchemy), Flask-Migrate, PostgreSQL, Gunicorn, Docker Compose

## API overview

| Method | Path | Auth | Purpose |
| --- | --- | --- | --- |
| GET | `/health` | none | Health check |
| POST | `/auth/register` | none | Create a user (`409` if it exists) |
| POST | `/auth/login` | none | Returns a JWT |
| GET | `/auth/me` | Bearer token | Current user |
| POST | `/movies` | Bearer token | Create a movie owned by the caller |
| GET | `/movies` | Bearer token | List the caller's movies |
| GET | `/movies/<id>` | Bearer token | Read one movie |
| PATCH / DELETE | `/movies/<id>` | Bearer token | Update or delete a movie |

Errors use a consistent JSON shape: `{"error": {"code": "...", "message": "..."}}`.

### Authentication and ownership

- Login returns a signed JWT (HS256) with the user ID in `sub` and an expiry set by `JWT_LIFETIME_SECONDS`. Send it as `Authorization: Bearer <token>`.
- The API is stateless, so there is no session store. Any container with the same `JWT_SECRET` can verify any token.
- Missing, expired or invalid tokens return `401`.
- Each movie belongs to the user who created it. A valid user requesting another user's movie is refused with `403` and receives no movie data. A nonexistent movie returns `404`.
- Roles are read from the database on each request, not from the token. Admin-only routes return `403` for non-admins.

## Environment variables

Configuration lives in a `.env` file in the project root. It is required but **never committed**. Create it from the template:

```bash
cp .env.example .env
```

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | Database connection string. Use the `postgresql+psycopg://` form. Development falls back to `sqlite:///dev.db` if unset. Testing and production require it. |
| `JWT_SECRET` | Secret used to sign JWTs. Required in every environment. |
| `FLASK_CONFIG` | Config name, e.g. `development` or `production` (used by `moviemaestro/wsgi.py`, default `production`). |
| `JWT_LIFETIME_SECONDS` | Optional. Token lifetime. |

Example `.env` (placeholders only):

   DATABASE_URL=postgresql+psycopg://movie:change_me@localhost:5432/moviemaestro
   JWT_SECRET=replace-with-a-long-random-string
   FLASK_CONFIG=development


Generate a secret with `python3 -c "import secrets; print(secrets.token_urlsafe(48))"`.

## Run with Docker Compose (recommended)

### Prerequisites

- Docker Desktop (or Docker Engine) with Compose v2.
- Python and a virtualenv are only needed to run Flask outside Docker.

### 1. Clone and configure

```bash
git clone https://github.com/Trackrabbit/MovieMaestro.git
cd MovieMaestro
cp .env.example .env     # then edit the values
```

The Postgres credentials in `docker-compose.yml` (`POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`) must match the ones in `DATABASE_URL`. Inside Compose, the `DATABASE_URL` host is overridden to `db`, the database service name. A container's `localhost` is itself, so `localhost` would not reach Postgres.

### 2. Start the stack

```bash
docker compose up --build       # foreground
docker compose up -d            # background
```

The `db` service has a healthcheck, and `web` waits until it is healthy before starting.

### 3. Run migrations

The database starts empty. Create the tables once, and again after adding migrations:

```bash
docker compose exec web flask --app moviemaestro:create_app db upgrade
```

### 4. Verify

```bash
BASE=http://localhost:8000
curl -i $BASE/health
```

Expected: `200 OK`.

Auth and movie flow:

```bash
curl -i -X POST $BASE/auth/register -H "Content-Type: application/json" \
  -d '{"username":"demo","email":"demo@example.com","password":"supersecret"}'

curl -s -X POST $BASE/auth/login -H "Content-Type: application/json" \
  -d '{"username":"demo","password":"supersecret"}'

TOKEN='<token from login>'

curl -i -X POST $BASE/movies -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" -d '{"title":"Demo Movie","release_year":1999}'

curl -i $BASE/movies -H "Authorization: Bearer $TOKEN"
```

Expected: register `201` (or `409` if the user exists), login returns a token, create returns `201`, and the list contains the new movie.

### Ownership check (two users)

Register and log in as a second user, then request the first user's movie with the second user's token:

```bash
curl -i $BASE/movies/<movie_id> -H "Authorization: Bearer $TOKEN_B"   # expect 403, no movie data
curl -i $BASE/movies/<movie_id> -H "Authorization: Bearer $TOKEN_A"   # expect 200, unchanged
```

### Stop and restart

```bash
docker compose down
docker compose up -d
curl -i $BASE/movies -H "Authorization: Bearer $TOKEN"
```

The movie is still there because Postgres stores its data in the named volume `db_data`, which `docker compose down` keeps. `docker compose down -v` deletes the volume and all data. If the token has expired, log in again.

### Troubleshooting

- **Port 8000 already allocated:** another container or process holds it. Find it with `docker ps` and `lsof -nP -iTCP:8000 -sTCP:LISTEN`, then stop it, or change the mapping to `"8001:8000"`.
- **`No module named 'pkg_resources'`:** the pinned Gunicorn is too old. Use `gunicorn>=23.0.0` in `requirements.txt` and rebuild.
- **`Permission denied: '/app/instance'`:** the Dockerfile must create `/app/instance` and `chown` `/app` to the non-root `appuser` before `USER appuser`.
- **`no such table` or relation errors:** migrations haven't been run against this database.
- **Connection refused to the database:** check that `DATABASE_URL` uses `db`, not `localhost`, inside Compose.

## Run without Docker

1. Create and activate a virtualenv:

   ```bash
   python -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   ```

2. Install dependencies and create `.env`:

   ```bash
   pip install -r requirements.txt
   cp .env.example .env
   ```

3. Apply migrations, then run the app:

   ```bash
   flask --app moviemaestro:create_app db upgrade
   flask --app "moviemaestro:create_app('development')" run --debug
   ```

   The app runs at [http://127.0.0.1:5000](http://127.0.0.1:5000).

## Migrations

Migrations use Flask-Migrate, and the `migrations/` folder is committed. To apply them:

```bash
flask --app moviemaestro:create_app db upgrade
```

After changing a model (maintainers), generate and then apply a migration, and review the generated file first:

```bash
flask --app moviemaestro:create_app db migrate -m "Describe the change"
flask --app moviemaestro:create_app db upgrade
```

## Containers in brief

- `Dockerfile` builds a `python:3.12-slim` image, installs `requirements.txt` before copying the code (for build caching), runs as a non-root user and starts `gunicorn moviemaestro.wsgi:app`.
- The image contains no secrets. `.env` is supplied at run time, not copied in.
- `moviemaestro/wsgi.py` builds the app from `FLASK_CONFIG`.

## Git and secrets safety

- `.env` is listed in `.gitignore` and `.dockerignore`, so it is never committed or copied into the image.
- `.env.example` is committed and lists every required variable with placeholder values.
- Check that `.env` isn't tracked: `git ls-files | grep -x .env` should print nothing.
- Never commit real secrets or database passwords.