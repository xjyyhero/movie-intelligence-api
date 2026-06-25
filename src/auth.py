from flask import request
from flask_jwt_extended import create_access_token, create_refresh_token
from flask_restx import Namespace, Resource, fields
from werkzeug.security import check_password_hash, generate_password_hash

from .models import User,db
from .config import api
from .helper import active_required

auth_namespace = Namespace('auth', description='Authentication related operations')

credentials_model = auth_namespace.model('Credentials', {
    'username': fields.String(required=True, description='The username of the user'),
    'password': fields.String(required=True, description='The password of the user')
})

login_response_model = auth_namespace.model('LoginResponse', {
    'access_token': fields.String(required=True, description='The access token for the user'),
    'refresh_token': fields.String(required=True, description='The refresh token for the user')
})

@auth_namespace.route('/login')
class Login(Resource):
    @auth_namespace.doc(summary='Login a user', description='Login a user and return an access token and refresh token')
    @auth_namespace.expect(credentials_model)
    @auth_namespace.marshal_with(login_response_model)
    @auth_namespace.response(200, 'Login successful', login_response_model)
    @auth_namespace.response(400, 'Missing username or password')
    @auth_namespace.response(401, 'Invalid credentials')
    @auth_namespace.response(403, 'Account is not active')
    def post(self):
        data = request.json
        username = data.get('username')
        password = data.get('password')
        if not username or not password:
            api.abort(400, 'Missing username or password')
            return
        user = User.query.filter_by(username=username).first()
        if not user:
            api.abort(401, 'Invalid credentials')
            return
        # Support both Werkzeug hashes (method$salt$hash) and passlib hashes (e.g. $pbkdf2-sha256$...).
        try:
            ok = check_password_hash(user.password_hash, password)
        except ValueError:
            from passlib.hash import pbkdf2_sha256

            ok = pbkdf2_sha256.verify(password, user.password_hash)
        if not ok:
            api.abort(401, 'Invalid credentials')
            return
        if not user.is_active:
            api.abort(403, 'Account is not active')
            return
        access_token = create_access_token(identity=str(user.id), additional_claims={'role': user.role})
        refresh_token = create_refresh_token(identity=str(user.id), additional_claims={'role': user.role})
        return {'access_token': access_token, 'refresh_token': refresh_token}, 200

user_response = auth_namespace.model('UserResponse', {
    'id': fields.Integer(required=True, description='The id of the user'),
    'username': fields.String(required=True, description='The username of the user'),
    'role': fields.String(required=True, description='The role of the user'),
    'is_active': fields.Boolean(required=True, description='Whether the user is active'),
    'created_at': fields.DateTime(required=True, description='The creation date of the user'),
})

user_list_response = auth_namespace.model('UserListResponse', {
    'users': fields.List(fields.Nested(user_response)),
    'total': fields.Integer(required=True, description='The total number of users'),
    'page': fields.Integer(required=True, description='The current page number'),
    'page_size': fields.Integer(required=True, description='The number of users per page'),
    'total_pages': fields.Integer(required=True, description='The total number of pages')
})

patch_user_model = auth_namespace.model('PatchUser', {
    'username': fields.String(required=False, description='The username of the user'),
    'password': fields.String(required=False, description='The password of the user'),
    'role': fields.String(required=False, description='The role of the user'),
    'is_active': fields.Boolean(required=False, description='Whether the user is active'),
})

