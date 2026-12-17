from flask import request, session

from app.services.database import get_db


def audit_event(
    action,
    *,
    actor_id=None,
    target_id=None,
    target_type=None,
    details=None
):
    db = get_db()
    db.execute("""
        INSERT INTO audit_logs (
            actor_id,
            actor_role,
            action,
            target_id,
            target_type,
            details,
            ip_address
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        actor_id if actor_id is not None else session.get("user_id"),
        session.get("role"),
        action,
        target_id,
        target_type,
        details,
        request.remote_addr
    ))
