# MovieMaestro API: Micro Summary

## Core resource and ownership
- Core resource: `Movie`, with a non-null `user_id` FK. Every movie is owned by exactly one user.
- Fields: `id`, `title`, `release_year`, `description`, `duration_minutes`, `genre`, `user_id`, `created_at`.
- `get_owned_movie`: 404 if the movie doesn't exist, 403 if it exists but `user_id != g.current_user_id`.
- Error shape: `{"error": {"code": "...", "message": "..."}}`. Example: `{"error":{"code":"FORBIDDEN","message":"You do not own this movie"}}`.

## Auth and authorization
- JWT auth. The signing key is `JWT_SECRET` from the environment. The token is sent as `Authorization: Bearer <token>`.
- `POST /auth/register` returns 201 (409 if the user exists). `POST /auth/login` returns a token.
- `require_auth`: 401 for a missing or invalid token. It sets `g.current_user_id` and the role.
- `/auth/admin-ping`: 403 for non-admins, 200 with `{"message": "pong, admin", ...}` for admins.

## Movies API
- `POST /movies` returns 201 with `user_id` set to the current user.
- `GET /movies/<id>` returns 200 for the owner, 403 for a non-owner and 404 if missing or deleted.
- `PATCH /movies/<id>` returns 200 and persists the change.
- `DELETE /movies/<id>` returns 204, and a later GET returns 404.
- `GET /movies` is paginated with `page` and `per_page`. It returns the metadata `page`, `pages`, `per_page` and `total`.

## App structure and config
- App factory: `moviemaestro.create_app(config_name)` in `moviemaestro/__init__.py`. The config comes from `config_by_name[config_name]`.
- It requires `SQLALCHEMY_DATABASE_URI` and `JWT_SECRET`, and raises if either is missing.
- Extensions `db` and `migrate` are initialized in the factory. Blueprints: `main_bp`, `auth_bp`, `movie_bp`.
- WSGI entry is `moviemaestro/wsgi.py`, which uses `os.getenv("FLASK_CONFIG", "production")`.
- Health check: `GET /health` returns `{"status": "ok"}`.

## Database and migrations
- Postgres via SQLAlchemy, with the `postgresql+psycopg://` driver.
- Host dev URL (`.env.example`): `postgresql+psycopg://movie:change_me@localhost:5432/moviemaestro`. This needs a separate local Postgres, because Compose doesn't publish port 5432 to the host.
- Compose overrides `DATABASE_URL` for `web` to use host `db`: `postgresql+psycopg://movie:<dev pw>@db:5432/moviemaestro`. The dev password lives in `docker-compose.yml` and is for local use only.
- Flask-Migrate/Alembic, with migrations tracked in `migrations/`.
- The container runs `flask db upgrade` on every start. Running it by hand with `docker compose exec web ...` is optional and idempotent.

## Docker
- Image: `python:3.12-slim`, `WORKDIR /app`, deps from `requirements.txt` (includes `psycopg[binary]` and `gunicorn`).
- Env: `PYTHONUNBUFFERED=1`, `PYTHONDONTWRITEBYTECODE=1`, `PIP_NO_CACHE_DIR=1`, `FLASK_CONFIG=production`.
- Runs as non-root `appuser`. `EXPOSE 8000`.
- CMD runs migrations, then Gunicorn: `sh -c "flask --app moviemaestro:create_app db upgrade && exec gunicorn -b 0.0.0.0:${PORT:-8000} moviemaestro.wsgi:app"`.
- `.dockerignore` excludes `.env`, `.venv`, `.git`, `__pycache__` and local DBs.

## Docker Compose
- `web`: builds from `.`, publishes `8000:8000`, uses `env_file: .env`, overrides `DATABASE_URL` to host `db` and waits on `db` with `condition: service_healthy`.
- `db`: `postgres:16` with `POSTGRES_USER`, `POSTGRES_PASSWORD` and `POSTGRES_DB`. It stores data in the named volume `db_data:/var/lib/postgresql/data` and has a `pg_isready` healthcheck.
- Data survives `docker compose down` and `up`. Only `down -v` wipes it.

## Runtime and env
- `.env` holds `DATABASE_URL`, `JWT_SECRET` and `FLASK_CONFIG`. It is not committed and not copied into the image.
- `.env.example` is at the project root with placeholder values. Create `.env` with `cp .env.example .env`.

## How to run
- Compose: `docker compose up --build`. Check `/health`, register, login and movies.
- Restart persistence: `docker compose down`, then `up -d`. The movie is still present.
- Image only: `docker build -t moviemaestro-api .`, then `docker run --rm --env-file .env -p 8000:8000 moviemaestro-api`. This needs a reachable database.
- Host: `flask --app moviemaestro:create_app db upgrade`, then `flask --app moviemaestro:create_app run --port 8000`.

## Branch and git
- Branch: `unit-4-containerization`.
- `.env` is ignored and not in the image. `.env.example` is tracked (it was committed with `git add -f`).

## Verification: fresh clone (2026-12-16)
- Fresh clone of `unit-4-containerization`. Local HEAD, `origin/unit-4-containerization` and `ls-remote` matched at `62b53a6`. Later commits added the template and README.
- Compose: `db` healthy, `web` up on `0.0.0.0:8000`, migrations ran with no errors.
- `GET /health` returned 200 `{"status":"ok"}`.
- Ownership with two users: both registered with 201. User B's `GET /movies/3` returned 403 with the FORBIDDEN body and no movie data. User A's `GET /movies/3` returned 200 with the full movie, `user_id` 3.

## Deployment (Render and Neon)
- Dockerized app deployed to Render as a Web Service from `unit-4-containerization` / v1.0. Gunicorn binds to `0.0.0.0:${PORT:-8000}`.
- Production DB is Neon Postgres, with `sslmode=require&channel_binding=require` on the URL.
- `DATABASE_URL` and `JWT_SECRET` are set only in the Render environment, not in `.env` or Git.
- Migrations run through the container CMD at startup.
- `/health` returns 200 `{"status":"ok"}` locally and at https://moviemaestro.onrender.com/health. Register, login and movie create/list return the same statuses and JSON keys locally and live. <!-- not re-verified on 2026-12-16 -->

## Known gaps
- `.gitignore` still ignores `.env.example`. Add `!.env.example`.
- The app prints `SQLALCHEMY_DATABASE_URI` at startup, which leaks the DB password into logs. Remove or mask it.
- `JWT_SECRET` in the fresh `.env` is a weak placeholder. Use a long random value outside local testing.
- The README was rewritten to cover Docker, ownership and troubleshooting. Commit it.