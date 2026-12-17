import sqlite3
from pathlib import Path
from flask import current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('admin','doctor','patient')),
    account_status TEXT NOT NULL DEFAULT 'active',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS patient_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE REFERENCES users(id),
    date_of_birth TEXT,
    allergies TEXT DEFAULT '',
    medical_history TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS doctor_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE REFERENCES users(id),
    specialization TEXT DEFAULT '',
    license_number TEXT DEFAULT '',
    approval_status TEXT NOT NULL DEFAULT 'pending'
);

CREATE TABLE IF NOT EXISTS doctor_patient_assignments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doctor_id INTEGER NOT NULL REFERENCES users(id),
    patient_id INTEGER NOT NULL REFERENCES users(id),
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(doctor_id, patient_id)
);

CREATE TABLE IF NOT EXISTS medical_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL REFERENCES users(id),
    record_type TEXT DEFAULT 'prescription',
    filename TEXT NOT NULL,
    extracted_text TEXT DEFAULT '',
    structured_data TEXT DEFAULT '{}',
    review_status TEXT DEFAULT 'pending',
    storage_name TEXT,
    mime_type TEXT,
    file_size INTEGER,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS medication_assessments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL REFERENCES users(id),
    assessment_json TEXT NOT NULL,
    clinical_review_required INTEGER NOT NULL DEFAULT 1,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_id INTEGER REFERENCES users(id),
    actor_role TEXT,
    action TEXT NOT NULL,
    target_id INTEGER,
    target_type TEXT,
    details TEXT,
    ip_address TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS assistant_conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_id INTEGER NOT NULL REFERENCES users(id),
    patient_id INTEGER NOT NULL REFERENCES users(id),
    assistant_role TEXT NOT NULL CHECK(assistant_role IN ('patient','doctor')),
    messages_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(actor_id, patient_id, assistant_role)
);

CREATE INDEX IF NOT EXISTS idx_records_patient
ON medical_records(patient_id);

CREATE INDEX IF NOT EXISTS idx_assessments_patient
ON medication_assessments(patient_id);

CREATE INDEX IF NOT EXISTS idx_assignments_doctor
ON doctor_patient_assignments(doctor_id);

CREATE INDEX IF NOT EXISTS idx_assistant_conversations_actor
ON assistant_conversations(actor_id, patient_id, assistant_role);
"""


def get_db():
    if "db" not in g:
        path = current_app.config["DATABASE"]
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        g.db = sqlite3.connect(path)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()



def init_db():
    db = get_db()

    # Create existing tables without deleting existing data.
    db.executescript(SCHEMA)

    # Safely add review columns to existing databases.
    existing_columns = {
        row["name"]
        for row in db.execute(
            "PRAGMA table_info(medical_records)"
        ).fetchall()
    }

    migrations = {
        "review_notes": "TEXT NOT NULL DEFAULT ''",
        "reviewed_by": "INTEGER REFERENCES users(id)",
        "reviewed_at": "TEXT",
        "storage_name": "TEXT",
        "mime_type": "TEXT",
        "file_size": "INTEGER"
    }

    for column, definition in migrations.items():
        if column not in existing_columns:
            db.execute(
                f"ALTER TABLE medical_records "
                f"ADD COLUMN {column} {definition}"
            )

    audit_columns = {
        row["name"]
        for row in db.execute("PRAGMA table_info(audit_logs)").fetchall()
    }
    audit_migrations = {
        "actor_role": "TEXT",
        "target_type": "TEXT",
        "details": "TEXT",
        "ip_address": "TEXT"
    }
    for column, definition in audit_migrations.items():
        if column not in audit_columns:
            db.execute(
                f"ALTER TABLE audit_logs "
                f"ADD COLUMN {column} {definition}"
            )

    # Preserve every clinical review decision.
    db.execute("""
        CREATE TABLE IF NOT EXISTS medical_record_reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            record_id INTEGER NOT NULL
                REFERENCES medical_records(id),
            doctor_id INTEGER NOT NULL
                REFERENCES users(id),
            decision TEXT NOT NULL
                CHECK(decision IN ('reviewed', 'requires_follow_up')),
            notes TEXT NOT NULL DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    db.execute("""
        CREATE INDEX IF NOT EXISTS idx_record_reviews_record
        ON medical_record_reviews(record_id)
    """)

    db.execute("""
        CREATE INDEX IF NOT EXISTS idx_record_reviews_doctor
        ON medical_record_reviews(doctor_id)
    """)

    db.commit()



def init_app(app):
    app.teardown_appcontext(close_db)

    with app.app_context():
        init_db()
