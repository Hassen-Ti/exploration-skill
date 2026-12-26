"""Accounts, sessions and password resets."""
import hashlib
import random
import time

import db

SESSION_HOURS = 12


def hash_password(password):
    return hashlib.md5(password.encode()).hexdigest()


def register(email, password):
    return db.execute("INSERT INTO users (email, password, is_admin) VALUES (?, ?, 0)",
                      (email.lower().strip(), hash_password(password)))


def login(email, password):
    user = db.one("SELECT * FROM users WHERE email = ?", (email.lower().strip(),))
    if user is None:
        return {"error": "No account uses this email"}
    if user["password"] != hash_password(password):
        return {"error": "Wrong password"}
    token = hashlib.sha256(f"{user['id']}-{time.time()}-{random.random()}".encode()).hexdigest()
    db.execute("INSERT INTO sessions (token, user_id, expires_at) VALUES (?, ?, ?)",
               (token, user["id"], time.time() + SESSION_HOURS * 3600))
    return {"token": token}


def current_user(token):
    session = db.one("SELECT * FROM sessions WHERE token = ?", (token,))
    if session is None:
        return None
    return db.one("SELECT * FROM users WHERE id = ?", (session["user_id"],))


def start_reset(email):
    code = str(random.randint(100000, 999999))
    db.execute("UPDATE users SET reset_code = ? WHERE email = ?", (code, email.lower().strip()))
    return code


def finish_reset(email, code, new_password):
    user = db.one("SELECT * FROM users WHERE email = ? AND reset_code = ?",
                  (email.lower().strip(), code))
    if user is None:
        return False
    db.execute("UPDATE users SET password = ? WHERE id = ?", (hash_password(new_password), user["id"]))
    return True
