Project: MovieMaestro API


Core resource & ownership

Core resource: Movie with non-null user_id FK.
Every movie is owned by exactly one user.
get_owned_movie:
404 NOT_FOUND if movie doesn’t exist.
403 FORBIDDEN if exists but user_id != g.current_user_id.
Auth & authorization

JWT-based auth with JWT_SECRET_KEY from env.
require_auth:
401 UNAUTHORIZED for missing/invalid token.
Attaches g.current_user_id for ownership checks.
Admin-only route /auth/admin-ping:
403 FORBIDDEN for non-admins.
200 OK with { "message": "pong, admin", ... } for admins.
Movies API

Full CRUD for owner:
POST /movies → 201, echoes movie with user_id set to current user.
GET /movies/<id> → 200 for owner, 403 for non-owner, 404 if missing/deleted.
PATCH /movies/<id> → 200 and persists changes.
DELETE /movies/<id> → 204, later GET → 404.
Pagination on GET /movies with page / per_page and metadata: page, pages, per_page, total.
App structure & config

App factory: moviemaestro.create_app(config_name) in moviemaestro/__init__.py.
Config selection via config_by_name[config_name].
Requires SQLALCHEMY_DATABASE_URI and JWT_SECRET_KEY; raises if missing.
Extensions: db, migrate initialized in factory.
Blueprints (main_bp, auth_bp, movie_bp) registered in factory.
WSGI entry: moviemaestro/wsgi.py:
config_name = os.getenv("FLASK_CONFIG", "production")
app = create_app(config_name)
Runtime & env

.env (not committed, not in image) provides:
DATABASE_URL → used to build SQLALCHEMY_DATABASE_URI.
JWT_SECRET.
FLASK_CONFIG (optional, defaults to production in container).
Health check: GET /health → 200 OK, body {"status": "ok"}.
Docker/containerization

Image built from Dockerfile using python:3.12-slim.
Dockerfile:
Sets WORKDIR /app.
Copies requirements.txt and runs pip install -r requirements.txt.
Copies project code (with .dockerignore excluding .env, .venv, .git, pycache, local DB, etc.).
Sets env: PYTHONUNBUFFERED=1, PYTHONDONTWRITEBYTECODE=1, PIP_NO_CACHE_DIR=1, FLASK_CONFIG=production.
Creates non-root appuser and switches to it.
EXPOSE 8000.
CMD ["sh", "-c", "exec gunicorn -b 0.0.0.0:${PORT:-8000} moviemaestro.wsgi:app"].
Build & run:
Build: docker build -t moviemaestro-api .
Run: docker run --rm --env-file .env -p 8000:8000 moviemaestro-api
Health: curl -i http://localhost:8000/health → 200 OK {"status":"ok"}.
JWT is stateless:
No session store needed in the image; any container with the code + JWT_SECRET_KEY can verify tokens.
Branch & git

Current branch: unit-4-containerization.
Earlier ownership/CRUD/pagination work on unit-3-movies (commits for ownership, CRUD, pagination, route registration).