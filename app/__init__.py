import os
import hmac
from pathlib import Path
from flask import Flask, jsonify, request, session
from dotenv import load_dotenv

from app.services.database import init_app as init_database

load_dotenv()


def create_app():
    # Vercel functions have a read-only /var/task tree; keep Flask instance data in /tmp.
    if os.getenv("VERCEL"):
        app = Flask(__name__, instance_path="/tmp/mediguard-instance")
    else:
        app = Flask(__name__)

    # Vercel's function filesystem is temporary. This path allows an academic
    # demo to boot, but data is NOT durable across cold starts/redeployments.
    default_database = (
        "/tmp/mediguard.db"
        if os.getenv("VERCEL")
        else str(Path(app.instance_path) / "mediguard.db")
    )

    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY") or os.urandom(32),
        DATABASE=os.getenv("DATABASE_PATH") or default_database,
        MAX_CONTENT_LENGTH=20 * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("COOKIE_SECURE", "false").lower() == "true",
        PERMANENT_SESSION_LIFETIME=1800
    )

    @app.before_request
    def protect_against_csrf():
        if request.method not in {"POST", "PUT", "PATCH", "DELETE"}:
            return None

        expected = session.get("_csrf_token")
        supplied = request.headers.get("X-CSRF-Token", "")

        if not expected or not hmac.compare_digest(expected, supplied):
            return jsonify({
                "error": "A valid CSRF token is required"
            }), 403

        return None

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    init_database(app)

    from app.auth.routes import auth_bp
    from app.admin.routes import admin_bp
    from app.patient.routes import patient_bp
    from app.patient.ai_routes import ai_bp
    from app.doctor.routes import doctor_bp
    from app.doctor.ai_routes import doctor_ai_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")
    app.register_blueprint(patient_bp, url_prefix="/api/patient")
    app.register_blueprint(ai_bp, url_prefix="/api/patient/ai")
    app.register_blueprint(doctor_bp, url_prefix="/api/doctor")
    app.register_blueprint(doctor_ai_bp, url_prefix="/api/doctor/ai")

    @app.get("/")
    def home():
        return jsonify({
            "project": "HN-MediGuard",
            "description": "AI Medical Management and Medication Safety System",
            "status": "running"
        })

    @app.get("/health")
    def health():
        return jsonify({"status": "healthy"})

    @app.get("/db-health")
    def database_health():
        from app.services.database import get_db
        get_db().execute("SELECT 1")
        return jsonify({"database": "connected"})

    return app
