"""Authentication — argon2 password hashing + signed session cookies.

We don't use JWTs. For a server-rendered app, signed cookies (itsdangerous)
are simpler, smaller, and easier to invalidate than JWTs. The session is
just the user_id; everything else is fetched from the DB on each request.
"""

from itsdangerous import BadSignature, URLSafeSerializer
from passlib.context import CryptContext


_pwd = CryptContext(schemes=["argon2"], deprecated="auto")


def hash_password(password: str) -> str:
    return _pwd.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    try:
        return _pwd.verify(password, hashed)
    except (ValueError, TypeError):
        return False


class SessionCodec:
    """Sign/verify session payloads with itsdangerous."""

    def __init__(self, secret_key: str):
        self._serializer = URLSafeSerializer(secret_key, salt="deckforge-session")

    def encode(self, user_id: int) -> str:
        return self._serializer.dumps({"uid": user_id})

    def decode(self, token: str) -> int | None:
        try:
            data = self._serializer.loads(token)
        except BadSignature:
            return None
        uid = data.get("uid")
        return uid if isinstance(uid, int) else None
