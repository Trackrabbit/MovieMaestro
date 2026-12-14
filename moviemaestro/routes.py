from flask import Blueprint, jsonify, request, current_app, g
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash, check_password_hash

from .extensions import db
from .models import User, Movie

from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt

main_bp = Blueprint("main", __name__)
auth_bp = Blueprint("auth", __name__, url_prefix="/auth")
movie_bp = Blueprint("movie", __name__, url_prefix="/movies")

MAX_USERNAME_LEN = 32
MIN_PASSWORD_LEN = 8
ALLOWED_PROFILE_FIELDS = {"username", "email"}

DEFAULT_PAGE = 1
DEFAULT_PER_PAGE = 10
MAX_PER_PAGE = 50

def parse_positive_int(name, default, maximum=None):
    """Return (value, error_message). Exactly one is None."""
    raw = request.args.get(name)
    if raw is None:
        return default, None
    try:
        value = int(raw)
    except ValueError:
        return None, f"{name} must be an integer"
    if value < 1:
        return None, f"{name} must be at least 1"
    if maximum is not None and value > maximum:
        return None, f"{name} must be at most {maximum}"
    return value, None

def error_response(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status

def valid_email(email):
    if email.count("@") != 1:
        return False
    local, domain = email.split("@")
    return bool(local) and "." in domain and not domain.startswith(".") and not domain.endswith(".")

def movie_to_dict(m):
    return {
        "id": m.id,
        "title": m.title,
        "release_year": m.release_year,
        "duration_minutes": m.duration_minutes,
        "genre": m.genre,
        "description": m.description,
        "created_at": m.created_at.isoformat(),
        "user_id": m.user_id,
    }

def invalid(message):
    return jsonify({"error": {"code": "INVALID_INPUT", "message": message}}), 400

def get_movie_by_id(movie_id):
    return db.session.get(Movie, movie_id)

def invalid_input(message):
    return jsonify({"error": {"code": "INVALID_INPUT",
                              "message": message}}), 400

def not_found():
    return jsonify({"error": {"code": "NOT_FOUND",
                              "message": "Movie not found"}}), 404


def forbidden():
    return jsonify({"error": {"code": "FORBIDDEN",
                              "message": "You do not own this movie"}}), 403


def get_owned_movie(movie_id):
    """Return (movie, error_response). Exactly one of them is None."""
    movie = db.session.get(Movie, movie_id)
    if movie is None:
        return None, not_found()
    if movie.user_id != g.current_user_id:
        return None, forbidden()
    return movie, None

@main_bp.route("/")
def index():
    return "MovieMaestro is running."


@main_bp.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200

def require_auth(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        parts = header.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            return error_response("UNAUTHORIZED", "Missing or invalid token", 401)

        try:
            payload = jwt.decode(
                parts[1],
                current_app.config["JWT_SECRET_KEY"],
                algorithms=["HS256"],
                options={"require": ["exp", "sub"]},
            )
            user_id = int(payload["sub"])
        except jwt.ExpiredSignatureError:
            return error_response("TOKEN_EXPIRED", "Token has expired", 401)
        except (jwt.InvalidTokenError, ValueError, TypeError):
            return error_response("UNAUTHORIZED", "Missing or invalid token", 401)

        g.current_user_id = user_id
        return view(*args, **kwargs)

    return wrapper

@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("INVALID_INPUT", "Request body must be a JSON object", 400)

    username = str(data.get("username") or "").strip()
    email = str(data.get("email") or "").strip()
    password = str(data.get("password") or "").strip()

    if not username:
        return error_response("INVALID_INPUT", "Username is required", 400)
    if not email:
        return error_response("INVALID_INPUT", "Email is required", 400)
    if not password:
        return error_response("INVALID_INPUT", "Password is required", 400)

    if len(username) > MAX_USERNAME_LEN:
        return error_response(
            "INVALID_INPUT", f"Username must be at most {MAX_USERNAME_LEN} characters", 400
        )
    if len(password) < MIN_PASSWORD_LEN:
        return error_response(
            "INVALID_INPUT", f"Password must be at least {MIN_PASSWORD_LEN} characters", 400
        )
    if not valid_email(email):
        return error_response("INVALID_INPUT", "Email is not valid", 400)

    if User.query.filter_by(username=username).first():
        return error_response("USERNAME_TAKEN", "Username already exists", 409)
    if User.query.filter_by(email=email).first():
        return error_response("EMAIL_TAKEN", "Email already exists", 409)

    user = User(
        username=username,
        email=email,
        password_hash=generate_password_hash(password),
    )
    db.session.add(user)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error_response("CONFLICT", "Username or email already exists", 409)

    return (
        jsonify(
            {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "created_at": user.created_at.isoformat(),
            }
        ),
        201,
    )

@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("INVALID_INPUT", "Request body must be a JSON object", 400)

    username = str(data.get("username") or "").strip()
    password = str(data.get("password") or "")

    if not username:
        return error_response("INVALID_INPUT", "Username is required", 400)
    if not password:
        return error_response("INVALID_INPUT", "Password is required", 400)

    user = User.query.filter_by(username=username).first()
    if user is None or not check_password_hash(user.password_hash, password):
        return error_response("INVALID_CREDENTIALS", "Invalid username or password", 401)

    now = datetime.now(timezone.utc)
    lifetime = current_app.config["JWT_LIFETIME_SECONDS"]
    payload = {
        "sub": str(user.id),
        "role": "user",
        "iat": now,
        "exp": now + timedelta(seconds=lifetime),
    }
    token = jwt.encode(
        payload, current_app.config["JWT_SECRET_KEY"], algorithm="HS256"
    )

    return jsonify({"access_token": token}), 200

@auth_bp.route("/me", methods=["GET"])
@require_auth
def me():
    user = db.session.get(User, g.current_user_id)
    if user is None:
        return error_response("UNAUTHORIZED", "Missing or invalid token", 401)

    return jsonify(
        {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "created_at": user.created_at.isoformat(),
        }
    ), 200

@auth_bp.route("/me", methods=["PATCH"])
@require_auth
def update_me():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return error_response("INVALID_INPUT", "Request body must be a non-empty JSON object", 400)

    unknown = set(data) - ALLOWED_PROFILE_FIELDS
    if unknown:
        return error_response(
            "INVALID_INPUT",
            "Unsupported field(s): " + ", ".join(sorted(unknown)),
            400,
        )

    user = db.session.get(User, g.current_user_id)
    if user is None:
        return error_response("UNAUTHORIZED", "Missing or invalid token", 401)

    if "username" in data:
        username = str(data["username"] or "").strip()
        if not username:
            return error_response("INVALID_INPUT", "Username is required", 400)
        if len(username) > MAX_USERNAME_LEN:
            return error_response(
                "INVALID_INPUT", f"Username must be at most {MAX_USERNAME_LEN} characters", 400
            )
        taken = User.query.filter(User.username == username, User.id != user.id).first()
        if taken:
            return error_response("USERNAME_TAKEN", "Username already exists", 409)
        user.username = username

    if "email" in data:
        email = str(data["email"] or "").strip()
        if not email or not valid_email(email):
            return error_response("INVALID_INPUT", "Email is not valid", 400)
        taken = User.query.filter(User.email == email, User.id != user.id).first()
        if taken:
            return error_response("EMAIL_TAKEN", "Email already exists", 409)
        user.email = email

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error_response("CONFLICT", "Username or email already exists", 409)

    return jsonify(
        {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "created_at": user.created_at.isoformat(),
        }
    ), 200

@auth_bp.route("/admin-ping", methods=["GET"])
@require_auth
def admin_ping():
    user = db.session.get(User, g.current_user_id)
    if user is None:
        return error_response("UNAUTHORIZED", "Missing or invalid token", 401)
    if user.role != "admin":
        return error_response("FORBIDDEN", "Admin access required", 403)

    return jsonify({"ok": True, "message": "pong, admin", "user": user.username}), 200

@movie_bp.route("", methods=["POST"])
@require_auth
def create_movie():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return invalid("JSON object body required")

    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        return invalid("title is required")
    title = title.strip()
    if len(title) > 200:
        return invalid("title must be 200 characters or fewer")

    for field in ("release_year", "duration_minutes"):
        value = data.get(field)
        if value is not None and (isinstance(value, bool) or not isinstance(value, int)):
            return invalid(f"{field} must be an integer")

    genre = data.get("genre")
    if genre is not None and (not isinstance(genre, str) or len(genre) > 50):
        return invalid("genre must be a string of 50 characters or fewer")

    description = data.get("description")
    if description is not None and not isinstance(description, str):
        return invalid("description must be a string")

    movie = Movie(
        title=title,
        release_year=data.get("release_year"),
        duration_minutes=data.get("duration_minutes"),
        genre=genre,
        description=description,
        user_id=g.current_user_id,
    )
    db.session.add(movie)
    db.session.commit()
    return jsonify(movie_to_dict(movie)), 201


@movie_bp.route("", methods=["GET"])
@require_auth
def list_movies():
    page, err = parse_positive_int("page", DEFAULT_PAGE)
    if err:
        return invalid_input(err)
    per_page, err = parse_positive_int("per_page", DEFAULT_PER_PAGE, MAX_PER_PAGE)
    if err:
        return invalid_input(err)

    base = Movie.query.filter_by(user_id=g.current_user_id)

    total = base.count()
    pages = (total + per_page - 1) // per_page   # ceiling division

    offset = (page - 1) * per_page
    movies = (base.order_by(Movie.id.asc())
                  .offset(offset)
                  .limit(per_page)
                  .all())

    return jsonify({
        "items": [movie_to_dict(m) for m in movies],
        "page": page,
        "per_page": per_page,
        "total": total,
        "pages": pages,
    }), 200

@movie_bp.route("<int:movie_id>", methods=["GET"])
@require_auth
def get_movie(movie_id):
    movie, error = get_owned_movie(movie_id)
    if error:
        return error
    
    return jsonify(movie_to_dict(movie)), 200

@movie_bp.route("<int:movie_id>", methods=["PATCH"])
@require_auth
def update_movie(movie_id):
    movie, error = get_owned_movie(movie_id)
    if error:
        return error

    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return invalid("Non-empty JSON object body required")

    allowed = {"title", "release_year", "duration_minutes", "genre", "description"}
    unknown = set(data) - allowed
    if unknown:
        return invalid(f"Unsupported fields: {', '.join(sorted(unknown))}")

    if "title" in data:
        title = data["title"]
        if not isinstance(title, str) or not title.strip() or len(title.strip()) > 200:
            return invalid("title must be a non-empty string of 200 characters or fewer")
        movie.title = title.strip()

    for field in ("release_year", "duration_minutes"):
        if field in data:
            v = data[field]
            if v is not None and (isinstance(v, bool) or not isinstance(v, int)):
                return invalid(f"{field} must be an integer or null")
            setattr(movie, field, v)

    if "genre" in data:
        v = data["genre"]
        if v is not None and (not isinstance(v, str) or len(v) > 50):
            return invalid("genre must be a string of 50 characters or fewer")
        movie.genre = v

    if "description" in data:
        v = data["description"]
        if v is not None and not isinstance(v, str):
            return invalid("description must be a string")
        movie.description = v

    db.session.commit()
    return jsonify(movie_to_dict(movie)), 200


@movie_bp.route("<int:movie_id>", methods=["DELETE"])
@require_auth
def delete_movie(movie_id):
    movie, error = get_owned_movie(movie_id)
    if error:
        return error

    db.session.delete(movie)
    db.session.commit()
    return "", 204