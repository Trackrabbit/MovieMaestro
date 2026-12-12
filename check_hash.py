from dotenv import load_dotenv
load_dotenv()

from werkzeug.security import check_password_hash
from moviemaestro import create_app
from moviemaestro.models import User

app = create_app("development")

with app.app_context():
    user = User.query.filter_by(username="adam1").first()
    if user is None:
        print("User adam1 not found")
    else:
        print("Hash prefix:", user.password_hash.split("$")[0])
        print("Correct password:", check_password_hash(user.password_hash, "supersecret"))
        print("Wrong password:  ", check_password_hash(user.password_hash, "definitely-wrong"))