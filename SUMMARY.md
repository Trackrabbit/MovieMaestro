Project: MovieMaestro – backend API

Core resource: movies (planned)

Run command: python -m moviemaestro  (launches on port 5000)

Models: User(id, username, email, password_hash, created_at) with unique username/email

Auth: /auth/register with validation, conflict handling, and hashed password storage (scrypt via Werkzeug). Password hashing audited: DB stores only one-way hashes; verification confirmed via check_password_hash (True for correct password, False for wrong).

Structure: moviemaestro/__init__.py app factory, routes.py with main_bp, extensions.py for db and migrate

DB: sqlite:///dev.db at instance/dev.db, migrations via Flask-Migrate

Tech stack: Python, Flask, Flask-SQLAlchemy, Flask-Migrate

Current branch: unit-2-users

Next step: add a /auth/login endpoint that verifies credentials against User.password_hash, returns an auth token, and sets the foundation for protected movie-related routes.