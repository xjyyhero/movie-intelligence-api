import os

from src.app import app, api, db
from src.models import ApiUsage, CastMember, CrewMember, Movie, Playlist, User
from src.seed import seed_default_users


if __name__ == "__main__":
    app.run(
        debug=os.getenv("FLASK_DEBUG", "1") == "1",
        host=os.getenv("FLASK_HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "5000")),
    )
