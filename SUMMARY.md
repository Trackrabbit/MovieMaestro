Project: MovieMaestro – backend API


Core resource: movies (planned)


Run command: python -m moviemaestro (launches on port 5000)


Models:


User(id, username, email, password_hash, created_at) with unique username/email

Auth:


POST /auth/register (on auth_bp)

Validates username, email, password (length + email format)
Stores password_hash with generate_password_hash
Returns 409 on username/email conflicts
POST /auth/login (on auth_bp)

Accepts JSON { "username": "...", "password": "..." }
Looks up user by username and verifies password with check_password_hash
On success:
Issues JWT with claims:
sub = str(user.id)
role = "user"
iat = current UTC
exp = UTC now + JWT_LIFETIME_SECONDS
Signs with HS256 and JWT_SECRET_KEY from config
Returns 200 with { "access_token": "<jwt>" }
On failure:
Returns 401 with {"error": {"code": "INVALID_CREDENTIALS", "message": "Invalid username or password"}}
GET /auth/me (on auth_bp, protected)

Decorated with @require_auth
Uses g.current_user_id set by the decorator
Loads the User with that id and returns user JSON

Auth protection:


require_auth decorator:
Reads Authorization header, requires Bearer <token> format
Decodes JWT with current_app.config["JWT_SECRET_KEY"], algorithm HS256
Requires exp and sub, enforces expiry
Converts payload["sub"] to int and stores it in g.current_user_id
Returns 401 with {"code": "UNAUTHORIZED", "message": "Missing or invalid token"} for:
Missing header
Malformed header
Invalid / tampered / expired token
Only calls the route function if the token is valid

Structure:


moviemaestro/__init__.py

create_app(config_name="development")
Loads config class from config_by_name
Requires SQLALCHEMY_DATABASE_URI and JWT_SECRET_KEY
Initializes db and migrate
Registers:
main_bp (from .routes)
auth_bp (from .routes)
moviemaestro/routes.py

main_bp = Blueprint("main", __name__)
auth_bp = Blueprint("auth", __name__, url_prefix="/auth")
Routes for main and auth (including /auth/me)
require_auth decorator

Config:


SQLALCHEMY_DATABASE_URI from DATABASE_URL (dev falls back to sqlite:///dev.db)
JWT_SECRET_KEY from JWT_SECRET
JWT_LIFETIME_SECONDS from env (default 3600)
DEBUG, TESTING flags per environment

DB:


sqlite:///dev.db at instance/dev.db
Migrations via Flask-Migrate

Tech stack:


Python, Flask, Flask-SQLAlchemy, Flask-Migrate, JWT

Next step:


Add Movie model + routes (e.g. create/list movies owned by the logged-in user) and protect them with @require_auth.