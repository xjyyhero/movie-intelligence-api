from datetime import datetime

from src.config import SYDNEY_TZ, db


playlist_movies = db.Table(
    "playlist_movies",
    db.Column(
        "playlist_id",
        db.Integer,
        db.ForeignKey("playlist.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    db.Column(
        "movie_id",
        db.Integer,
        db.ForeignKey("movie.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    extend_existing=True,
)

class User(db.Model):
    __tablename__ = "user"
    __table_args__ = {"extend_existing": True}

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(50), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(SYDNEY_TZ), nullable=False)

    playlists = db.relationship("src.models.Playlist", backref="user", cascade="all, delete-orphan")
    api_usages = db.relationship("src.models.ApiUsage", backref="user", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User {self.username}>"


class Movie(db.Model):
    __tablename__ = "movie"
    __table_args__ = {"extend_existing": True}

    # Note: movie id comes from CSV (not autoincrement)
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(500))
    budget = db.Column(db.Float)
    genres = db.Column(db.Text)
    homepage = db.Column(db.Text)
    original_language = db.Column(db.String(20))
    original_title = db.Column(db.String(500))
    overview = db.Column(db.Text)
    popularity = db.Column(db.Float)
    production_companies = db.Column(db.Text)
    production_countries = db.Column(db.Text)
    release_date = db.Column(db.String(50))
    revenue = db.Column(db.Float)
    runtime = db.Column(db.Float)
    spoken_languages = db.Column(db.Text)
    status = db.Column(db.String(50))
    tagline = db.Column(db.Text)
    vote_average = db.Column(db.Float)
    vote_count = db.Column(db.Integer)
    keywords = db.Column(db.Text)

    cast_members = db.relationship("src.models.CastMember", backref="movie", cascade="all, delete-orphan")
    crew_members = db.relationship("src.models.CrewMember", backref="movie", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Movie {self.id} {self.title}>"


class CastMember(db.Model):
    __tablename__ = "cast_member"
    __table_args__ = {"extend_existing": True}

    id = db.Column(db.Integer, primary_key=True)
    movie_id = db.Column(db.Integer, db.ForeignKey("movie.id", ondelete="CASCADE"), nullable=False, index=True)
    person_id = db.Column(db.Integer, nullable=False, index=True)
    name = db.Column(db.String(300))
    character = db.Column(db.String(300))

    def __repr__(self):
        return f"<CastMember {self.person_id} {self.name}>"


class CrewMember(db.Model):
    __tablename__ = "crew_member"
    __table_args__ = {"extend_existing": True}

    id = db.Column(db.Integer, primary_key=True)
    movie_id = db.Column(db.Integer, db.ForeignKey("movie.id", ondelete="CASCADE"), nullable=False, index=True)
    person_id = db.Column(db.Integer, nullable=False, index=True)
    name = db.Column(db.String(300))
    department = db.Column(db.String(200))
    job = db.Column(db.String(200))

    def __repr__(self):
        return f"<CrewMember {self.person_id} {self.name}>"


class Playlist(db.Model):
    __tablename__ = "playlist"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    name = db.Column(db.String(200), nullable=False, index=True)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(SYDNEY_TZ), nullable=False, index=True)

    movies = db.relationship("Movie", secondary=playlist_movies, backref="playlists")

    __table_args__ = (
        db.UniqueConstraint("user_id", "name", name="uq_playlist_user_name"),
        db.Index("ix_playlist_user_created", "user_id", "created_at"),
        {"extend_existing": True},
    )

    def __repr__(self):
        return f"<Playlist {self.user_id} {self.name}>"

class ApiUsage(db.Model):
    __tablename__ = "api_usage"
    __table_args__ = {"extend_existing": True}

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    endpoint = db.Column(db.String(500), nullable=False)
    method = db.Column(db.String(20), nullable=False)
    status_code = db.Column(db.Integer)
    timestamp = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(SYDNEY_TZ), nullable=False, index=True)

    def __repr__(self):
        return f"<ApiUsage {self.user_id} {self.method} {self.endpoint}>"