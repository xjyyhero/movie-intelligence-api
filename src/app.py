from .auth import auth_namespace
from .movies import movies_namespace
from .playlist import playlist_namespace
from .state import state_namespace
from .config import api, app, db
from .seed import seed_default_users
from . import middleware  # Registers API usage logging.

api.add_namespace(auth_namespace)
api.add_namespace(movies_namespace)
api.add_namespace(playlist_namespace)
api.add_namespace(state_namespace)

with app.app_context():
    db.create_all()
    seed_default_users()


if __name__ == "__main__":
    app.run(debug=True, port=5000)
