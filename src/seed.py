from werkzeug.security import check_password_hash, generate_password_hash

from src.models import User
from src.config import db
from sqlalchemy import select

def seed_default_users():
    if not db.session.scalar(select(User).where(User.username == 'admin')):
        db.session.add(User(username='admin', password_hash=generate_password_hash('admin'), role='admin', is_active=True))
    if not db.session.scalar(select(User).where(User.username == 'user')):
        db.session.add(User(username='user', password_hash=generate_password_hash('user'), role='user', is_active=True))
    db.session.commit()
    return True