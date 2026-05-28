import json
from functools import wraps

from flask import request, jsonify
from flask_jwt_extended import get_jwt_identity, get_jwt,jwt_required
from src.config import api,db
from src.models import User,ApiUsage



def parse_request_body(value):
    if not value:
        return []
    try:
        return json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return []

def get_current_user_from_jwt():
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id)
    except (TypeError, ValueError):
        return None
    user = db.session.get(User, user_id)
    if user and user.is_active:
        return user
    return None

def admin_required(func):
    @wraps(func)
    @jwt_required()
    def wrapper(*args, **kwargs):
        current_user = get_current_user_from_jwt()
        if not current_user:
            api.abort(403, 'Account is not active or not found')
            return
        if current_user.role != 'admin':
            api.abort(403, 'Admin access required')
            return
        return func(*args, **kwargs)
    return wrapper


def active_required(func):
    @wraps(func)
    @jwt_required()
    def wrapper(*args, **kwargs):
        current_user = get_current_user_from_jwt()
        if not current_user:
            api.abort(403, 'Account is not active or not found')
            return
        return func(*args, **kwargs)
    return wrapper

def build_usage_query(user_id, start_date, end_date):
    query = ApiUsage.query
    if user_id:
        query = query.filter(ApiUsage.user_id == user_id)
    if start_date:
        query = query.filter(ApiUsage.created_at >= start_date)
    if end_date:
        query = query.filter(ApiUsage.created_at <= end_date)
    return query