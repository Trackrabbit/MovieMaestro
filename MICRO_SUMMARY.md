Project: MovieMaestro API


Core resource & ownership


Core resource: Movie with non-null user_id FK.
Every movie is owned by exactly one user.
get_owned_movie:
404 if movie doesn’t exist.
403 if exists but user_id != g.current_user_id.

Auth & authorization


JWT-based auth with JWT_SECRET from env.
require_auth:
401 for missing/invalid token.
Sets g.current_user_id and role.
Admin-only route /auth/admin-ping:
403 for non-admins.
200 with {"message": "pong, admin", ...} for admins.

Movies API


Full CRUD for owner:
POST /movies → 201, returns movie with user_id = current user.
GET /movies/<id> → 200 for owner, 403 for non-owner, 404 if missing/deleted.
PATCH /movies/<id> → 200 and persists changes.
DELETE /movies/<id> → 204; later GET → 404.
Pagination on GET /movies with page / per_page and metadata: page, pages, per_page, total.

App structure & config


App factory: moviemaestro.create_app(config_name) in moviemaestro/__init__.py.
Config selected via config_by_name[config_name].
Requires SQLALCHEMY_DATABASE_URI and JWT_SECRET; raises if missing.
Extensions: db, migrate initialized in the factory.
Blueprints: main_bp, auth_bp, movie_bp.
WSGI entry: moviemaestro/wsgi.py:
config_name = os.getenv("FLASK_CONFIG", "production")
app = create_app(config_name)
Health check: GET /health → {"status": "ok"}.

Database & migrations


Uses Postgres via SQLAlchemy.
Local dev DATABASE_URL (host):
postgresql+psycopg://moviemaestro:...@localhost:5432/moviemaestro_dev
Inside Docker Compose, DATABASE_URL overridden to use hostname db:
postgresql+psycopg://movie:...@db:5432/moviemaestro
Migrations managed with Flask-Migrate / Alembic.
Schema created with flask db upgrade (run inside the web container under Compose).

Docker & Docker Compose


Dockerfile:

Base: python:3.12-slim.
WORKDIR /app.
Install deps from requirements.txt (includes psycopg[binary] and gunicorn).
Copy project code (with .dockerignore excluding .env, .venv, .git, pycache, local DB, etc.).
Env: PYTHONUNBUFFERED=1, PYTHONDONTWRITEBYTECODE=1, PIP_NO_CACHE_DIR=1, FLASK_CONFIG=production.
Runs as non-root appuser.
EXPOSE 8000.
CMD ["sh", "-c", "exec gunicorn -b 0.0.0.0:${PORT:-8000} moviemaestro.wsgi:app"].
Compose (docker-compose.yml):

web service:
build: . from Dockerfile.
ports: "8000:8000".
env_file: .env.
Overrides DATABASE_URL to use db hostname.
depends_on db with condition: service_healthy.
db service:
image: postgres:16.
POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_DB.
Named volume db_data:/var/lib/postgresql/data for persistence.
healthcheck using pg_isready.
db_data named volume keeps data across docker compose down / up (only down -v wipes it).

Runtime & env


.env (not committed, not copied into image) holds:
DATABASE_URL (host value; overridden in Compose).
JWT_SECRET.
FLASK_CONFIG (optional).
.env.example documents all required vars with placeholders.

How to run


Local (host):
flask --app moviemaestro:create_app db upgrade
flask --app moviemaestro:create_app run --port 8000
Docker image only:
docker build -t moviemaestro-api .
docker run --rm --env-file .env -p 8000:8000 moviemaestro-api
Docker Compose (app + Postgres):
docker compose up --build
docker compose exec web flask --app moviemaestro:create_app db upgrade
Verify: /health, register, login, movies.
Restart & persistence: docker compose down → up -d → movie still present via db_data volume.

Branch & git


Current branch: unit-4-containerization.
.env ignored by git and not in image; .env.example tracked.
Migrations tracked under migrations/.

Deployment target

Deployed Dockerized app to Render as a Web Service using unit-4-containerization / v1.0.
App served by Gunicorn inside the container, binding to 0.0.0.0:${PORT:-8000}.
Production database

Production DB is Neon Postgres using postgresql+psycopg://...&sslmode=require&channel_binding=require.
DATABASE_URL and JWT_SECRET are set only in Render environment (not in .env or Git).
Migrations in production

Dockerfile CMD runs flask --app moviemaestro:create_app db upgrade before starting Gunicorn so Neon schema matches migrations.
Health + parity

/health returns {"status": "ok"} with 200 locally and on https://moviemaestro.onrender.com/health.
Auth and movies endpoints verified with curl:
/auth/register and /auth/login return the same statuses/JSON structure local vs live.
/movies create + paginated list behave identically (same fields + pagination keys).