@auth_namespace.route('/users')
class Users(Resource):
    @auth_namespace.doc(summary='Get a list of users', description='Signed-in users can list all local accounts.')
    @auth_namespace.param('page','page number (default: 1)',type = int)
    @auth_namespace.param('page_size','number of users per page (default: 10)',type = int)
    @auth_namespace.marshal_with(user_list_response)
    @auth_namespace.response(200, 'Users found', user_list_response)
    @auth_namespace.response(401, 'Missing or invalid JWT token')
    @auth_namespace.response(403, 'Account is not active or not found')
    @active_required
    def get(self):
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('page_size', 10, type=int)
        pagination = db.paginate(db.select(User), page=page, per_page=per_page,error_out=False)
        return {
            'users': pagination.items,
            'total': pagination.total,
            'page': pagination.page,
            'page_size': pagination.per_page,
            'total_pages': pagination.pages
        }

    @auth_namespace.doc(summary='Create a user', description='Signed-in users can create local accounts.')
    @auth_namespace.expect(credentials_model)
    @auth_namespace.marshal_with(user_response)
    @auth_namespace.response(201, 'User created', user_response)
    @auth_namespace.response(400, 'Missing username or password')
    @auth_namespace.response(409, 'User already exists')
    @auth_namespace.response(403, 'Account is not active or not found')
    @active_required
    def post(self):
        data = request.json or {}
        username = (data.get('username') or '').strip()
        password = data.get('password')
        if not username or not password:
            api.abort(400, 'Missing username or password')
            return
        if username.lower() == 'admin':
            api.abort(403, 'Username is reserved')
            return
        if User.query.filter_by(username=username).first():
            api.abort(409, 'User already exists')
            return
        user = User(username=username, password_hash=generate_password_hash(password), role='user', is_active=True)
        db.session.add(user)
        db.session.commit()
        return user, 201


@auth_namespace.route('/users/<int:user_id>')
class UserById(Resource):
    @auth_namespace.doc(summary='Get a user', description='Signed-in users can get any local account by id.')
    @auth_namespace.marshal_with(user_response)
    @auth_namespace.response(200, 'User found', user_response)
    @auth_namespace.response(403, 'Account is not active or not found')
    @auth_namespace.response(404, 'User not found')
    @active_required
    def get(self, user_id):
        user = db.session.get(User, user_id)
        if not user:
            api.abort(404, 'User not found')
            return
        return user, 200

    @auth_namespace.doc(summary='Update a user', description='Signed-in users can update local accounts.')
    @auth_namespace.expect(patch_user_model)
    @auth_namespace.marshal_with(user_response)
    @auth_namespace.response(200, 'User updated', user_response)
    @auth_namespace.response(400, 'Invalid request body')
    @auth_namespace.response(403, 'Account is not active or not found')
    @auth_namespace.response(404, 'User not found')
    @active_required
    def patch(self, user_id):
        data = request.json or {}
        user = db.session.get(User, user_id)
        if not user:
            api.abort(404, 'User not found')
            return
        if user.username == 'admin' and any(k in data for k in ('username', 'role', 'is_active')):
            api.abort(403, 'Admin account cannot be modified')
            return

        if 'username' in data:
            username = (data.get('username') or '').strip()
            if not username:
                api.abort(400, 'Invalid request body')
                return
            if username.lower() == 'admin':
                api.abort(403, 'Username is reserved')
                return
            existing = User.query.filter_by(username=username).first()
            if existing and existing.id != user_id:
                api.abort(409, 'User already exists')
                return
            user.username = username

        if 'password' in data:
            password = data.get('password')
            if not password:
                api.abort(400, 'Invalid request body')
                return
            user.password_hash = generate_password_hash(password)

        if 'role' in data:
            role = data.get('role')
            if not role:
                api.abort(400, 'Invalid request body')
                return
            if str(role).lower() == 'admin':
                api.abort(403, 'Admin role is reserved')
                return
            user.role = role

        if 'is_active' in data:
            user.is_active = bool(data.get('is_active'))

        db.session.commit()
        return user, 200

    @auth_namespace.doc(summary='Delete a user', description='Signed-in users can delete local accounts.')
    @auth_namespace.response(204, 'User deleted')
    @auth_namespace.response(403, 'Account is not active or not found')
    @auth_namespace.response(404, 'User not found')
    @active_required
    def delete(self, user_id):
        user = db.session.get(User, user_id)
        if not user:
            api.abort(404, 'User not found')
            return
        if user.username == 'admin':
            api.abort(403, 'Admin account cannot be deleted')
            return
        db.session.delete(user)
        db.session.commit()
        return '', 204
