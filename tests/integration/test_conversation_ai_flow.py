import json
import unittest

from app import create_app
from app.services.database import get_db
from werkzeug.security import generate_password_hash


class ConversationAIFlowTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

        with self.app.app_context():
            db = get_db()
            for email, role, name in (
                ("patient-one@test.local", "patient", "Patient One"),
                ("patient-two@test.local", "patient", "Patient Two"),
                ("doctor-ai@test.local", "doctor", "Doctor AI")
            ):
                db.execute("""
                    INSERT OR IGNORE INTO users
                    (full_name, email, password_hash, role, account_status)
                    VALUES (?, ?, ?, ?, 'active')
                """, (
                    name,
                    email,
                    generate_password_hash("TestPassword123!"),
                    role
                ))

            ids = {
                email: db.execute(
                    "SELECT id FROM users WHERE email = ?",
                    (email,)
                ).fetchone()["id"]
                for email in (
                    "patient-one@test.local",
                    "patient-two@test.local",
                    "doctor-ai@test.local"
                )
            }
            self.patient_one = ids["patient-one@test.local"]
            self.patient_two = ids["patient-two@test.local"]
            self.doctor = ids["doctor-ai@test.local"]

            for patient_id in (self.patient_one, self.patient_two):
                db.execute(
                    "INSERT OR IGNORE INTO patient_profiles (user_id) VALUES (?)",
                    (patient_id,)
                )

            db.execute("""
                INSERT OR IGNORE INTO doctor_profiles
                (user_id, specialization, license_number, approval_status)
                VALUES (?, 'General Medicine', 'AI-TEST', 'approved')
            """, (self.doctor,))
            db.execute("""
                INSERT OR IGNORE INTO doctor_patient_assignments
                (doctor_id, patient_id)
                VALUES (?, ?)
            """, (self.doctor, self.patient_one))

            db.execute("""
                INSERT INTO medical_records (
                    patient_id, record_type, filename, extracted_text,
                    structured_data, review_status
                )
                VALUES (?, 'prescription', 'patient-one.docx', ?, ?, 'pending')
            """, (
                self.patient_one,
                "Metformin 500 mg",
                json.dumps({
                    "document": {
                        "medicines": [{
                            "medicine_name": "Metformin",
                            "status": "active"
                        }]
                    },
                    "clinical_information": {
                        "laboratory_values": [{
                            "label": "Glucose",
                            "value": "110",
                            "unit": "mg/dL",
                            "source_text": "Glucose: 110 mg/dL"
                        }]
                    }
                })
            ))
            db.execute("""
                INSERT INTO medical_records (
                    patient_id, record_type, filename, extracted_text,
                    structured_data, review_status
                )
                VALUES (?, 'prescription', 'patient-two.docx', ?, ?, 'pending')
            """, (
                self.patient_two,
                "Atorvastatin 20 mg",
                json.dumps({
                    "document": {
                        "medicines": [{
                            "medicine_name": "Atorvastatin",
                            "status": "active"
                        }]
                    }
                })
            ))
            db.commit()

        csrf = self.client.get("/api/auth/csrf")
        self.csrf_headers = {
            "X-CSRF-Token": csrf.get_json()["csrf_token"]
        }

    def set_session(self, user_id, role):
        with self.client.session_transaction() as session:
            session["user_id"] = user_id
            session["role"] = role

    def test_patient_conversation_is_isolated_and_persistent(self):
        self.set_session(self.patient_one, "patient")
        first = self.client.post(
            "/api/patient/assistant",
            json={"question": "Which medicines are recorded?"},
            headers=self.csrf_headers
        )
        self.assertEqual(first.status_code, 200)
        self.assertIn("Metformin", first.get_json()["answer"])
        self.assertNotIn("Atorvastatin", first.get_json()["answer"])

        follow_up = self.client.post(
            "/api/patient/assistant",
            json={"question": "Tell me more"},
            headers=self.csrf_headers
        )
        self.assertEqual(follow_up.status_code, 200)

        with self.app.app_context():
            row = get_db().execute("""
                SELECT messages_json
                FROM assistant_conversations
                WHERE actor_id = ? AND patient_id = ? AND assistant_role = 'patient'
            """, (self.patient_one, self.patient_one)).fetchone()
            self.assertIsNotNone(row)
            self.assertGreaterEqual(len(json.loads(row["messages_json"])), 4)

    def test_doctor_assistant_requires_assignment(self):
        self.set_session(self.doctor, "doctor")
        assigned = self.client.post(
            f"/api/doctor/ai/patients/{self.patient_one}/assistant",
            json={"question": "Summarize this patient"},
            headers=self.csrf_headers
        )
        self.assertEqual(assigned.status_code, 200)
        self.assertIn("Metformin", assigned.get_json()["answer"])

        unassigned = self.client.post(
            f"/api/doctor/ai/patients/{self.patient_two}/assistant",
            json={"question": "Summarize this patient"},
            headers=self.csrf_headers
        )
        self.assertEqual(unassigned.status_code, 403)

    def test_patient_laboratory_trends_are_patient_scoped(self):
        self.set_session(self.patient_one, "patient")
        response = self.client.get("/api/patient/laboratory-trends")
        self.assertEqual(response.status_code, 200)
        values = response.get_json()
        self.assertEqual(values[0]["label"], "Glucose")
        self.assertEqual(values[0]["value"], 110.0)

        self.set_session(self.patient_two, "patient")
        response = self.client.get("/api/patient/laboratory-trends")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), [])


if __name__ == "__main__":
    unittest.main()
