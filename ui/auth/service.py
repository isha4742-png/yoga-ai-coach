"""
Authentication & authorization data layer — JSON persistence.

Security features:
- PBKDF2-HMAC-SHA256 password hashing with per-user random salt
- Transparent migration of legacy plaintext passwords on first login
- Login attempt lockout (5 failures -> 60s cooldown per email)
- Role-based authorization: "admin" and "user"
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import time
from typing import Dict, List, Optional, Tuple

try:
    from app_paths import data_path

    USERS_FILE = data_path("users.json")
    PREFS_FILE = data_path(".yoga_auth_prefs.json")
except ImportError:  # standalone usage outside the app package
    USERS_FILE = "users.json"
    PREFS_FILE = ".yoga_auth_prefs.json"
EMAIL_PATTERN = re.compile(r"^[\w\.-]+@[\w\.-]+\.\w+$")

PBKDF2_ITERATIONS = 100_000
HASH_PREFIX = "pbkdf2_sha256"

MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_SECONDS = 60

ROLE_ADMIN = "admin"
ROLE_USER = "user"
VALID_ROLES = (ROLE_ADMIN, ROLE_USER)

# In-memory failed-attempt tracker: {email: [count, locked_until_ts]}
_failed_attempts: Dict[str, list] = {}


class AccountLockedError(Exception):
    """Raised when too many failed login attempts lock the account."""

    def __init__(self, seconds_left: int):
        self.seconds_left = seconds_left
        super().__init__(f"Account locked. Try again in {seconds_left}s.")


# ---------------------------------------------------------------- persistence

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


# ------------------------------------------------------------------- hashing

def hash_password(password: str, salt_hex: Optional[str] = None) -> str:
    """Return encoded hash string: pbkdf2_sha256$iterations$salt$hash."""
    if salt_hex is None:
        salt_hex = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt_hex),
        PBKDF2_ITERATIONS,
    )
    return f"{HASH_PREFIX}${PBKDF2_ITERATIONS}${salt_hex}${digest.hex()}"


def is_hashed(stored: str) -> bool:
    return isinstance(stored, str) and stored.startswith(f"{HASH_PREFIX}$")


def verify_password(password: str, stored: str) -> bool:
    """Check a password against a stored hash (or legacy plaintext)."""
    if not is_hashed(stored):
        # Legacy plaintext record — compare directly; caller migrates on success.
        return secrets.compare_digest(password, stored)
    try:
        _, iterations_s, salt_hex, hash_hex = stored.split("$", 3)
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            int(iterations_s),
        )
        return secrets.compare_digest(digest.hex(), hash_hex)
    except (ValueError, TypeError):
        return False


# ---------------------------------------------------------------- validation

def validate_email(email: str) -> bool:
    return bool(EMAIL_PATTERN.match(email))


def validate_password_strength(password: str) -> Tuple[bool, str]:
    """Return (ok, message). Enforced on signup and password reset."""
    if len(password) < 6:
        return False, "Password must be at least 6 characters long."
    if not any(c.isdigit() for c in password):
        return False, "Password must contain at least one number."
    if not any(c.isalpha() for c in password):
        return False, "Password must contain at least one letter."
    return True, ""


def email_exists(email: str) -> bool:
    email = email.lower()
    return any(user["email"] == email for user in load_users())


# ------------------------------------------------------------------- lockout

def _check_lockout(email: str) -> None:
    entry = _failed_attempts.get(email)
    if not entry:
        return
    count, locked_until = entry
    if count >= MAX_LOGIN_ATTEMPTS:
        seconds_left = int(locked_until - time.time())
        if seconds_left > 0:
            raise AccountLockedError(seconds_left)
        # Lockout expired — reset the counter.
        _failed_attempts.pop(email, None)


def _record_failure(email: str) -> int:
    """Track a failed attempt; return remaining attempts before lockout."""
    entry = _failed_attempts.setdefault(email, [0, 0.0])
    entry[0] += 1
    if entry[0] >= MAX_LOGIN_ATTEMPTS:
        entry[1] = time.time() + LOCKOUT_SECONDS
        return 0
    return MAX_LOGIN_ATTEMPTS - entry[0]


def _clear_failures(email: str) -> None:
    _failed_attempts.pop(email, None)


# -------------------------------------------------------------- authentication

def authenticate(email: str, password: str) -> Optional[Dict]:
    """
    Return user dict if credentials match, else None.

    Raises AccountLockedError after repeated failures.
    Side effects on success: migrates legacy plaintext to a hash, promotes
    the first user to admin if no admin exists yet.
    """
    email = email.strip().lower()
    password = password.strip()
    _check_lockout(email)

    users = load_users()
    user = next((u for u in users if u["email"] == email), None)
    if user is None or not verify_password(password, user.get("password", "")):
        _record_failure(email)
        _check_lockout(email)
        return None

    _clear_failures(email)

    changed = False
    if not is_hashed(user.get("password", "")):
        user["password"] = hash_password(password)
        changed = True
    if user.get("role") not in VALID_ROLES:
        user["role"] = ROLE_USER
        changed = True
    # Bootstrap: the first successful login becomes admin when none exists.
    if not any(u.get("role") == ROLE_ADMIN for u in users):
        user["role"] = ROLE_ADMIN
        changed = True
    if changed:
        save_users(users)
    return dict(user)


def register_user(name: str, email: str, password: str, role: str = ROLE_USER) -> None:
    users = load_users()
    users.append(
        {
            "name": name.strip(),
            "email": email.strip().lower(),
            "password": hash_password(password.strip()),
            "role": role if role in VALID_ROLES else ROLE_USER,
        }
    )
    save_users(users)


def get_user_by_email(email: str) -> Optional[Dict]:
    """Return user dict for a registered email, or None."""
    email = email.strip().lower()
    return next((u for u in load_users() if u["email"] == email), None)


def reset_password(email: str, new_password: str) -> bool:
    """Update password (hashed) for an existing account."""
    email = email.strip().lower()
    users = load_users()
    for user in users:
        if user["email"] == email:
            user["password"] = hash_password(new_password.strip())
            save_users(users)
            _clear_failures(email)
            return True
    return False


# ------------------------------------------------------------- authorization

def get_user_role(email: str) -> str:
    user = get_user_by_email(email)
    return user.get("role", ROLE_USER) if user else ROLE_USER


def is_admin(email: str) -> bool:
    return get_user_role(email) == ROLE_ADMIN


def list_users() -> List[Dict]:
    """Return all users without password fields (for admin views)."""
    return [
        {"name": u.get("name", ""), "email": u.get("email", ""), "role": u.get("role", ROLE_USER)}
        for u in load_users()
    ]


def count_admins() -> int:
    return sum(1 for u in load_users() if u.get("role") == ROLE_ADMIN)


def set_user_role(email: str, role: str) -> Tuple[bool, str]:
    """Change a user's role. Refuses to demote the last admin."""
    if role not in VALID_ROLES:
        return False, f"Invalid role '{role}'."
    email = email.strip().lower()
    users = load_users()
    user = next((u for u in users if u["email"] == email), None)
    if user is None:
        return False, "No account found with that email."
    if user.get("role") == ROLE_ADMIN and role != ROLE_ADMIN and count_admins() <= 1:
        return False, "Cannot demote the last admin account."
    user["role"] = role
    save_users(users)
    return True, f"{email} is now '{role}'."


def delete_user(email: str) -> Tuple[bool, str]:
    """Delete an account. Refuses to delete the last admin."""
    email = email.strip().lower()
    users = load_users()
    user = next((u for u in users if u["email"] == email), None)
    if user is None:
        return False, "No account found with that email."
    if user.get("role") == ROLE_ADMIN and count_admins() <= 1:
        return False, "Cannot delete the last admin account."
    users.remove(user)
    save_users(users)
    _clear_failures(email)
    return True, f"Account {email} deleted."


# ----------------------------------------------------------------- profile

def get_user_profile(email: str) -> Dict:
    """Return the saved wellness profile (goal/level/minutes), or empty dict."""
    user = get_user_by_email(email)
    profile = (user or {}).get("profile")
    return profile if isinstance(profile, dict) else {}


def save_user_profile(email: str, profile: Dict) -> bool:
    """Persist the wellness profile on the user record."""
    email = email.strip().lower()
    users = load_users()
    for user in users:
        if user["email"] == email:
            user["profile"] = dict(profile)
            save_users(users)
            return True
    return False


# ----------------------------------------------------------------- prefs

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
