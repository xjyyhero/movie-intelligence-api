from flask import request
from flask_restx import Namespace, Resource, fields

from src.config import api, db
from src.helper import active_required, get_current_user_from_jwt
from src.models import Movie, Playlist

playlist_namespace = Namespace("playlists", description="Private playlist operations")

playlist_model = playlist_namespace.model(
    "Playlist",
    {
        "id": fields.Integer(required=True, description="Playlist id"),
        "name": fields.String(required=True, description="Playlist name (unique per user)"),
        "created_at": fields.DateTime(required=True, description="Created time (Sydney TZ)"),
    },
)

playlist_create_model = playlist_namespace.model(
    "PlaylistCreate",
    {
        "name": fields.String(required=True, description="Playlist name"),
    },
)

movie_in_playlist_model = playlist_namespace.model(
    "PlaylistMovie",
    {
        "id": fields.Integer(required=True, description="Movie id"),
        "title": fields.String(description="Movie title"),
    },
)

playlist_list_response = playlist_namespace.model(
    "PlaylistListResponse",
    {
        "playlists": fields.List(fields.Nested(playlist_model)),
    },
)

playlist_movies_response = playlist_namespace.model(
    "PlaylistMoviesResponse",
    {
        "playlist_id": fields.Integer(required=True),
        "name": fields.String,
        "movies": fields.List(fields.Nested(movie_in_playlist_model)),
    },
)

playlist_add_movie_model = playlist_namespace.model(
    "PlaylistAddMovie",
    {
        "movie_id": fields.Integer(required=True, description="Movie id to add"),
    },
)


def _get_owned_playlist_or_404(playlist_id: int) -> Playlist:
    playlist = db.session.get(Playlist, playlist_id)
    if not playlist:
        api.abort(404, "Playlist not found")
    current_user = get_current_user_from_jwt()
    if not current_user or playlist.user_id != current_user.id:
        api.abort(403, "Forbidden")
    return playlist


@playlist_namespace.route("")
class Playlists(Resource):
    @playlist_namespace.doc(
        summary="List my playlists",
        description="All active accounts. View your own playlists only.",
    )
    @playlist_namespace.marshal_with(playlist_list_response)
    @playlist_namespace.response(200, "Playlists fetched successfully", playlist_list_response)
    @playlist_namespace.response(403, "Account is not active or not found")
    @active_required
    def get(self):
        current_user = get_current_user_from_jwt()
        playlists = (
            Playlist.query.filter(Playlist.user_id == current_user.id)
            .order_by(Playlist.created_at.desc(), Playlist.id.desc())
            .all()
        )
        return {"playlists": playlists}, 200

    @playlist_namespace.doc(
        summary="Create playlist",
        description="All active accounts. Create a private playlist (name unique per user).",
    )
    @playlist_namespace.expect(playlist_create_model)
    @playlist_namespace.marshal_with(playlist_model)
    @playlist_namespace.response(201, "Playlist created", playlist_model)
    @playlist_namespace.response(400, "Missing name")
    @playlist_namespace.response(409, "Playlist name already exists")
    @playlist_namespace.response(403, "Account is not active or not found")
    @active_required
    def post(self):
        current_user = get_current_user_from_jwt()
        data = request.json or {}
        name = (data.get("name") or "").strip()
        if not name:
            api.abort(400, "Missing name")
            return

        existing = Playlist.query.filter_by(user_id=current_user.id, name=name).first()
        if existing:
            api.abort(409, "Playlist name already exists")
            return

        playlist = Playlist(user_id=current_user.id, name=name)
        db.session.add(playlist)
        db.session.commit()
        return playlist, 201


@playlist_namespace.route("/<int:playlist_id>")
class PlaylistById(Resource):
    @playlist_namespace.doc(
        summary="Delete playlist",
        description="All active accounts. Delete your own playlist.",
    )
    @playlist_namespace.response(204, "Playlist deleted")
    @playlist_namespace.response(403, "Forbidden")
    @playlist_namespace.response(404, "Playlist not found")
    @active_required
    def delete(self, playlist_id: int):
        playlist = _get_owned_playlist_or_404(playlist_id)
        db.session.delete(playlist)
        db.session.commit()
        return "", 204


@playlist_namespace.route("/<int:playlist_id>/movies")
class PlaylistMovies(Resource):
    @playlist_namespace.doc(
        summary="View playlist movies",
        description="All active accounts. View all movies within your own playlist.",
    )
    @playlist_namespace.marshal_with(playlist_movies_response)
    @playlist_namespace.response(200, "Movies fetched", playlist_movies_response)
    @playlist_namespace.response(403, "Forbidden")
    @playlist_namespace.response(404, "Playlist not found")
    @active_required
    def get(self, playlist_id: int):
        playlist = _get_owned_playlist_or_404(playlist_id)
        movies = [{"id": m.id, "title": m.title} for m in playlist.movies]
        return {"playlist_id": playlist.id, "name": playlist.name, "movies": movies}, 200

    @playlist_namespace.doc(
        summary="Add movie to playlist",
        description="All active accounts. Add a movie to your own playlist.",
    )
    @playlist_namespace.expect(playlist_add_movie_model)
    @playlist_namespace.marshal_with(playlist_movies_response)
    @playlist_namespace.response(200, "Movie added", playlist_movies_response)
    @playlist_namespace.response(400, "Missing movie_id")
    @playlist_namespace.response(404, "Playlist or Movie not found")
    @playlist_namespace.response(409, "Movie already in playlist")
    @playlist_namespace.response(403, "Forbidden")
    @active_required
    def post(self, playlist_id: int):
        playlist = _get_owned_playlist_or_404(playlist_id)
        data = request.json or {}
        movie_id = data.get("movie_id")
        if movie_id is None:
            api.abort(400, "Missing movie_id")
            return
        try:
            movie_id_int = int(movie_id)
        except (TypeError, ValueError):
            api.abort(400, "Missing movie_id")
            return

        movie = db.session.get(Movie, movie_id_int)
        if not movie:
            api.abort(404, "Movie not found")
            return
        if any(m.id == movie_id_int for m in playlist.movies):
            api.abort(409, "Movie already in playlist")
            return

        playlist.movies.append(movie)
        db.session.commit()
        movies = [{"id": m.id, "title": m.title} for m in playlist.movies]
        return {"playlist_id": playlist.id, "name": playlist.name, "movies": movies}, 200


@playlist_namespace.route("/<int:playlist_id>/movies/<int:movie_id>")
class PlaylistMovieById(Resource):
    @playlist_namespace.doc(
        summary="Remove movie from playlist",
        description="All active accounts. Remove a movie from your own playlist.",
    )
    @playlist_namespace.marshal_with(playlist_movies_response)
    @playlist_namespace.response(200, "Movie removed", playlist_movies_response)
    @playlist_namespace.response(403, "Forbidden")
    @playlist_namespace.response(404, "Playlist or Movie not found")
    @active_required
    def delete(self, playlist_id: int, movie_id: int):
        playlist = _get_owned_playlist_or_404(playlist_id)
        movie = db.session.get(Movie, movie_id)
        if not movie:
            api.abort(404, "Movie not found")
            return
        if not any(m.id == movie_id for m in playlist.movies):
            api.abort(404, "Movie not in playlist")
            return
        playlist.movies.remove(movie)
        db.session.commit()
        movies = [{"id": m.id, "title": m.title} for m in playlist.movies]
        return {"playlist_id": playlist.id, "name": playlist.name, "movies": movies}, 200