
import unittest

from app import create_app
from app.services.database import get_db
from werkzeug.security import generate_password_hash


class AdminFlowTests(unittest.TestCase):

    def setUp(self):
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

        with self.app.app_context():
            db = get_db()

            # Create an active test administrator.
            db.execute("""
                INSERT OR IGNORE INTO users
                (full_name, email, password_hash, role, account_status)
                VALUES (?, ?, ?, 'admin', 'active')
            """, (
                "Test Admin",
                "admin-flow@test.local",
                generate_password_hash("AdminTest123!")
            ))

            # Create a pending doctor.
            db.execute("""
                INSERT OR IGNORE INTO users
                (full_name, email, password_hash, role, account_status)
                VALUES (?, ?, ?, 'doctor', 'pending')
            """, (
                "Test Doctor",
                "doctor-flow@test.local",
                generate_password_hash("DoctorTest123!")
            ))

            # Create a pending patient.
            db.execute("""
                INSERT OR IGNORE INTO users
                (full_name, email, password_hash, role, account_status)
                VALUES (?, ?, ?, 'patient', 'pending')
            """, (
                "Test Patient",
                "patient-flow@test.local",
                generate_password_hash("PatientTest123!")
            ))

            self.admin_id = db.execute(
                "SELECT id FROM users WHERE email = ?",
                ("admin-flow@test.local",)
            ).fetchone()["id"]

            self.doctor_id = db.execute(
                "SELECT id FROM users WHERE email = ?",
                ("doctor-flow@test.local",)
            ).fetchone()["id"]

            self.patient_id = db.execute(
                "SELECT id FROM users WHERE email = ?",
                ("patient-flow@test.local",)
            ).fetchone()["id"]

            db.execute("""
                UPDATE users SET account_status = 'active'
                WHERE id = ?
            """, (self.admin_id,))

            db.execute("""
                UPDATE users SET account_status = 'pending'
                WHERE id IN (?, ?)
            """, (self.doctor_id, self.patient_id))

            db.execute("""
                INSERT OR IGNORE INTO doctor_profiles
                (user_id, specialization, license_number, approval_status)
                VALUES (?, 'General Medicine', 'TEST-LIC-001', 'pending')
            """, (self.doctor_id,))

            db.execute("""
                UPDATE doctor_profiles
                SET approval_status = 'pending'
                WHERE user_id = ?
            """, (self.doctor_id,))

            db.execute("""
                INSERT OR IGNORE INTO patient_profiles (user_id)
                VALUES (?)
            """, (self.patient_id,))

            db.execute("""
                DELETE FROM doctor_patient_assignments
                WHERE doctor_id = ? AND patient_id = ?
            """, (self.doctor_id, self.patient_id))

            db.commit()

        with self.client.session_transaction() as session:
            session["user_id"] = self.admin_id
            session["role"] = "admin"
            session["_csrf_token"] = "test-csrf-token"

        self.csrf_headers = {"X-CSRF-Token": "test-csrf-token"}

    def test_pending_doctors_list(self):
        response = self.client.get("/api/admin/doctors/pending")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(any(
            doctor["id"] == self.doctor_id
            for doctor in response.get_json()
        ))

    def test_pending_patients_list(self):
        response = self.client.get("/api/admin/patients/pending")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(any(
            patient["id"] == self.patient_id
            for patient in response.get_json()
        ))

    def test_approve_doctor(self):
        response = self.client.post(
            f"/api/admin/doctors/{self.doctor_id}/decision",
            json={"decision": "approved"},
            headers=self.csrf_headers
        )
        self.assertEqual(response.status_code, 200)

        with self.app.app_context():
            db = get_db()
            user = db.execute(
                "SELECT account_status FROM users WHERE id = ?",
                (self.doctor_id,)
            ).fetchone()
            profile = db.execute(
                "SELECT approval_status FROM doctor_profiles WHERE user_id = ?",
                (self.doctor_id,)
            ).fetchone()

            self.assertEqual(user["account_status"], "active")
            self.assertEqual(profile["approval_status"], "approved")

    def test_reject_patient(self):
        response = self.client.post(
            f"/api/admin/patients/{self.patient_id}/decision",
            json={"decision": "rejected"},
            headers=self.csrf_headers
        )
        self.assertEqual(response.status_code, 200)

        with self.app.app_context():
            user = get_db().execute(
                "SELECT account_status FROM users WHERE id = ?",
                (self.patient_id,)
            ).fetchone()
            self.assertEqual(user["account_status"], "suspended")

    def test_invalid_decision_rejected(self):
        response = self.client.post(
            f"/api/admin/patients/{self.patient_id}/decision",
            json={"decision": "maybe"},
            headers=self.csrf_headers
        )
        self.assertEqual(response.status_code, 400)

    def test_assignment_requires_approved_doctor_and_active_patient(self):
        response = self.client.post(
            "/api/admin/assignments",
            json={
                "doctor_id": self.doctor_id,
                "patient_id": self.patient_id
            },
            headers=self.csrf_headers
        )
        self.assertEqual(response.status_code, 400)

    def test_assign_approved_doctor_to_active_patient(self):
        with self.app.app_context():
            db = get_db()
            db.execute("""
                UPDATE users SET account_status = 'active'
                WHERE id IN (?, ?)
            """, (self.doctor_id, self.patient_id))
            db.execute("""
                UPDATE doctor_profiles SET approval_status = 'approved'
                WHERE user_id = ?
            """, (self.doctor_id,))
            db.commit()

        response = self.client.post(
            "/api/admin/assignments",
            json={
                "doctor_id": self.doctor_id,
                "patient_id": self.patient_id
            },
            headers=self.csrf_headers
        )
        self.assertEqual(response.status_code, 201)

    def test_suspended_admin_cannot_access_admin_routes(self):
        with self.app.app_context():
            db = get_db()
            db.execute("""
                UPDATE users SET account_status = 'suspended'
                WHERE id = ?
            """, (self.admin_id,))
            db.commit()

        response = self.client.get("/api/admin/patients")
        self.assertEqual(response.status_code, 403)

    def test_non_admin_cannot_access_admin_routes(self):
        with self.client.session_transaction() as session:
            session["user_id"] = self.patient_id
            session["role"] = "patient"

        response = self.client.get("/api/admin/patients")
        self.assertEqual(response.status_code, 403)

    def test_admin_status_and_system_monitoring(self):
        response = self.client.post(
            f"/api/admin/users/{self.patient_id}/status",
            json={"status": "suspended"},
            headers=self.csrf_headers
        )
        self.assertEqual(response.status_code, 200)

        status = self.client.get("/api/admin/system-status")
        self.assertEqual(status.status_code, 200)
        self.assertIn("audit_events", status.get_json())

        logs = self.client.get("/api/admin/audit-logs")
        self.assertEqual(logs.status_code, 200)
        self.assertTrue(logs.get_json())

    def test_admin_action_requires_csrf_token(self):
        with self.client.session_transaction() as session:
            session.clear()
            session["user_id"] = self.admin_id
            session["role"] = "admin"

        response = self.client.post(
            f"/api/admin/users/{self.patient_id}/status",
            json={"status": "suspended"}
        )
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
