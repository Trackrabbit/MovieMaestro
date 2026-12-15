Project: MovieMaestro – backend API

Core resource: Movie


Movie fields


id: Integer, PK
title: String(200), required, non-empty
release_year: Integer, optional (can be null on PATCH)
duration_minutes: Integer, optional (can be null on PATCH)
genre: String(50), optional (can be null on PATCH)
description: Text, optional (can be null on PATCH)
created_at: DateTime, default datetime.now(timezone.utc)
user_id: Integer, required FK → users.id, indexed (ownership)

Ownership


Every movie belongs to exactly one user via user_id (DB-enforced non-null FK).
Helper get_owned_movie(movie_id):
Uses db.session.get(Movie, movie_id)
If missing → returns 404 via not_found() with:
{ "error": { "code": "NOT_FOUND", "message": "Movie not found" } }
If movie.user_id != g.current_user_id → returns 403 via forbidden() with:
{ "error": { "code": "FORBIDDEN", "message": "You do not own this movie" } }
Otherwise returns the movie
User model


Fields: id, username, email, password_hash, role, created_at
username, email unique
role: String(20), default "user" (also server_default="user")
Relationship: movies = relationship("Movie", back_populates="user")

Movie model


Fields as above
user = relationship("User", back_populates="movies")
Authentication & JWT


POST /auth/register
Validates username, email, password
On conflict:
409 with
{ "error": { "code": "USERNAME_TAKEN", "message": "Username already exists" } }
(Similar contract for email conflicts)
POST /auth/login
Body: {"username": "...", "password": "..." }
On success: returns JWT with claims:
sub: user ID (string)
role: user role
iat, exp: from JWT_LIFETIME_SECONDS
On bad credentials:
401 UNAUTHORIZED
{
  "error": {
    "code": "INVALID_CREDENTIALS",
    "message": "Invalid username or password"
  }
}

Auth middleware: @require_auth


Reads Authorization: Bearer <token>
Missing/invalid/expired token:
401 UNAUTHORIZED
{
  "error": {
    "code": "UNAUTHORIZED",
    "message": "Missing or invalid token"
  }
}
On success:
Decodes JWT
Sets g.current_user_id (int) from sub
Profile & admin


GET /auth/me
Protected
Uses g.current_user_id to load user
Returns: id, username, email, created_at
PATCH /auth/me
Protected
Requires non-empty JSON object
Allowed fields: username, email
Unknown fields → 400 INVALID_INPUT (using standard error shape)
Conflicts:
409 USERNAME_TAKEN / 409 EMAIL_TAKEN
GET /auth/admin-ping
Protected
Loads user by g.current_user_id and checks role
Admin:
200, e.g. { "ok": true, "message": "pong, admin", ... }
Non-admin:
403 FORBIDDEN
{
  "error": {
    "code": "FORBIDDEN",
    "message": "Admin access required"
  }
}
Bad/missing token: 401 UNAUTHORIZED from @require_auth
Global error contract (project-wide)


All errors use this JSON shape:

Json
{
  "error": {
    "code": "SOME_CODE",
    "message": "Human-readable message"
  }
}
Examples in use:


401 UNAUTHORIZED → "UNAUTHORIZED", "Missing or invalid token"
401 INVALID_CREDENTIALS → "INVALID_CREDENTIALS", "Invalid username or password"
403 FORBIDDEN (admin / ownership) → "FORBIDDEN", message explains why
404 NOT_FOUND (movies) → "NOT_FOUND", "Movie not found"
400 BAD REQUEST (validation) → "INVALID_INPUT", field-level messages like:
"title is required"
"title must be 200 characters or fewer"
"release_year must be an integer or null"
Movie endpoints


POST /movies

@require_auth
Creates movie with user_id = g.current_user_id
Validation (inline, centralized for this endpoint):
title: required, non-empty string, ≤ 200 chars
release_year, duration_minutes:
On create: ints if present
Errors like "release_year must be an integer"
genre: optional string, ≤ 50 chars
description: optional string
Bad input:
400 BAD REQUEST
{
  "error": {
    "code": "INVALID_INPUT",
    "message": "<field-specific message>"
  }
}
Success: 201 with full movie JSON (including user_id)
GET /movies

@require_auth
Returns only movies where movie.user_id == g.current_user_id
Ordered by created_at DESC
GET /movies/<int:movie_id>

@require_auth
Uses get_owned_movie(movie_id)
Outcomes:
No such ID:
404 NOT_FOUND with standard error body
Exists but owned by another user:
403 FORBIDDEN with "You do not own this movie"
Owned by current user:
200 with movie JSON
PATCH /movies/<int:movie_id>

@require_auth
Uses get_owned_movie(movie_id) first (403/404 as above)
Requires non-empty JSON object
Allowed fields: title, release_year, duration_minutes, genre, description
Rules:
title: non-empty string, ≤ 200 chars
release_year, duration_minutes: int or null; reject bool/strings
Bad types → 400 INVALID_INPUT with field-level message
genre: null or string ≤ 50 chars
description: null or string
Unknown fields → 400 INVALID_INPUT with standard envelope
Success: updates movie, returns 200 with updated JSON
DELETE /movies/<int:movie_id>

@require_auth
Uses get_owned_movie(movie_id) (403/404 as above)
If owned: deletes and returns 204 NO CONTENT
Later GET on same ID → 404 NOT_FOUND with standard body
Status semantics


400 BAD REQUEST → validation/malformed input (body issues), with field-level messages
401 UNAUTHORIZED → authentication failure (no or invalid token / wrong credentials)
403 FORBIDDEN → authorization failure (authenticated, but not allowed: wrong owner or non-admin)
404 NOT_FOUND → resource does not exist
409 CONFLICT → uniqueness conflicts on username/email