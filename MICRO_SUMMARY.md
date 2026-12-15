1. Core resource & ownership


Core resource is Movie, with a non-null user_id FK.
Every movie is owned by exactly one user.
get_owned_movie enforces:
404 NOT_FOUND if the movie doesn’t exist.
403 FORBIDDEN if it exists but user_id != g.current_user_id.
2. Full CRUD, happy path


With a valid non-admin user token:


Create:
POST /movies → 201 CREATED

Body includes title, release_year, genre, duration_minutes, description.
Response echoes the movie with user_id set to the current user.
Read (single):
GET /movies/<id> → 200 OK with full movie JSON.

Update:
PATCH /movies/<id> → 200 OK

Updates allowed fields (e.g. title, description).
Follow-up GET shows the changes persisted.
Delete:
DELETE /movies/<id> → 204 NO CONTENT

Follow-up GET on the same ID → 404 NOT_FOUND.

This proves create → read → update → read → delete → 404 for the owner.

3. Auth vs authorization vs not found


You showed clear, consistent error behavior:


Authentication failures (401 UNAUTHORIZED):

No Authorization header.
Garbage token.
code: "UNAUTHORIZED", "Missing or invalid token".
You correctly labeled these as authentication (server can’t tell who you are).
Authorization failures (403 FORBIDDEN):

Valid token for non-owner hitting another user’s movie (GET, PATCH, DELETE).
code: "FORBIDDEN", "You do not own this movie".
A later GET with the owner’s token showed the movie was unchanged.
You correctly labeled these as authorization (server knows you, you’re just not allowed).
Not found (404 NOT_FOUND):

Requests to clearly missing IDs like /movies/999999.
Requests to a movie after it was deleted.
code: "NOT_FOUND", "Movie not found".

All follow the global error contract:

Json
{
  "error": {
    "code": "...",
    "message": "..."
  }
}
4. Pagination


GET /movies?page=1&per_page=2 (and page 2) as the owner:


Responses were:
200 OK.
items array length ≤ per_page (2 items).
Metadata included:
page
pages
per_page
total

This proves the list endpoint is bounded and returns pagination metadata.

5. Admin-only route


For /auth/admin-ping:


Non-admin token:

403 FORBIDDEN, code: "FORBIDDEN", "Admin access required".
Admin token:

200 OK with:
{
  "message": "pong, admin",
  "ok": true,
  "user": "userb2"
}

This proves the admin-only route rejects non-admins and accepts admins.

6. Git evidence


On branch unit-3-movies, git log -5 --oneline showed:


749bfe9 – Add GET /movies/<id> with JSON 404 for missing movies.
b62414c – Add PATCH and DELETE /movies/:id with validation and error handling.
02c3bb0 – Enforce movie ownership with 403 on GET, PATCH, DELETE.
43a6d52 – Add pagination to GET /movies with validation, total count, stable ordering.
4845f21 – Register movie_bp in app factory and fix movie route prefixes.

These commits line up with what you proved via curl. Your only unstaged changes were docs (SUMMARY.md, MICRO_SUMMARY.md).