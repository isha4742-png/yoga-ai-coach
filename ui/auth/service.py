"""
Authentication data layer — JSON persistence (unchanged logic).
"""

from __future__ import annotations

import json
import os
import re
from typing import Dict, List, Optional

USERS_FILE = "users.json"
PREFS_FILE = ".yoga_auth_prefs.json"
EMAIL_PATTERN = re.compile(r"^[\w\.-]+@[\w\.-]+\.\w+$")


def ensure_users_file() -> None:
    if not os.path.exists(USERS_FILE):
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump([], f, indent=2)


def load_users() -> List[Dict]:
    ensure_users_file()
    with open(USERS_FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
            return data if isinstance(data, list) else []
        except json.JSONDecodeError:
            return []


def save_users(users: List[Dict]) -> None:
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, indent=2)


def email_exists(email: str) -> bool:
    email = email.lower()
    return any(user["email"] == email for user in load_users())


def validate_email(email: str) -> bool:
    return bool(EMAIL_PATTERN.match(email))


def authenticate(email: str, password: str) -> Optional[Dict]:
    """Return user dict if credentials match, else None."""
    email = email.strip().lower()
    password = password.strip()
    users = load_users()
    return next((u for u in users if u["email"] == email and u["password"] == password), None)


def register_user(name: str, email: str, password: str) -> None:
    users = load_users()
    users.append({"name": name.strip(), "email": email.strip().lower(), "password": password.strip()})
    save_users(users)


def get_user_by_email(email: str) -> Optional[Dict]:
    """Return user dict for a registered email, or None."""
    email = email.strip().lower()
    return next((u for u in load_users() if u["email"] == email), None)


def reset_password(email: str, new_password: str) -> bool:
    """
    Update password for an existing account.

    Returns True if the email was found and updated, False otherwise.
    """
    email = email.strip().lower()
    new_password = new_password.strip()
    users = load_users()
    for user in users:
        if user["email"] == email:
            user["password"] = new_password
            save_users(users)
            return True
    return False


def load_remembered_email() -> str:
    if not os.path.exists(PREFS_FILE):
        return ""
    try:
        with open(PREFS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return str(data.get("remember_email", ""))
    except (json.JSONDecodeError, OSError):
        return ""


def save_remembered_email(email: str, remember: bool) -> None:
    payload = {"remember_email": email if remember else ""}
    with open(PREFS_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
