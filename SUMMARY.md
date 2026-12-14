Project: MovieMaestro – backend API


Core resource:


Movies
Model: Movie
Table: movies
Fields:
id (Integer, PK)
title (String(200), required)
release_year (Integer, optional)
duration_minutes (Integer, optional)
genre (String(50), optional)
description (Text, optional)
created_at (DateTime, required, default datetime.now(timezone.utc))
user_id (Integer, required FK → users.id, indexed)
Ownership:
Every movie belongs to a user via user_id
DB enforces non-null + foreign key

Models & relationships:


User
Fields: id, username, email, password_hash, role, created_at
username and email unique
role: String(20), nullable=False, default "user", server_default="user"
Relationship: movies = relationship("Movie", back_populates="user", lazy="true")
Movie
Fields: as above
user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
Relationship: user = db.relationship("User", back_populates="movies")
Shell test confirms:
user.movies returns that user’s movies
movie.user returns the owning user

Auth:


POST /auth/register (in auth_bp)
Validates username, email, password
Stores password hash
409 on username/email conflict
POST /auth/login
Body: {"username": "...", "password": "..." }
On success issues JWT with:
sub = user ID (string)
role = user.role
iat, exp using JWT_LIFETIME_SECONDS
HS256 with JWT_SECRET_KEY
On failure: 401 INVALID_CREDENTIALS

Auth middleware / protected routes:


@require_auth decorator
Reads Authorization: Bearer <token>
On missing/invalid/expired: 401 with {"error": {"code": "UNAUTHORIZED", "message": "Missing or invalid token"}}
On success:
Decodes JWT
Sets g.current_user_id from sub (int)
GET /auth/me
Protected by @require_auth
Uses g.current_user_id to load user
Returns public profile JSON: id, username, email, created_at
PATCH /auth/me
Protected by @require_auth
Requires non-empty JSON body
Allowlist: username, email
Enforces uniqueness, returns:
409 USERNAME_TAKEN / 409 EMAIL_TAKEN
400 INVALID_INPUT on unsupported fields
Returns updated profile

Roles & admin access:


DB:
User.role column with default "user"
Admin creation:
Via Flask shell:
flask --app moviemaestro:create_app shell
Set user.role = "admin", commit
Admin-only route:
GET /auth/admin-ping
Uses @require_auth, then DB role check via g.current_user_id
Responses:
Admin → 200, { "ok": true, "message": "pong, admin", ... }
Non-admin → 403 FORBIDDEN, { "error": {"code": "FORBIDDEN", "message": "Admin access required"} }
Missing/invalid token → 401 UNAUTHORIZED

Cross-account behavior:


/auth/me only uses g.current_user_id
Users:
Can only see/update their data
Cannot take another user’s username/email (409s)
Cannot change identity via body; identity + role come from token + DB

Security / testing notes:


docs/security-notes.md:
Curl transcripts for:
Wrong-password login → 401
Non-admin → /auth/admin-ping → 403
No token / fake token on /auth/me → 401
Recorded in commit c599501 on unit-2-users

Structure:


moviemaestro/__init__.py
create_app(config_name="development")
Initializes db, migrate
Registers main_bp, auth_bp
moviemaestro/routes.py
main_bp = Blueprint("main", __name__)
auth_bp = Blueprint("auth", __name__, url_prefix="/auth")
Contains auth routes + require_auth
moviemaestro/models.py
User and Movie models

Config:


SQLALCHEMY_DATABASE_URI from DATABASE_URL
Dev: sqlite:///dev.db
JWT_SECRET_KEY from JWT_SECRET
JWT_LIFETIME_SECONDS default: 3600
DEBUG, TESTING per environment

DB:


sqlite:///dev.db at instance/dev.db
Managed via Flask-Migrate
Latest head includes:
users.role
movies table with required user_id

Run command:


python -m moviemaestro (port 5000)

Next step:


Add Movie CRUD endpoints that:
Create movies owned by g.current_user_id
List only movies for the current user
Update/delete only if the movie belongs to the current user