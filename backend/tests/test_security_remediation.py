"""Phase 21 security remediation regression tests: PyJWT, CORS, auth, privacy, and config."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import logging

from fastapi import status
import jwt as pyjwt
import pytest

from app.config import Settings, get_settings
from app.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.services.encryption import decrypt_field, encrypt_field


def test_argon2_password_hashing_and_verification() -> None:
    """Passwords use Argon2 and verify only against the matching plaintext."""
    hashed = hash_password("StrongPass123!")
    assert hashed.startswith("$argon2")
    assert verify_password("StrongPass123!", hashed) is True
    assert verify_password("WrongPass123!", hashed) is False


def test_pyjwt_create_decode_and_python_jose_compat() -> None:
    """Tokens created by PyJWT and legacy python-jose decode identically under HS256."""
    settings = get_settings()
    token = create_access_token("user-abc")
    assert decode_access_token(token) == "user-abc"

    claims = pyjwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    assert claims["sub"] == "user-abc"
    assert isinstance(claims["iat"], int)
    assert isinstance(claims["exp"], int)
    assert claims["exp"] > claims["iat"]

    # Legacy python-jose==3.5.0 HS256 token compatibility check (signed with test secret)
    legacy_secret = "sample-test-secret-for-compat-check-only"
    legacy_jose_token = (
        "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
        "eyJzdWIiOiJ1c2VyLTEyMyIsImlhdCI6MTc5NzU0MDg0MCwiZXhwIjoxNzk3NTg0MDQwfQ."
        "ii7A9CQBgTsE299KBxTWTDR-8EIT_b9gIpx9MwpjW24"
    )
    decoded = pyjwt.decode(legacy_jose_token, legacy_secret, algorithms=["HS256"])
    assert decoded["sub"] == "user-123"


def test_jwt_rejects_expired_tampered_malformed_and_wrong_alg_tokens() -> None:
    """Expired, invalid-signature, malformed, alg=none, and HS384 tokens must fail."""
    settings = get_settings()

    expired = create_access_token("user-exp", expires_delta=timedelta(seconds=-10))
    assert decode_access_token(expired) is None

    valid = create_access_token("user-ok")
    header, payload, sig = valid.split(".")
    tampered_sig = f"{header}.{payload}.{'A' * len(sig)}"
    assert decode_access_token(tampered_sig) is None
    assert decode_access_token("not.a.jwt") is None
    assert decode_access_token("malformed-token") is None

    none_alg_token = pyjwt.encode(
        {"sub": "attacker", "exp": datetime.now(UTC) + timedelta(hours=1)},
        "",
        algorithm="none",
    )
    assert decode_access_token(none_alg_token) is None

    hs384_token = pyjwt.encode(
        {"sub": "attacker", "exp": datetime.now(UTC) + timedelta(hours=1)},
        settings.jwt_secret,
        algorithm="HS384",
    )
    assert decode_access_token(hs384_token) is None

    # RS256 header / algorithm substitution attempt
    rs256_fake = pyjwt.encode(
        {"sub": "attacker", "exp": datetime.now(UTC) + timedelta(hours=1)},
        settings.jwt_secret,
        algorithm="HS256",
    ).split(".")
    import base64
    import json as _json

    rs256_hdr = (
        base64.urlsafe_b64encode(_json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
        .rstrip(b"=")
        .decode()
    )
    assert decode_access_token(f"{rs256_hdr}.{rs256_fake[1]}.{rs256_fake[2]}") is None

    # Missing exp, missing sub, empty sub, and non-string sub claims
    no_exp = pyjwt.encode({"sub": "user-1"}, settings.jwt_secret, algorithm="HS256")
    no_sub = pyjwt.encode(
        {"exp": datetime.now(UTC) + timedelta(hours=1)},
        settings.jwt_secret,
        algorithm="HS256",
    )
    empty_sub = pyjwt.encode(
        {"sub": "", "exp": datetime.now(UTC) + timedelta(hours=1)},
        settings.jwt_secret,
        algorithm="HS256",
    )
    int_sub = pyjwt.encode(
        {"sub": 12345, "exp": datetime.now(UTC) + timedelta(hours=1)},
        settings.jwt_secret,
        algorithm="HS256",
    )
    for bad_tok in (no_exp, no_sub, empty_sub, int_sub):
        assert decode_access_token(bad_tok) is None


@pytest.mark.asyncio
async def test_auth_cross_user_isolation_and_unauthorized_access(
    client, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Protected routes require JWT and isolate data strictly per user."""
    monkeypatch.setattr("app.routers.auth.limiter.enabled", False)
    assert (await client.get("/api/me")).status_code == status.HTTP_401_UNAUTHORIZED
    assert (await client.get("/api/chat/history")).status_code == status.HTTP_401_UNAUTHORIZED

    reg1 = await client.post(
        "/api/auth/register",
        json={"email": "alice_sec@example.com", "password": "Password123!", "language": "en"},
    )
    assert reg1.status_code == status.HTTP_201_CREATED
    token1 = reg1.json()["access_token"]

    login1 = await client.post(
        "/api/auth/login",
        json={"email": "alice_sec@example.com", "password": "Password123!"},
    )
    assert login1.status_code == status.HTTP_200_OK

    reg2 = await client.post(
        "/api/auth/register",
        json={"email": "bob_sec@example.com", "password": "Password123!", "language": "en"},
    )
    assert reg2.status_code == status.HTTP_201_CREATED
    token2 = reg2.json()["access_token"]

    # User 1 sends a chat message; User 2 must not see it
    msg_res = await client.post(
        "/api/chat/message",
        headers={"Authorization": f"Bearer {token1}"},
        json={"content": "Private student reflection message"},
    )
    assert msg_res.status_code == status.HTTP_200_OK

    hist2 = await client.get(
        "/api/chat/history",
        headers={"Authorization": f"Bearer {token2}"},
    )
    assert hist2.status_code == status.HTTP_200_OK
    assert hist2.json() == []


