from src.app import app, api, db
from src.models import ApiUsage, CastMember, CrewMember, Movie, Playlist, User
from src.seed import seed_default_users


if __name__ == "__main__":
    app.run(debug=True, port=5000)
