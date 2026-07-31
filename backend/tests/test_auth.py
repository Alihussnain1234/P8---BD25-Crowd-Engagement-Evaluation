from __future__ import annotations

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import generate_session_token, hash_password, hash_session_token
from app.models.audit_log import AuditLog
from app.models.auth_session import AuthSession
from app.models.enums import AuditOutcome, UserRole
from app.models.user import User


def create_user(
    db_session: Session,
    *,
    email: str,
    password: str = "correct-local-password",
    role: UserRole = UserRole.VIEWER,
    active: bool = True,
) -> User:
    user = User(
        email=email,
        display_name=email.split("@")[0].title(),
        password_hash=hash_password(password),
        role=role,
    )
    if not active:
        user.deactivate()
    db_session.add(user)
    db_session.flush()
    return user


def login(
    api_client: TestClient,
    *,
    email: str,
    password: str = "correct-local-password",
) -> None:
    response = api_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200


def audit_actions(db_session: Session) -> list[tuple[str, AuditOutcome]]:
    return [(log.action, log.outcome) for log in db_session.query(AuditLog).all()]


def test_valid_login_sets_session_cookie_and_returns_current_user(
    api_client: TestClient,
    db_session: Session,
) -> None:
    create_user(db_session, email="viewer@example.test", role=UserRole.VIEWER)

    response = api_client.post(
        "/api/v1/auth/login",
        json={"email": "VIEWER@EXAMPLE.TEST", "password": "correct-local-password"},
    )

    assert response.status_code == 200
    assert "bd25_session" in response.cookies
    assert response.json()["user"]["email"] == "viewer@example.test"
    assert "dashboard:view" in response.json()["user"]["permissions"]
    assert ("auth.login.success", AuditOutcome.SUCCESS) in audit_actions(db_session)

    me_response = api_client.get("/api/v1/auth/me")
    assert me_response.status_code == 200
    assert me_response.json()["user"]["role"] == "viewer"


def test_invalid_password_uses_generic_error_and_audits_failure(
    api_client: TestClient,
    db_session: Session,
) -> None:
    create_user(db_session, email="viewer-bad-password@example.test")

    response = api_client.post(
        "/api/v1/auth/login",
        json={"email": "viewer-bad-password@example.test", "password": "wrong-password"},
    )

    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Invalid email or password."
    assert ("auth.login.failure", AuditOutcome.FAILURE) in audit_actions(db_session)
    assert "wrong-password" not in str(db_session.query(AuditLog).all())


def test_unknown_account_uses_generic_error_and_audits_failure(
    api_client: TestClient,
    db_session: Session,
) -> None:
    response = api_client.post(
        "/api/v1/auth/login",
        json={"email": "unknown@example.test", "password": "anything-local"},
    )

    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Invalid email or password."
    assert ("auth.login.failure", AuditOutcome.FAILURE) in audit_actions(db_session)


def test_inactive_account_cannot_authenticate(
    api_client: TestClient,
    db_session: Session,
) -> None:
    create_user(db_session, email="inactive@example.test", active=False)

    response = api_client.post(
        "/api/v1/auth/login",
        json={"email": "inactive@example.test", "password": "correct-local-password"},
    )

    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Invalid email or password."
    assert ("auth.login.failure", AuditOutcome.FAILURE) in audit_actions(db_session)


def test_expired_session_is_rejected(
    api_client: TestClient,
    db_session: Session,
) -> None:
    user = create_user(db_session, email="expired@example.test")
    token = generate_session_token()
    settings = get_settings()
    db_session.add(
        AuthSession(
            user_id=user.id,
            session_token_hash=hash_session_token(token, settings.secret_key),
            expires_at=datetime.now(UTC) - timedelta(minutes=1),
        )
    )
    db_session.flush()
    api_client.cookies.set(settings.auth_session_cookie_name, token)

    response = api_client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_missing_authentication_is_rejected(api_client: TestClient) -> None:
    response = api_client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_viewer_is_forbidden_from_analyst_action(
    api_client: TestClient,
    db_session: Session,
) -> None:
    create_user(db_session, email="viewer-forbidden@example.test", role=UserRole.VIEWER)
    login(api_client, email="viewer-forbidden@example.test")

    response = api_client.post("/api/v1/datasets/validate")

    assert response.status_code == 403


def test_analyst_is_forbidden_from_administrator_action(
    api_client: TestClient,
    db_session: Session,
) -> None:
    create_user(db_session, email="analyst@example.test", role=UserRole.ANALYST)
    login(api_client, email="analyst@example.test")

    response = api_client.get("/api/v1/users")

    assert response.status_code == 403


def test_administrator_is_allowed_for_administrator_action(
    api_client: TestClient,
    db_session: Session,
) -> None:
    create_user(db_session, email="admin-auth@example.test", role=UserRole.ADMINISTRATOR)
    login(api_client, email="admin-auth@example.test")

    response = api_client.get("/api/v1/users")

    assert response.status_code == 200
    assert response.json()[0]["email"] == "admin-auth@example.test"


def test_password_change_updates_hash_and_requires_new_password(
    api_client: TestClient,
    db_session: Session,
) -> None:
    create_user(db_session, email="password-change@example.test")
    login(api_client, email="password-change@example.test")

    change_response = api_client.post(
        "/api/v1/auth/change-password",
        json={
            "current_password": "correct-local-password",
            "new_password": "new-correct-local-password",
        },
    )

    assert change_response.status_code == 200
    api_client.post("/api/v1/auth/logout")

    old_login = api_client.post(
        "/api/v1/auth/login",
        json={"email": "password-change@example.test", "password": "correct-local-password"},
    )
    assert old_login.status_code == 401

    new_login = api_client.post(
        "/api/v1/auth/login",
        json={"email": "password-change@example.test", "password": "new-correct-local-password"},
    )
    assert new_login.status_code == 200


def test_logout_invalidates_session(api_client: TestClient, db_session: Session) -> None:
    create_user(db_session, email="logout@example.test")
    login_response = api_client.post(
        "/api/v1/auth/login",
        json={"email": "logout@example.test", "password": "correct-local-password"},
    )
    session_token = login_response.cookies["bd25_session"]

    logout_response = api_client.post("/api/v1/auth/logout")
    auth_session = db_session.query(AuthSession).one()
    api_client.cookies.set("bd25_session", session_token)
    me_response = api_client.get("/api/v1/auth/me")

    assert logout_response.status_code == 200
    assert auth_session.revoked_at is not None
    assert me_response.status_code == 401
