# Movie Intelligence API

Movie Intelligence API is a RESTful backend service for movie data ingestion, fuzzy search, private user playlists, role-based access control, and API usage analytics.

## Features

- JWT authentication with seeded admin and user accounts
- Role-based access control for administrative endpoints
- CSV ingestion for movie and credits datasets
- Movie, cast, and crew lookup APIs
- Fuzzy search across titles, cast names, and crew names
- Private playlist management for authenticated users
- API usage logging with CSV and PNG analytics exports
- Swagger documentation via Flask-RESTX
- Automated API tests covering authentication, import, search, playlists, and reporting

## Tech Stack

Python, Flask, Flask-RESTX, SQLAlchemy, SQLite, Pandas, RapidFuzz, Matplotlib, Pytest.

## Project Structure

```text
movie-intelligence-api/
├── src/
│   ├── app.py
│   ├── auth.py
│   ├── config.py
│   ├── helper.py
│   ├── middleware.py
│   ├── models.py
│   ├── movies.py
│   ├── playlist.py
│   ├── seed.py
│   └── state.py
├── tests/
│   └── test_api.py
├── data/
│   ├── movies.csv
│   └── credits.csv
├── run.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Running Locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Open `http://localhost:5000/` to view the Swagger API documentation.

Seeded development accounts:

- Admin: `admin` / `admin`
- User: `user` / `user`

## Testing

```bash
python -m pytest -q
```

The API test suite covers authentication, authorization, movie import, fuzzy search, playlist management, and analytics export.
