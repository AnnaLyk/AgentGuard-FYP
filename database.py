# Everything that talks to the database: passwords, logins and sessions.
# login.py, main.py, add_users.py and the other scripts all use these functions,
# so the SQL is written once, here.

import hashlib
import hmac
import secrets
import sqlite3
import time

from settings import DATABASE, LOGIN_TOKEN_SECONDS, SESSION_MINUTES


# ---------------------------------------------------
# 1. CONNECT
# ---------------------------------------------------

def connect():
    connection = sqlite3.connect(DATABASE)
    # SQLite only checks REFERENCES (links between tables) when this is switched on
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


# Three small helpers so the rest of the file doesn't repeat
# "connect, run, close" every time.
# The ? in the SQL are filled in from `values`. Never put user input
# straight into SQL text: the ? placeholders stop SQL injection.

def query_one(sql, values=()):
    """Run a SELECT and return the first row (or None if there is none)."""
    connection = connect()
    row = connection.execute(sql, values).fetchone()
    connection.close()
    return row


def query_all(sql, values=()):
    """Run a SELECT and return every row, as a list."""
    connection = connect()
    rows = connection.execute(sql, values).fetchall()
    connection.close()
    return rows


def change(sql, values=()):
    """Run an INSERT, UPDATE or DELETE and save it (commit)."""
    connection = connect()
    connection.execute(sql, values)
    connection.commit()
    connection.close()


# ---------------------------------------------------
# 2. PASSWORDS
# ---------------------------------------------------
# Passwords are never stored. We store a "hash": a scrambled version that
# can't be turned back into the password. To check a login, we hash what the
# user typed in the same way and compare the two hashes.

def hash_password(password):
    # A random salt makes every hash different, even for the same password,
    # so two users with the same password don't get the same hash
    salt = secrets.token_bytes(16)
    # PBKDF2 hashes 200,000 times on purpose: slow for an attacker guessing passwords
    password_hash = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200000)
    # Stored as "salt:hash" so the salt can be read back when checking
    return salt.hex() + ":" + password_hash.hex()


def check_password(password, stored_password):
    salt_hex, hash_hex = stored_password.split(":")
    password_hash = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), 200000)
    # compare_digest takes the same time whether the hashes match early or late,
    # so an attacker can't learn anything from how long the check takes
    return hmac.compare_digest(password_hash.hex(), hash_hex)


def check_login(username, password):
    """Return the user's ID if the username and password are right, otherwise None."""
    user = query_one("SELECT id, password_hash FROM users WHERE username = ?", (username,))
    # user is (id, password_hash), or None if the username doesn't exist
    if user and check_password(password, user[1]):
        return user[0]
    return None


# ---------------------------------------------------
# 3. SESSIONS
# ---------------------------------------------------
# A session is a row in the sessions table that says "this random ID belongs
# to this user until this time". The ID is stored in the browser's cookie.

def create_session(user_id):
    """Log a user in and return their new session ID."""
    # 32 random bytes, written as URL-safe text: far too long to guess
    session_id = secrets.token_urlsafe(32)
    # time.time() is "now" in seconds, so this is now + 60 minutes
    expires_at = int(time.time()) + SESSION_MINUTES * 60

    connection = connect()
    # Only one session per user: logging in again ends the old session
    connection.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))
    connection.execute(
        "INSERT INTO sessions (session_id, user_id, expires_at) VALUES (?, ?, ?)",
        (session_id, user_id, expires_at))
    connection.commit()
    connection.close()
    return session_id


def get_user(session_id):
    """Return (username, role) for a valid, unexpired session, otherwise None."""
    if not session_id:
        return None
    # The JOINs follow the links between tables:
    # session -> its user (sessions.user_id = users.id) -> their role (users.role_id = roles.id)
    # "expires_at > now" means an expired session is treated as no session.
    return query_one("""
        SELECT users.username, roles.name
        FROM sessions
        JOIN users ON sessions.user_id = users.id
        JOIN roles ON users.role_id = roles.id
        WHERE sessions.session_id = ? AND sessions.expires_at > ?
    """, (session_id, int(time.time())))


def end_session(session_id):
    """Log out: delete the session, so its cookie stops working."""
    change("DELETE FROM sessions WHERE session_id = ?", (session_id,))


def get_permissions(role):
    """Return a list of the permission names a role has."""
    # role_permissions links each role to its permissions; the JOINs swap the IDs for names
    rows = query_all("""
        SELECT permissions.name
        FROM role_permissions
        JOIN roles ON role_permissions.role_id = roles.id
        JOIN permissions ON role_permissions.permission_id = permissions.id
        WHERE roles.name = ?
        ORDER BY permissions.id
    """, (role,))
    # Each row is a tuple like ("View public documents",); take the name out of each
    return [row[0] for row in rows]


# ---------------------------------------------------
# 4. ONE-TIME LOGIN TOKENS
# ---------------------------------------------------
# Streamlit can't set cookies, so after login the browser is sent to FastAPI,
# which sets the cookie and sends it back. That address appears in the
# server log, so it carries a one-time token instead of the session ID.
# The token works once, within 30 seconds, so a copy of it is useless.

def create_login_token(session_id):
    token = secrets.token_urlsafe(32)
    change(
        "INSERT INTO login_tokens (token, session_id, expires_at) VALUES (?, ?, ?)",
        (token, session_id, int(time.time()) + LOGIN_TOKEN_SECONDS))
    return token


def use_login_token(token):
    """Swap a token for its session ID. The token is deleted, so it can't be used again."""
    connection = connect()
    row = connection.execute(
        "SELECT session_id, expires_at FROM login_tokens WHERE token = ?", (token,)).fetchone()
    # Delete it straight away, whether or not it was valid
    connection.execute("DELETE FROM login_tokens WHERE token = ?", (token,))
    connection.commit()
    connection.close()

    # No such token, or too old: refuse
    if row is None or row[1] < time.time():
        return None
    return row[0]
