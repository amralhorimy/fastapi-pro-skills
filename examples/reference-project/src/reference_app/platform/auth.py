"""Demo-only HS256-style bearer tokens. Prefer a vetted identity provider in production."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from typing import Any


class InvalidToken(ValueError):
    pass


def _encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _decode(value: str) -> bytes:
    if not value or any(char not in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-" for char in value):
        raise InvalidToken("malformed token")
    padded = value + "=" * (-len(value) % 4)
    try:
        return base64.b64decode(padded, altchars=b"-_", validate=True)
    except Exception as exc:
        raise InvalidToken("malformed token") from exc


def _json_bytes(value: dict[str, Any]) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")


class TokenCodec:
    """Issue and verify short-lived demo tokens; key must be a random secret of at least 32 bytes."""

    issuer = "fastapi-skills-reference"
    audience = "fastapi-skills-reference-api"

    def __init__(self, secret: bytes, *, lifetime_seconds: int = 900) -> None:
        if len(secret) < 32:
            raise ValueError("APP_TOKEN_SECRET must contain at least 32 bytes")
        if not 1 <= lifetime_seconds <= 3600:
            raise ValueError("lifetime_seconds must be between 1 and 3600")
        self._secret = secret
        self._lifetime = lifetime_seconds

    def issue(self, subject: str, *, now: int | None = None) -> str:
        if not subject or len(subject) > 128:
            raise ValueError("subject must contain 1 to 128 characters")
        issued = int(time.time()) if now is None else now
        header = _encode(_json_bytes({"alg": "HS256", "typ": "JWT"}))
        payload = _encode(_json_bytes({"aud": self.audience, "exp": issued + self._lifetime,
                                      "iat": issued, "iss": self.issuer, "sub": subject}))
        signing_input = f"{header}.{payload}".encode("ascii")
        signature = _encode(hmac.new(self._secret, signing_input, hashlib.sha256).digest())
        return f"{header}.{payload}.{signature}"

    def verify(self, token: str, *, now: int | None = None) -> str:
        if len(token) > 4096:
            raise InvalidToken("malformed token")
        parts = token.split(".")
        if len(parts) != 3:
            raise InvalidToken("malformed token")
        header_part, payload_part, supplied_signature = parts
        try:
            header = json.loads(_decode(header_part))
            claims = json.loads(_decode(payload_part))
            signature = _decode(supplied_signature)
        except (UnicodeDecodeError, json.JSONDecodeError, TypeError) as exc:
            raise InvalidToken("malformed token") from exc
        if header != {"alg": "HS256", "typ": "JWT"} or not isinstance(claims, dict):
            raise InvalidToken("unsupported token")
        signing_input = f"{header_part}.{payload_part}".encode("ascii")
        expected = hmac.new(self._secret, signing_input, hashlib.sha256).digest()
        if not hmac.compare_digest(signature, expected):
            raise InvalidToken("invalid signature")
        subject, issued, expires = claims.get("sub"), claims.get("iat"), claims.get("exp")
        current = int(time.time()) if now is None else now
        if claims.get("iss") != self.issuer or claims.get("aud") != self.audience:
            raise InvalidToken("invalid token audience")
        if not isinstance(subject, str) or not subject or len(subject) > 128:
            raise InvalidToken("invalid subject")
        if type(issued) is not int or type(expires) is not int or issued > current + 30:
            raise InvalidToken("invalid token time")
        if expires <= current or expires <= issued or expires - issued > self._lifetime:
            raise InvalidToken("expired or invalid token lifetime")
        return subject
