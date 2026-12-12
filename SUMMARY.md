Project: MovieMaestro – backend API

Core resource: movies (planned)

Run command: python -m moviemaestro  (launches on port 5000)

Models: User(id, username, email, password_hash, created_at) with unique username/email

Auth: not implemented yet; DB ready with users table

Structure: moviemaestro/__init__.py app factory, routes.py with main_bp, extensions.py for db and migrate

DB: sqlite:///dev.db at instance/dev.db, migrations via Flask-Migrate

Tech stack: Python, Flask, Flask-SQLAlchemy, Flask-Migrate

Current branch: unit-2-users

Next step: implement registration/login and auth behavior (future units)