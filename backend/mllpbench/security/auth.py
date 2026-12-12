"""简易会话鉴权。"""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from mllpbench.settings import SESSION_TTL_SECONDS
from mllpbench.store.repos import OperatorRepo, SessionRepo
from mllpbench.store.sqlite_store import SqliteStore


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


class AuthService:
    def __init__(self, store: SqliteStore) -> None:
        self.store = store
        self.operators = OperatorRepo(store)
        self.sessions = SessionRepo(store)

    def login(self, login: str, password: str) -> tuple[str, dict] | None:
        row = self.operators.by_login(login)
        if row is None:
            return None
        if row["password_hash"] != hash_password(password):
            return None
        token = secrets.token_urlsafe(24)
        expires = datetime.now(timezone.utc) + timedelta(seconds=SESSION_TTL_SECONDS)
        self.sessions.save(token, int(row["id"]), expires.isoformat())
        profile = {
            "id": int(row["id"]),
            "login": row["login"],
            "display_name": row["display_name"],
            "role": row["role"],
        }
        return token, profile

    def resolve(self, token: str | None) -> dict | None:
        if not token:
            return None
        sess = self.sessions.get(token)
        if sess is None:
            return None
        op = self.store.fetchone("SELECT * FROM operators WHERE id = ?", (sess["operator_id"],))
        if op is None:
            return None
        expires = datetime.fromisoformat(sess["expires_at"])
        if expires < datetime.now(timezone.utc):
            self.sessions.delete(token)
            return None
        return {
            "id": int(op["id"]),
            "login": op["login"],
            "display_name": op["display_name"],
            "role": op["role"],
        }

    def logout(self, token: str) -> None:
        self.sessions.delete(token)