"""
tools/lead.py
Tool: capture_lead
Validates lead fields and persists to SQLite leads table.
"""

import re
from datetime import datetime
from db.database import get_connection

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")


def is_valid_email(email: str) -> bool:
    return bool(EMAIL_REGEX.match(email.strip()))


def capture_lead(name: str, email: str, requirement: str) -> dict:
    """
    Validate and save a lead to the database.

    Returns success/failure with stored data or error message.
    """
    name        = (name or "").strip()
    email       = (email or "").strip()
    requirement = (requirement or "").strip()

    if not name:
        return {"success": False, "message": "Name cannot be empty."}
    if not email:
        return {"success": False, "message": "Email cannot be empty."}
    if not is_valid_email(email):
        return {"success": False, "message": f"'{email}' is not a valid email address."}
    if not requirement:
        return {"success": False, "message": "Requirement cannot be empty."}

    conn = get_connection()
    cur  = conn.cursor()
    created_at = datetime.utcnow().isoformat()

    cur.execute(
        "INSERT INTO leads (name, email, requirement, created_at) VALUES (?, ?, ?, ?)",
        (name, email, requirement, created_at),
    )
    lead_id = cur.lastrowid
    conn.commit()
    conn.close()

    return {
        "success": True,
        "message": "Lead captured successfully.",
        "data": {
            "id":          lead_id,
            "name":        name,
            "email":       email,
            "requirement": requirement,
            "created_at":  created_at,
        },
    }
