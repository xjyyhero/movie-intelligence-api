import os
from pathlib import Path
from zoneinfo import ZoneInfo

from flask import Flask
from flask_jwt_extended import JWTManager
from flask_restx import Api
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv


load_dotenv()
app = Flask(__name__)

app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY", "dev-only-change-me-dev-only-change-me")
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///database.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db_uri = app.config["SQLALCHEMY_DATABASE_URI"]
if db_uri.startswith("sqlite:////"):
    Path(db_uri.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)

db = SQLAlchemy(app)

jwt = JWTManager(app)

SYDNEY_TZ = ZoneInfo("Australia/Sydney")

authorizations = {
        "Bearer": {
            "type": "apiKey", 
            "in": "header", 
            "name": "Authorization", 
            "description": "Enter the JWT token in the value field."}}

api = Api(
    app,
    version="1.0",
    title="Movie Intelligence API",
    description="A RESTful backend service for movie data ingestion, fuzzy search, private playlists, "
    "role-based access control, and API usage analytics. "
    "Obtain JWT via POST /api/auth/login then use Authorization: Bearer <token>.",
    doc="/",
    prefix="/api",
    authorizations=authorizations,
    security="Bearer",
)
