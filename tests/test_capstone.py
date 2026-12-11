import os
import secrets
import unittest

from app import create_app
from app.extensions import db
from app.models import User


class CapstoneTests(unittest.TestCase):

    def setUp(self):
        os.environ["DATABASE_URL"] = "sqlite:///:memory:"
        os.environ["SECRET_KEY"] = secrets.token_hex(32)
        os.environ["JWT_SECRET_KEY"] = secrets.token_hex(32)

        self.app = create_app("testing")
        self.app.config["TESTING"] = True
        self.context = self.app.app_context()
        self.context.push()

        db.create_all()
        self.client = self.app.test_client()

        self.alice = self.register_and_login("alice")
        self.bob = self.register_and_login("bob")

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()

    def register_and_login(self, username):
        password = secrets.token_hex(16)

        response = self.client.post("/register", json={
            "username": username,
            "email": username + "@example.test",
            "password": password
        })

        self.assertEqual(response.status_code, 201)

        response = self.client.post("/login", json={
            "username": username,
            "password": password
        })

        self.assertEqual(response.status_code, 200)

        return {
            "Authorization": "Bearer " +
            response.get_json()["access_token"]
        }

    def create_case(self):
        response = self.client.post(
            "/cases",
            headers=self.alice,
            json={
                "title": "Capstone test",
                "description": "Temporary test record"
            }
        )
        self.assertEqual(response.status_code, 201)
        return response.get_json()["id"]

    def test_health(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json()["database"], "connected"
        )

    def test_missing_authentication(self):
        response = self.client.get("/cases")
        self.assertEqual(response.status_code, 401)

    def test_invalid_registration(self):
        response = self.client.post("/register", json={})
        self.assertEqual(response.status_code, 400)

    def test_full_crud(self):
        case_id = self.create_case()
        path = f"/cases/{case_id}"

        response = self.client.get(path, headers=self.alice)
        self.assertEqual(response.status_code, 200)

        response = self.client.patch(
            path,
            headers=self.alice,
            json={"status": "closed"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "closed")

        response = self.client.delete(path, headers=self.alice)
        self.assertEqual(response.status_code, 204)

        response = self.client.get(path, headers=self.alice)
        self.assertEqual(response.status_code, 404)

    def test_ownership_isolation(self):
        case_id = self.create_case()
        path = f"/cases/{case_id}"

        for method in ("GET", "PATCH", "DELETE"):
            response = self.client.open(
                path,
                method=method,
                headers=self.bob,
                json={"title": "Test"}
            )

            self.assertEqual(response.status_code, 404)
            self.assertEqual(
                response.get_json()["code"], "not_found"
            )

        response = self.client.get(path, headers=self.alice)
        self.assertEqual(
            response.get_json()["title"], "Capstone test"
        )

    def test_pagination(self):
        self.create_case()
        self.create_case()

        response = self.client.get(
            "/cases?page=1&per_page=1",
            headers=self.alice
        )

        data = response.get_json()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(data["data"]), 1)
        self.assertEqual(data["total"], 2)
        self.assertEqual(data["pages"], 2)

    def test_invalid_pagination(self):
        response = self.client.get(
            "/cases?per_page=100",
            headers=self.alice
        )
        self.assertEqual(response.status_code, 400)

    def test_profile_update(self):
        response = self.client.patch(
            "/users/me",
            headers=self.alice,
            json={"username": "alice_updated"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json()["username"], "alice_updated"
        )

    def test_admin_permissions(self):
        response = self.client.get("/admin/stats")
        self.assertEqual(response.status_code, 401)

        response = self.client.get(
            "/admin/stats",
            headers=self.alice
        )
        self.assertEqual(response.status_code, 403)

        user = db.session.execute(
            db.select(User).where(User.username == "alice")
        ).scalar_one()

        user.role = "admin"
        db.session.commit()

        response = self.client.get(
            "/admin/stats",
            headers=self.alice
        )
        self.assertEqual(response.status_code, 200)


if __name__ == "__main__":
    unittest.main()
