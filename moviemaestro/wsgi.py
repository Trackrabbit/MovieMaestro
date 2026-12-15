import os

from moviemaestro import create_app

config_name = os.getenv("FLASK_CONFIG", "production")
app = create_app(config_name)