@pytest.mark.asyncio
async def test_cors_allowlisted_headers_and_rejected_headers(client) -> None:
    """CORS preflight allows only approved headers with credentials enabled."""
    origin = "http://localhost:5173"
    ok_preflight = await client.options(
        "/api/me",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "Authorization, Content-Type, X-Request-ID",
        },
    )
    assert ok_preflight.status_code == status.HTTP_200_OK
    assert ok_preflight.headers.get("access-control-allow-credentials") == "true"
    allowed = ok_preflight.headers.get("access-control-allow-headers", "").lower()
    for hdr in ("authorization", "content-type", "x-request-id"):
        assert hdr in allowed

    bad_preflight = await client.options(
        "/api/me",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "X-Unapproved-Header",
        },
    )
    assert bad_preflight.status_code == status.HTTP_400_BAD_REQUEST
    assert "x-unapproved-header" not in bad_preflight.headers.get(
        "access-control-allow-headers", ""
    ).lower()


@pytest.mark.asyncio
async def test_privacy_encryption_logging_export_and_deletion(
    client, caplog, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Student chat text and secrets never appear in logs; encryption, export, and delete work."""
    monkeypatch.setattr("app.routers.auth.limiter.enabled", False)
    secret_phrase = "UNIQUE_STUDENT_SECRET_PHRASE_9941"
    encrypted = encrypt_field(secret_phrase)
    assert encrypted != secret_phrase
    assert decrypt_field(encrypted) == secret_phrase

    with caplog.at_level(logging.INFO):
        guest = await client.post("/api/auth/guest", json={"language": "en"})
        assert guest.status_code == status.HTTP_201_CREATED
        token = guest.json()["access_token"]

        chat_res = await client.post(
            "/api/chat/message",
            headers={"Authorization": f"Bearer {token}"},
            json={"content": secret_phrase},
        )
        assert chat_res.status_code == status.HTTP_200_OK

        export_res = await client.get(
            "/api/me/export",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert export_res.status_code == status.HTTP_200_OK
        assert secret_phrase in str(export_res.json())

        del_res = await client.delete(
            "/api/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert del_res.status_code == status.HTTP_200_OK

    assert secret_phrase not in caplog.text
    assert get_settings().jwt_secret not in caplog.text
    assert get_settings().encryption_key not in caplog.text


def test_production_env_rejects_missing_secrets() -> None:
    """Production mode must fail fast if JWT_SECRET or ENCRYPTION_KEY is missing."""
    with pytest.raises(ValueError, match="JWT_SECRET"):
        Settings(environment="production", jwt_secret="", encryption_key="").validate_security()
