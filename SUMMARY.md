Project: MovieMaestro – backend API

Core resource: movies (planned)

Run command: python -m moviemaestro  (launches on port 5000)

Models: User(id, username, email, password_hash, created_at) with unique username/email

Auth:

POST /auth/register
    Validates username, email, password
    Enforces length + email format
    Stores password_hash with generate_password_hash
    Handles conflicts with 409 responses

POST /auth/login
    Accepts JSON { "username": "...", "password": "..." }
    Looks up user by username
    Verifies password with check_password_hash
    On success:
    Issues JWT with claims:
    sub = str(user.id)
    role = "user"
    iat = current UTC time
    exp = UTC now + JWT_LIFETIME_SECONDS
    Signs with HS256 and JWT_SECRET_KEY from config
    Returns 200 with { "access_token": "<jwt>" }
    On failure (unknown user or wrong password):
    Returns 401 with
    {"error": {"code": "INVALID_CREDENTIALS", "message": "Invalid username or password"}}

Structure: moviemaestro/__init__.py app factory, routes.py with main_bp, extensions.py for db and migrate

Config:

    SQLALCHEMY_DATABASE_URI from DATABASE_URL (dev falls back to sqlite:///dev.db)
    JWT_SECRET_KEY from JWT_SECRET
    JWT_LIFETIME_SECONDS from env, default 3600
    DEBUG, TESTING flags per environment
    App factory in moviemaestro/__init__.py, main_bp routes in routes.py, db + migrate in extensions.py

DB: sqlite:///dev.db at instance/dev.db, migrations via Flask-Migrate

Tech stack: Python, Flask, Flask-SQLAlchemy, Flask-Migrate

Current branch: unit-2-users

Next step: Add movie model + routes (protected by JWT later): e.g. create/list movies owned by the logged-in user.