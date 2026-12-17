import io
import unittest
from zipfile import ZipFile

from app import create_app
from app.services.database import get_db
from werkzeug.security import generate_password_hash


class PatientDocumentFlowTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

        with self.app.app_context():
            db = get_db()
            db.execute("""
                INSERT OR IGNORE INTO users
                (full_name, email, password_hash, role, account_status)
                VALUES (?, ?, ?, 'patient', 'active')
            """, (
                "Document Patient",
                "document-patient@test.local",
                generate_password_hash("TestPassword123!")
            ))
            user = db.execute(
                "SELECT id FROM users WHERE email = ?",
                ("document-patient@test.local",)
            ).fetchone()
            self.patient_id = user["id"]
            db.execute(
                "INSERT OR IGNORE INTO patient_profiles (user_id) VALUES (?)",
                (self.patient_id,)
            )
            db.commit()

        csrf = self.client.get("/api/auth/csrf")
        self.csrf_headers = {
            "X-CSRF-Token": csrf.get_json()["csrf_token"]
        }
        with self.client.session_transaction() as session:
            session["user_id"] = self.patient_id
            session["role"] = "patient"

    def build_docx(self):
        xml = (
            b'<?xml version="1.0" encoding="UTF-8"?>'
            b'<w:document xmlns:w="http://schemas.openxmlformats.org/'
            b'wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>'
            b'Metformin 500 mg - one tablet twice daily'
            b'</w:t></w:r></w:p></w:body></w:document>'
        )
        buffer = io.BytesIO()
        with ZipFile(buffer, "w") as archive:
            archive.writestr("word/document.xml", xml)
        return buffer.getvalue()

    def test_docx_upload_and_patient_verification(self):
        response = self.client.post(
            "/api/patient/ai/analyze-document",
            data={"file": (io.BytesIO(self.build_docx()), "report.docx")},
            content_type="multipart/form-data",
            headers=self.csrf_headers
        )
        self.assertEqual(response.status_code, 201)
        record_id = response.get_json()["record_id"]

        details = self.client.get(f"/api/patient/records/{record_id}")
        self.assertEqual(details.status_code, 200)
        self.assertIn("Metformin 500 mg", details.get_json()["extracted_text"])

        verified = self.client.post(
            f"/api/patient/records/{record_id}/verify-extraction",
            json={"confirmed": True},
            headers=self.csrf_headers
        )
        self.assertEqual(verified.status_code, 200)

        with self.app.app_context():
            row = get_db().execute(
                "SELECT review_status FROM medical_records WHERE id = ?",
                (record_id,)
            ).fetchone()
            self.assertEqual(row["review_status"], "patient_verified")


if __name__ == "__main__":
    unittest.main()
