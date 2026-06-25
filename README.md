# CineQuest

[中文](./README.zh-CN.md) | English

CineQuest v0.1 is a self-hosted movie intelligence prototype: a Flask API plus a React dashboard for CSV movie ingestion, fuzzy search, private playlists, role-based access control, and API usage analytics.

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

Backend: Python, Flask, Flask-RESTX, SQLAlchemy, SQLite, RapidFuzz, Matplotlib, Pytest.

Frontend: React, Vite, TypeScript, plain CSS.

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
├── frontend/
│   ├── src/
│   ├── package.json
│   └── vite.config.ts
├── run.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Quick Start

Create local config:

```bash
cp .env.example .env
```

Start the Flask API:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Open `http://localhost:5000/` to view the Swagger API documentation.

Start the React dashboard in another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173/` to use the Movie Intelligence Dashboard. Vite proxies `/api` requests to `http://127.0.0.1:5000`, so the Flask API must be running.

## Docker Compose

```bash
cp .env.example .env
docker compose up -d
```

- API docs: `http://127.0.0.1:5000/`
- Dashboard: `http://127.0.0.1:5173/`
- SQLite data: `./data/app.db`

Seeded development accounts:

- Admin: `admin` / `admin`
- User: `user` / `user`

The dashboard supports JWT login, movie search by title/cast/crew, movie details, private playlists, usage PNG/CSV analytics, and basic admin user/import workflows.

## Testing

```bash
python -m pytest -q
```

The API test suite covers authentication, authorization, movie import, fuzzy search, playlist management, and analytics export.

Frontend build:

```bash
cd frontend
npm install
npm run build
```

## Roadmap

- v0.1: project cleanup, env-based config, Docker Compose, tests, frontend build
- v0.2: local media directory scanning and `media_files`
- v0.3: metadata sync
- v0.4: watch history
- v0.5: recommendations
- v0.6: achievements
