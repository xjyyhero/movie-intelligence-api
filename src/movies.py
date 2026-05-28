# from csv files, import movies and credits
import csv
import io
import json
import math
from typing import Any, Optional

from flask import request
from flask_restx import Namespace, Resource, fields
from rapidfuzz import fuzz, process
from werkzeug.datastructures import FileStorage

from src.config import api, db
from src.helper import active_required, admin_required
from src.models import CastMember, CrewMember, Movie

movies_namespace = Namespace('movies', description='Movies related operations')
import_parser = movies_namespace.parser()
import_parser.add_argument('movies_file', type=FileStorage, location='files', required=True, help='The movies CSV file to import')
import_parser.add_argument('credits_file', type=FileStorage, location='files', required=True, help='The credits CSV file to import')


def _is_blank(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    if isinstance(value, str):
        return not value.strip()
    return False


def _read_csv_rows(file_storage: FileStorage) -> tuple[list[dict[str, str]], set[str]]:
    raw = file_storage.read()
    if isinstance(raw, str):
        text = raw
    else:
        text = raw.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    rows = [row for row in reader if any((value or "").strip() for value in row.values())]
    return rows, set(reader.fieldnames or [])


def _to_int(value: Any) -> Optional[int]:
    if _is_blank(value):
        return None
    try:
        return int(float(value))
    except Exception:
        return None


def _to_float(value: Any) -> Optional[float]:
    if _is_blank(value):
        return None
    try:
        return float(value)
    except Exception:
        return None


def _to_str(value: Any) -> Optional[str]:
    if _is_blank(value):
        return None
    s = str(value).strip()
    return s or None


def _parse_json_list(value: Any) -> list[dict]:
    if _is_blank(value):
        return []
    if isinstance(value, list):
        return [x for x in value if isinstance(x, dict)]
    if isinstance(value, dict):
        return [value]
    if isinstance(value, str):
        s = value.strip()
        if not s or s.lower() in {"null", "none", "nan"}:
            return []
        try:
            parsed = json.loads(s)
        except Exception:
            return []
        if isinstance(parsed, list):
            return [x for x in parsed if isinstance(x, dict)]
        if isinstance(parsed, dict):
            return [parsed]
    return []


@movies_namespace.route('/import')
class ImportMovies(Resource):
    @movies_namespace.doc(summary='Import movies and credits', description='Import movies and credits from CSV files')
    @movies_namespace.expect(import_parser)
    @admin_required
    def post(self):
        args = import_parser.parse_args()
        movies_file = args['movies_file']
        credits_file = args['credits_file']
        if not movies_file or not credits_file:
            api.abort(400, 'Missing movies or credits file')
            return
        try:
            movies_rows, movies_cols = _read_csv_rows(movies_file)
        except Exception as e:
            api.abort(400, f'Error reading movies file: {e}')
            return
        try:
            credits_rows_data, credits_cols = _read_csv_rows(credits_file)
        except Exception as e:
            api.abort(400, f'Error reading credits file: {e}')
            return

        required_movies_cols = {'id', 'title'}
        if not required_movies_cols.issubset(movies_cols):
            api.abort(400, f'Movies CSV missing required columns: {sorted(required_movies_cols)}')
            return

        required_credits_cols = {'movie_id', 'cast', 'crew'}
        if not required_credits_cols.issubset(credits_cols):
            api.abort(400, f'Credits CSV missing required columns: {sorted(required_credits_cols)}')
            return

        movies_created = 0
        movies_updated = 0
        credits_rows = 0
        cast_added = 0
        crew_added = 0

        # 先导入/更新 Movie（允许重复导入：存在则更新）
        for row in movies_rows:
            movie_id = _to_int(row.get('id'))
            if movie_id is None:
                continue

            movie = db.session.get(Movie, movie_id)
            is_new = movie is None
            if is_new:
                movie = Movie(id=movie_id)

            movie.title = _to_str(row.get('title'))
            movie.budget = _to_float(row.get('budget'))
            movie.genres = _to_str(row.get('genres'))
            movie.homepage = _to_str(row.get('homepage'))
            movie.original_language = _to_str(row.get('original_language'))
            movie.original_title = _to_str(row.get('original_title'))
            movie.overview = _to_str(row.get('overview'))
            movie.popularity = _to_float(row.get('popularity'))
            movie.production_companies = _to_str(row.get('production_companies'))
            movie.production_countries = _to_str(row.get('production_countries'))
            movie.release_date = _to_str(row.get('release_date'))
            movie.revenue = _to_float(row.get('revenue'))
            movie.runtime = _to_float(row.get('runtime'))
            movie.spoken_languages = _to_str(row.get('spoken_languages'))
            movie.status = _to_str(row.get('status'))
            movie.tagline = _to_str(row.get('tagline'))
            movie.vote_average = _to_float(row.get('vote_average'))
            movie.vote_count = _to_int(row.get('vote_count'))
            movie.keywords = _to_str(row.get('keywords'))

            if is_new:
                db.session.add(movie)
                movies_created += 1
            else:
                movies_updated += 1

        db.session.commit()

        # 再导入 credits（cast/crew）；为了可重复导入，先清掉该 movie 旧的 cast/crew 再插入
        for row in credits_rows_data:
            movie_id = _to_int(row.get('movie_id'))
            if movie_id is None:
                continue
            movie = db.session.get(Movie, movie_id)
            if not movie:
                # credits 里有但 movies 里没的，跳过
                continue

            credits_rows += 1
            CastMember.query.filter(CastMember.movie_id == movie_id).delete(synchronize_session=False)
            CrewMember.query.filter(CrewMember.movie_id == movie_id).delete(synchronize_session=False)

            for item in _parse_json_list(row.get('cast')):
                person_id = _to_int(item.get('id'))
                name = _to_str(item.get('name'))
                character = _to_str(item.get('character'))
                if person_id is None or not name:
                    continue
                db.session.add(
                    CastMember(movie_id=movie_id, person_id=person_id, name=name, character=character)
                )
                cast_added += 1

            for item in _parse_json_list(row.get('crew')):
                person_id = _to_int(item.get('id'))
                name = _to_str(item.get('name'))
                department = _to_str(item.get('department'))
                job = _to_str(item.get('job'))
                if person_id is None or not name:
                    continue
                db.session.add(
                    CrewMember(movie_id=movie_id, person_id=person_id, name=name, department=department, job=job)
                )
                crew_added += 1

        db.session.commit()

        return {
            'message': 'Movies and credits imported successfully',
            'movies_created': movies_created,
            'movies_updated': movies_updated,
            'credits_rows_processed': credits_rows,
            'cast_added': cast_added,
            'crew_added': crew_added,
        }, 200


movie_response_model = movies_namespace.model('Movie', {
    'id': fields.Integer(required=True),
    'title': fields.String,
    'budget': fields.Float,
    'genres': fields.String,
    'homepage': fields.String,
    'original_language': fields.String,
    'original_title': fields.String,
    'overview': fields.String,
    'popularity': fields.Float,
    'production_companies': fields.String,
    'production_countries': fields.String,
    'release_date': fields.String,
    'revenue': fields.Float,
    'runtime': fields.Float,
    'spoken_languages': fields.String,
    'status': fields.String,
    'tagline': fields.String,
    'vote_average': fields.Float,
    'vote_count': fields.Integer,
    'keywords': fields.String,
})


cast_credit_model = movies_namespace.model('CastCredit', {
    'movie_id': fields.Integer(required=True),
    'movie_title': fields.String,
    'character': fields.String,
})


crew_credit_model = movies_namespace.model('CrewCredit', {
    'movie_id': fields.Integer(required=True),
    'movie_title': fields.String,
    'department': fields.String,
    'job': fields.String,
})


cast_member_detail_model = movies_namespace.model('CastMemberDetail', {
    'person_id': fields.Integer(required=True),
    'name': fields.String(required=True),
    'credits': fields.List(fields.Nested(cast_credit_model)),
})


crew_member_detail_model = movies_namespace.model('CrewMemberDetail', {
    'person_id': fields.Integer(required=True),
    'name': fields.String(required=True),
    'credits': fields.List(fields.Nested(crew_credit_model)),
})


search_parser = movies_namespace.parser()
search_parser.add_argument('title', type=str, required=False, location='args')
search_parser.add_argument('cast', type=str, required=False, location='args')
search_parser.add_argument('crew', type=str, required=False, location='args')
search_parser.add_argument('limit', type=int, required=False, default=20, location='args')


@movies_namespace.route('/<int:movie_id>')
class MovieById(Resource):
    @movies_namespace.doc(summary='Get movie by ID', description='All active accounts. Retrieve detailed movie information by ID.')
    @movies_namespace.marshal_with(movie_response_model)
    @movies_namespace.response(200, 'Movie found', movie_response_model)
    @movies_namespace.response(403, 'Account is not active or not found')
    @movies_namespace.response(404, 'Movie not found')
    @active_required
    def get(self, movie_id: int):
        movie = db.session.get(Movie, movie_id)
        if not movie:
            api.abort(404, 'Movie not found')
            return
        return movie, 200


@movies_namespace.route('/cast/<int:person_id>')
class CastMemberById(Resource):
    @movies_namespace.doc(summary='Get cast member by ID', description='All active accounts. Retrieve cast member credits by person ID.')
    @movies_namespace.marshal_with(cast_member_detail_model)
    @movies_namespace.response(200, 'Cast member found', cast_member_detail_model)
    @movies_namespace.response(403, 'Account is not active or not found')
    @movies_namespace.response(404, 'Cast member not found')
    @active_required
    def get(self, person_id: int):
        rows = (
            db.session.query(CastMember, Movie)
            .join(Movie, Movie.id == CastMember.movie_id)
            .filter(CastMember.person_id == person_id)
            .all()
        )
        if not rows:
            api.abort(404, 'Cast member not found')
            return
        name = rows[0][0].name
        credits = [
            {'movie_id': m.id, 'movie_title': m.title, 'character': cm.character}
            for cm, m in rows
        ]
        return {'person_id': person_id, 'name': name, 'credits': credits}, 200


@movies_namespace.route('/crew/<int:person_id>')
class CrewMemberById(Resource):
    @movies_namespace.doc(summary='Get crew member by ID', description='All active accounts. Retrieve crew member credits by person ID.')
    @movies_namespace.marshal_with(crew_member_detail_model)
    @movies_namespace.response(200, 'Crew member found', crew_member_detail_model)
    @movies_namespace.response(403, 'Account is not active or not found')
    @movies_namespace.response(404, 'Crew member not found')
    @active_required
    def get(self, person_id: int):
        rows = (
            db.session.query(CrewMember, Movie)
            .join(Movie, Movie.id == CrewMember.movie_id)
            .filter(CrewMember.person_id == person_id)
            .all()
        )
        if not rows:
            api.abort(404, 'Crew member not found')
            return
        name = rows[0][0].name
        credits = [
            {'movie_id': m.id, 'movie_title': m.title, 'department': cr.department, 'job': cr.job}
            for cr, m in rows
        ]
        return {'person_id': person_id, 'name': name, 'credits': credits}, 200


search_movie_result_model = movies_namespace.model('MovieSearchResult', {
    'id': fields.Integer(required=True),
    'title': fields.String,
})


search_response_model = movies_namespace.model('MovieSearchResponse', {
    'results': fields.List(fields.Nested(search_movie_result_model)),
})


def _rapidfuzz_best_matches(query: str, choices: list[str], limit: int) -> list[str]:
    if not query or not choices:
        return []
    extracted = process.extract(
        query,
        choices,
        scorer=fuzz.partial_ratio,
        processor=lambda s: (s or '').lower(),
        limit=max(1, min(int(limit), 50)),
    )
    return [match for match, score, _ in extracted if score >= 60]


@movies_namespace.route('/search')
class MoviesSearch(Resource):
    @movies_namespace.doc(
        summary='Search movies',
        description='All active accounts. Search movies by title / cast name / crew name using RapidFuzz (case-insensitive, partial matching).',
    )
    @movies_namespace.expect(search_parser)
    @movies_namespace.marshal_with(search_response_model)
    @movies_namespace.response(200, 'Search completed', search_response_model)
    @movies_namespace.response(400, 'Missing search parameters')
    @movies_namespace.response(403, 'Account is not active or not found')
    @active_required
    def get(self):
        title_q = (request.args.get('title') or '').strip()
        cast_q = (request.args.get('cast') or '').strip()
        crew_q = (request.args.get('crew') or '').strip()
        limit = request.args.get('limit', 20, type=int)
        limit = max(1, min(limit, 50))

        if not (title_q or cast_q or crew_q):
            api.abort(400, 'Missing search parameters (title/cast/crew)')
            return

        movie_ids: set[int] = set()

        if title_q:
            titles = [t for (t,) in db.session.query(Movie.title).filter(Movie.title.isnot(None)).all()]
            matched_titles = _rapidfuzz_best_matches(title_q, titles, limit=limit)
            if matched_titles:
                for mid, in db.session.query(Movie.id).filter(Movie.title.in_(matched_titles)).all():
                    movie_ids.add(mid)

        if cast_q:
            cast_names = [n for (n,) in db.session.query(CastMember.name).distinct().all() if n]
            matched_names = _rapidfuzz_best_matches(cast_q, cast_names, limit=limit)
            if matched_names:
                for mid, in db.session.query(CastMember.movie_id).filter(CastMember.name.in_(matched_names)).distinct().all():
                    movie_ids.add(mid)

        if crew_q:
            crew_names = [n for (n,) in db.session.query(CrewMember.name).distinct().all() if n]
            matched_names = _rapidfuzz_best_matches(crew_q, crew_names, limit=limit)
            if matched_names:
                for mid, in db.session.query(CrewMember.movie_id).filter(CrewMember.name.in_(matched_names)).distinct().all():
                    movie_ids.add(mid)

        if not movie_ids:
            return {'results': []}, 200

        movies = (
            Movie.query
            .filter(Movie.id.in_(list(movie_ids)))
            .order_by(Movie.popularity.desc().nullslast(), Movie.id.asc())
            .limit(limit)
            .all()
        )

        return {'results': [{'id': m.id, 'title': m.title} for m in movies]}, 200
