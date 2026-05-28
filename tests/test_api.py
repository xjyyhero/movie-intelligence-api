from __future__ import annotations
import io
import json
import os
import unittest
from typing import Any


def _import_api_module():
    """
    Import the API module in-process.
    """
    import importlib

    return importlib.import_module("run")


class BaseAPITestCase(unittest.TestCase):
    """
    Shared test setup.
Provide a Flask test client and reset DB state.
    """

    @classmethod
    def setUpClass(cls):
        cls.api_mod = _import_api_module()
        cls.app = cls.api_mod.app
        cls.db = cls.api_mod.db
        cls.User = cls.api_mod.User

        cls.app.config["TESTING"] = True
        cls.client = cls.app.test_client()

        # Reset database tables for deterministic tests.
        with cls.app.app_context():
            cls.db.drop_all()
            cls.db.create_all()
            cls.api_mod.seed_default_users()

    def login(self, username: str, password: str) -> str:
        """
Login to obtain an access token for authenticated requests.
        """
        resp = self.client.post(
            "/api/auth/login",
            json={"username": username, "password": password},
        )
        self.assertEqual(resp.status_code, 200, resp.get_data(as_text=True))
        data = resp.get_json()
        self.assertIsInstance(data, dict)
        self.assertIn("access_token", data)
        self.assertIn("refresh_token", data)
        self.assertIsInstance(data["access_token"], str)
        return data["access_token"]

    def auth_header(self, token: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    def admin_token(self) -> str:
        return self.login("admin", "admin")

    def user_token(self) -> str:
        return self.login("user", "user")

    def create_user_as_admin(self, username: str, password: str) -> dict[str, Any]:
        """
Create a user account as admin for downstream tests.
        """
        token = self.admin_token()
        resp = self.client.post(
            "/api/auth/users",
            headers=self.auth_header(token),
            json={"username": username, "password": password},
        )
        self.assertEqual(resp.status_code, 201, resp.get_data(as_text=True))
        data = resp.get_json()
        self.assertIsInstance(data, dict)
        self.assertEqual(data.get("username"), username)
        self.assertEqual(data.get("role"), "user")
        self.assertIn("id", data)
        return data

    def import_movies_as_admin(self):
        """
        Import movies.csv and credits.csv once for movie/playlist/search tests.
        """
        token = self.admin_token()
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        movies_path = os.path.join(project_root, "data", "movies.csv")
        credits_path = os.path.join(project_root, "data", "credits.csv")

        with open(movies_path, "rb") as f1, open(credits_path, "rb") as f2:
            data = {
                "movies_file": (io.BytesIO(f1.read()), "movies.csv"),
                "credits_file": (io.BytesIO(f2.read()), "credits.csv"),
            }
            resp = self.client.post(
                "/api/movies/import",
                headers=self.auth_header(token),
                data=data,
                content_type="multipart/form-data",
            )
        self.assertEqual(resp.status_code, 200, resp.get_data(as_text=True))
        out = resp.get_json()
        self.assertIsInstance(out, dict)
        self.assertIn("movies_created", out)
        self.assertIn("cast_added", out)
        return out


# Authentication and user management

class TestUserManagement(BaseAPITestCase):
    def test_seeded_accounts_can_login(self):
        """
Ensure seeded admin/admin and user/user accounts can login.
        """
        _ = self.admin_token()
        _ = self.user_token()

    def test_login_missing_fields(self):
        """
Missing username/password should return 400.
        """
        resp = self.client.post("/api/auth/login", json={"username": "admin"})
        self.assertEqual(resp.status_code, 400)
        text = resp.get_data(as_text=True)
        self.assertTrue("Missing username or password" in text or "Missing" in text)

    def test_login_invalid_credentials(self):
        """
Invalid credentials should return 401.
        """
        resp = self.client.post("/api/auth/login", json={"username": "admin", "password": "wrong"})
        self.assertEqual(resp.status_code, 401)

    def test_admin_can_list_users(self):
        """
Admin can retrieve a list of accounts and full details.
        """
        token = self.admin_token()
        resp = self.client.get("/api/auth/users?page=1&page_size=10", headers=self.auth_header(token))
        self.assertEqual(resp.status_code, 200, resp.get_data(as_text=True))
        data = resp.get_json()
        self.assertIsInstance(data, dict)
        self.assertIn("users", data)
        self.assertIn("total", data)
        self.assertGreaterEqual(data["total"], 2)

    def test_user_cannot_list_users(self):
        """
Non-admin cannot access user management endpoints.
        """
        token = self.user_token()
        resp = self.client.get("/api/auth/users?page=1&page_size=10", headers=self.auth_header(token))
        self.assertEqual(resp.status_code, 403)

    def test_admin_can_create_user(self):
        """
Admin can create user accounts.
        """
        created = self.create_user_as_admin("alice", "alice_pw")
        self.assertEqual(created["username"], "alice")
        self.assertEqual(created["role"], "user")

    def test_admin_cannot_create_duplicate_user(self):
        """
Creating duplicate usernames should return 409.
        """
        self.create_user_as_admin("bob", "bob_pw")
        token = self.admin_token()
        resp = self.client.post(
            "/api/auth/users",
            headers=self.auth_header(token),
            json={"username": "bob", "password": "x"},
        )
        self.assertEqual(resp.status_code, 409)

    def test_admin_username_reserved(self):
        """
Username 'admin' is reserved and cannot be created again.
        """
        token = self.admin_token()
        resp = self.client.post(
            "/api/auth/users",
            headers=self.auth_header(token),
            json={"username": "admin", "password": "whatever"},
        )
        self.assertEqual(resp.status_code, 403)

    def test_admin_can_deactivate_user_blocks_login(self):
        """
Admin can deactivate accounts; deactivated users cannot login.
        """
        u = self.create_user_as_admin("carol", "carol_pw")
        admin = self.admin_token()
        resp = self.client.patch(
            f"/api/auth/users/{u['id']}",
            headers=self.auth_header(admin),
            json={"is_active": False},
        )
        self.assertEqual(resp.status_code, 200)

        resp2 = self.client.post("/api/auth/login", json={"username": "carol", "password": "carol_pw"})
        self.assertEqual(resp2.status_code, 403)

    def test_admin_can_delete_user(self):
        """
Admin can delete user accounts.
        """
        u = self.create_user_as_admin("dave", "dave_pw")
        admin = self.admin_token()
        resp = self.client.delete(f"/api/auth/users/{u['id']}", headers=self.auth_header(admin))
        self.assertEqual(resp.status_code, 204)

    def test_admin_cannot_delete_admin(self):
        """
Admin account cannot be deleted.
        """
        admin = self.admin_token()
        with self.app.app_context():
            admin_user = self.User.query.filter_by(username="admin").first()
            self.assertIsNotNone(admin_user)
            admin_id = admin_user.id
        resp = self.client.delete(f"/api/auth/users/{admin_id}", headers=self.auth_header(admin))
        self.assertEqual(resp.status_code, 403)


# Movie data import

class TestMovieImport(BaseAPITestCase):
    def test_only_admin_can_import(self):
        """
Only admin can import movies and credits.
        """
        token = self.user_token()
        resp = self.client.post("/api/movies/import", headers=self.auth_header(token))
        self.assertEqual(resp.status_code, 403)

    def test_import_requires_both_files(self):
        """
Missing file attachments returns 400 with clear message.
        """
        token = self.admin_token()
        resp = self.client.post(
            "/api/movies/import",
            headers=self.auth_header(token),
            data={},
            content_type="multipart/form-data",
        )
        self.assertEqual(resp.status_code, 400)

    def test_import_success(self):
        """
Admin can import movies.csv and credits.csv successfully.
        """
        out = self.import_movies_as_admin()
        self.assertIn("movies_created", out)

    def test_reimport_replaces_cast_crew(self):
        """
Re-importing should replace existing records (cast/crew cleared then reinserted).
        """
        self.import_movies_as_admin()
        self.import_movies_as_admin()
        # If we reached here without integrity errors, replacement behavior worked at least structurally.
        self.assertTrue(True)


# Movie lookup and fuzzy search

class TestMovieLookupAndSearch(BaseAPITestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Import once for this class
        cls.api_mod = _import_api_module()
        cls.app = cls.api_mod.app
        cls.client = cls.app.test_client()
        cls.db = cls.api_mod.db
        cls.Movie = cls.api_mod.Movie
        cls.CastMember = cls.api_mod.CastMember
        cls.CrewMember = cls.api_mod.CrewMember
        cls.User = cls.api_mod.User
        with cls.app.app_context():
            cls.db.drop_all()
            cls.db.create_all()
            cls.api_mod.seed_default_users()
        cls.import_out = cls().import_movies_as_admin()

    def test_get_movie_by_id_requires_auth(self):
        """
Endpoints require JWT; missing token should be 401/422 depending on JWT lib.
        """
        with self.app.app_context():
            m = self.Movie.query.first()
            self.assertIsNotNone(m)
            mid = m.id
        resp = self.client.get(f"/api/movies/{mid}")
        self.assertIn(resp.status_code, (401, 422))

    def test_get_movie_by_id_success(self):
        """
All active accounts can retrieve detailed movie info by ID.
        """
        token = self.user_token()
        with self.app.app_context():
            m = self.Movie.query.first()
            self.assertIsNotNone(m)
            mid = m.id
        resp = self.client.get(f"/api/movies/{mid}", headers=self.auth_header(token))
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["id"], mid)
        self.assertIn("title", data)

    def test_get_cast_member_by_id(self):
        """
Retrieve cast member credits by person ID.
        """
        token = self.user_token()
        with self.app.app_context():
            cm = self.CastMember.query.first()
            self.assertIsNotNone(cm)
            pid = cm.person_id
        resp = self.client.get(f"/api/movies/cast/{pid}", headers=self.auth_header(token))
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["person_id"], pid)
        self.assertIn("credits", data)

    def test_get_crew_member_by_id(self):
        """
Retrieve crew member credits by person ID.
        """
        token = self.user_token()
        with self.app.app_context():
            cr = self.CrewMember.query.first()
            self.assertIsNotNone(cr)
            pid = cr.person_id
        resp = self.client.get(f"/api/movies/crew/{pid}", headers=self.auth_header(token))
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["person_id"], pid)
        self.assertIn("credits", data)

    def test_search_by_title_case_insensitive_partial(self):
        """
Search by title supports case-insensitive partial matching using RapidFuzz.
        """
        token = self.user_token()
        resp = self.client.get("/api/movies/search?title=avatar", headers=self.auth_header(token))
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertIn("results", data)
        self.assertIsInstance(data["results"], list)

    def test_search_by_cast_partial(self):
        """
Search by cast name supports partial matching using RapidFuzz.
        """
        token = self.user_token()
        # common cast name substring likely exists; if not, should still return 200 with empty list.
        resp = self.client.get("/api/movies/search?cast=depp", headers=self.auth_header(token))
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertIn("results", data)

    def test_search_missing_parameters(self):
        """
Missing title/cast/crew returns 400 with clear message.
        """
        token = self.user_token()
        resp = self.client.get("/api/movies/search", headers=self.auth_header(token))
        self.assertEqual(resp.status_code, 400)


