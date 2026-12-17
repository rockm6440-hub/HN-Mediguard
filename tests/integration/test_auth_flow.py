import unittest
from app import create_app
from app.services.database import get_db
from werkzeug.security import generate_password_hash


class AuthFlowTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()
        csrf = self.client.get("/api/auth/csrf")
        self.csrf_headers = {
            "X-CSRF-Token": csrf.get_json()["csrf_token"]
        }

        with self.app.app_context():
            db = get_db()
            db.execute("""
                INSERT OR IGNORE INTO users
                (full_name, email, password_hash, role, account_status)
                VALUES (?, ?, ?, ?, ?)
            """, (
                "Integration Patient", "integration-patient@test.local",
                generate_password_hash("TestPassword123!"), "patient", "active"
            ))
            user = db.execute(
                "SELECT id FROM users WHERE email = ?",
                ("integration-patient@test.local",)
            ).fetchone()
            db.execute(
                "INSERT OR IGNORE INTO patient_profiles (user_id) VALUES (?)",
                (user["id"],)
            )
            db.commit()

    def test_patient_login(self):
        response = self.client.post("/api/auth/login", json={
            "email": "integration-patient@test.local",
            "password": "TestPassword123!"
        }, headers=self.csrf_headers)
        self.assertEqual(response.status_code, 200)

    def test_patient_cannot_access_admin(self):
        self.client.post("/api/auth/login", json={
            "email": "integration-patient@test.local",
            "password": "TestPassword123!"
        }, headers=self.csrf_headers)
        response = self.client.get("/api/admin/patients")
        self.assertEqual(response.status_code, 403)

    def test_unauthenticated_patient_route_denied(self):
        response = self.client.get("/api/patient/profile")
        self.assertEqual(response.status_code, 403)

    def test_login_requires_csrf_token(self):
        response = self.client.post("/api/auth/login", json={
            "email": "integration-patient@test.local",
            "password": "TestPassword123!"
        })
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
