from flask import Flask
from dotenv import load_dotenv

load_dotenv()  # Load environment variables from .env file
from .config import config_by_name
from .extensions import db, migrate


def create_app(config_name="development"):
    try:
        config_class = config_by_name[config_name]
    except KeyError:
        raise ValueError(
            f"Unknown config '{config_name}'. "
            f"Choose from: {', '.join(config_by_name)}"
        )

    app = Flask(__name__)
    app.config.from_object(config_class)
    # print("SQLALCHEMY_DATABASE_URI:", app.config["SQLALCHEMY_DATABASE_URI"])

    for key in ("SQLALCHEMY_DATABASE_URI", "JWT_SECRET_KEY"):
        if not app.config.get(key):
            raise RuntimeError(
                f"{key} is not set for the '{config_name}' config. "
                "Set DATABASE_URL and JWT_SECRET in the environment."
            )

    db.init_app(app)
    migrate.init_app(app, db)

    from .routes import main_bp, auth_bp, movie_bp
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(movie_bp)

    return app