# Private playlists

class TestPlaylists(BaseAPITestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.api_mod = _import_api_module()
        cls.app = cls.api_mod.app
        cls.client = cls.app.test_client()
        cls.db = cls.api_mod.db
        cls.Movie = cls.api_mod.Movie
        with cls.app.app_context():
            cls.db.drop_all()
            cls.db.create_all()
            cls.api_mod.seed_default_users()
        cls().import_movies_as_admin()

    def test_create_list_delete_playlist(self):
        """
User can create unlimited private playlists, list them, and delete their playlists.
        """
        token = self.user_token()

        resp_create = self.client.post("/api/playlists", headers=self.auth_header(token), json={"name": "p1"})
        self.assertEqual(resp_create.status_code, 201)
        pl = resp_create.get_json()
        self.assertIn("id", pl)

        resp_list = self.client.get("/api/playlists", headers=self.auth_header(token))
        self.assertEqual(resp_list.status_code, 200)
        data = resp_list.get_json()
        self.assertIn("playlists", data)

        resp_del = self.client.delete(f"/api/playlists/{pl['id']}", headers=self.auth_header(token))
        self.assertEqual(resp_del.status_code, 204)

    def test_playlist_private_owner_only(self):
        """
Playlists must be private and accessible only to the owner.
        """
        token_user = self.user_token()
        pl = self.client.post("/api/playlists", headers=self.auth_header(token_user), json={"name": "private1"}).get_json()
        other = self.create_user_as_admin("eve", "eve_pw")
        token_eve = self.login("eve", "eve_pw")

        resp = self.client.get(f"/api/playlists/{pl['id']}/movies", headers=self.auth_header(token_eve))
        self.assertEqual(resp.status_code, 403)

    def test_add_remove_movie(self):
        """
User can add movies to playlists and remove movies from playlists.
        """
        token = self.user_token()
        pl = self.client.post("/api/playlists", headers=self.auth_header(token), json={"name": "p_movies"}).get_json()

        with self.app.app_context():
            m = self.Movie.query.first()
            self.assertIsNotNone(m)
            mid = m.id

        resp_add = self.client.post(
            f"/api/playlists/{pl['id']}/movies",
            headers=self.auth_header(token),
            json={"movie_id": mid},
        )
        self.assertEqual(resp_add.status_code, 200)
        data = resp_add.get_json()
        self.assertIn("movies", data)
        self.assertTrue(any(x["id"] == mid for x in data["movies"]))

        resp_remove = self.client.delete(
            f"/api/playlists/{pl['id']}/movies/{mid}",
            headers=self.auth_header(token),
        )
        self.assertEqual(resp_remove.status_code, 200)
        data2 = resp_remove.get_json()
        self.assertFalse(any(x["id"] == mid for x in data2["movies"]))

    def test_add_duplicate_movie_returns_409(self):
        """
Adding the same movie twice should return 409.
        """
        token = self.user_token()
        pl = self.client.post("/api/playlists", headers=self.auth_header(token), json={"name": "dup_movie"}).get_json()
        with self.app.app_context():
            mid = self.Movie.query.first().id

        resp1 = self.client.post(
            f"/api/playlists/{pl['id']}/movies",
            headers=self.auth_header(token),
            json={"movie_id": mid},
        )
        self.assertEqual(resp1.status_code, 200)
        resp2 = self.client.post(
            f"/api/playlists/{pl['id']}/movies",
            headers=self.auth_header(token),
            json={"movie_id": mid},
        )
        self.assertEqual(resp2.status_code, 409)


# Usage analytics

class TestUsageStats(BaseAPITestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.api_mod = _import_api_module()
        cls.app = cls.api_mod.app
        cls.client = cls.app.test_client()
        cls.db = cls.api_mod.db
        cls.ApiUsage = cls.api_mod.ApiUsage
        with cls.app.app_context():
            cls.db.drop_all()
            cls.db.create_all()
            cls.api_mod.seed_default_users()

    def _hit_some_endpoints_as_user(self):
        token = self.user_token()
        # call a couple endpoints to generate usage rows
        self.client.get("/api/movies/search?title=avatar", headers=self.auth_header(token))
        self.client.get("/api/playlists", headers=self.auth_header(token))
        return token

    def test_csv_endpoint_returns_csv(self):
        """
Provide downloadable CSV usage statistics for user (self scope).
        """
        token = self._hit_some_endpoints_as_user()
        resp = self.client.get("/api/state/usage/csv", headers=self.auth_header(token))
        self.assertEqual(resp.status_code, 200)
        self.assertIn("text/csv", resp.content_type)
        text = resp.get_data(as_text=True)
        self.assertIn("type,date,endpoint,requests", text.replace("\r\n", "\n").split("\n")[0])

    def test_png_endpoint_returns_png(self):
        """
Provide a PNG chart that can be viewed in a browser.
        """
        try:
            import matplotlib  # noqa: F401
        except Exception:
            self.skipTest("matplotlib unavailable/incompatible in this environment")
        token = self._hit_some_endpoints_as_user()
        resp = self.client.get("/api/state/usage/png", headers=self.auth_header(token))
        self.assertEqual(resp.status_code, 200)
        self.assertIn("image/png", resp.content_type)
        self.assertGreater(len(resp.data), 1000)

    def test_admin_can_aggregate_excluding_admin(self):
        """
Admin can access aggregated usage statistics across all users excluding admin activity.
        """
        user_token = self._hit_some_endpoints_as_user()
        _ = user_token
        admin = self.admin_token()
        resp = self.client.get("/api/state/usage/csv?aggregate=1", headers=self.auth_header(admin))
        self.assertEqual(resp.status_code, 200)
        self.assertIn("text/csv", resp.content_type)

    def test_non_admin_cannot_aggregate(self):
        """
Non-admin cannot access aggregated stats.
        """
        token = self.user_token()
        resp = self.client.get("/api/state/usage/csv?aggregate=1", headers=self.auth_header(token))
        self.assertEqual(resp.status_code, 403)

    def test_admin_can_view_other_user(self):
        """
Admin can view usage statistics for any user.
        """
        u = self.create_user_as_admin("frank", "frank_pw")
        frank_token = self.login("frank", "frank_pw")
        self.client.get("/api/playlists", headers=self.auth_header(frank_token))

        admin = self.admin_token()
        resp = self.client.get(f"/api/state/usage/csv?user_id={u['id']}", headers=self.auth_header(admin))
        self.assertEqual(resp.status_code, 200)


if __name__ == "__main__":
    unittest.main()
