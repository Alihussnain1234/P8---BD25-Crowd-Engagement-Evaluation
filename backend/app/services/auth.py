from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.core.security import (
    generate_session_token,
    hash_password,
    hash_session_token,
    password_needs_rehash,
    verify_password,
)
from app.models.audit_log import AuditLog
from app.models.auth_session import AuthSession
from app.models.enums import AuditOutcome, UserStatus
from app.models.user import User
from app.repositories.auth_sessions import AuthSessionRepository
from app.repositories.users import UserRepository


@dataclass(frozen=True)
class LoginResult:
    user: User
    auth_session: AuthSession
    session_token: str


class LoginRateLimiter:
    def __init__(self) -> None:
        self._attempts: dict[str, list[datetime]] = {}

    def is_limited(self, key: str, *, max_attempts: int, window_seconds: int) -> bool:
        now = datetime.now(UTC)
        window_start = now - timedelta(seconds=window_seconds)
        attempts = [attempt for attempt in self._attempts.get(key, []) if attempt >= window_start]
        self._attempts[key] = attempts
        return len(attempts) >= max_attempts

    def record_failure(self, key: str) -> None:
        self._attempts.setdefault(key, []).append(datetime.now(UTC))

    def reset(self, key: str) -> None:
        self._attempts.pop(key, None)


login_rate_limiter = LoginRateLimiter()


class AuthService:
    def __init__(
        self,
        session: Session,
        settings: Settings,
        *,
        rate_limiter: LoginRateLimiter = login_rate_limiter,
    ) -> None:
        self.session = session
        self.settings = settings
        self.rate_limiter = rate_limiter
        self.users = UserRepository(session)
        self.auth_sessions = AuthSessionRepository(session)

    def login(
        self,
        *,
        email: str,
        password: str,
        ip_address: str | None,
        user_agent: str | None,
    ) -> LoginResult:
        normalised_email = email.strip().lower()
        rate_limit_key = f"{ip_address or 'unknown'}:{normalised_email}"
        if self.rate_limiter.is_limited(
            rate_limit_key,
            max_attempts=self.settings.login_rate_limit_attempts,
            window_seconds=self.settings.login_rate_limit_window_seconds,
        ):
            self._audit_login_failure(
                email=normalised_email,
                user=None,
                reason="rate_limited",
                ip_address=ip_address,
                user_agent=user_agent,
            )
            self.session.commit()
            raise AppError(
                code="LOGIN_RATE_LIMITED",
                message="Too many login attempts. Please wait before trying again.",
                status_code=429,
            )

        user = self.users.get_by_email(normalised_email)
        password_ok = user is not None and verify_password(password, user.password_hash)
        user_active = user is not None and user.status == UserStatus.ACTIVE
        if not password_ok or not user_active:
            self.rate_limiter.record_failure(rate_limit_key)
            failure_reason = (
                "inactive_account"
                if user is not None and not user_active
                else "invalid_credentials"
            )
            self._audit_login_failure(
                email=normalised_email,
                user=user,
                reason=failure_reason,
                ip_address=ip_address,
                user_agent=user_agent,
            )
            self.session.commit()
            raise AppError(
                code="INVALID_CREDENTIALS",
                message="Invalid email or password.",
                status_code=401,
            )

        assert user is not None
        now = datetime.now(UTC)
        if password_needs_rehash(user.password_hash):
            user.password_hash = hash_password(password)
        user.last_login_at = now
        session_token = generate_session_token()
        auth_session = self.auth_sessions.create(
            user_id=user.id,
            session_token_hash=hash_session_token(session_token, self.settings.secret_key),
            expires_at=now + timedelta(minutes=self.settings.auth_session_minutes),
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self._audit(
            actor_user_id=user.id,
            actor_email_snapshot=user.email,
            action="auth.login.success",
            outcome=AuditOutcome.SUCCESS,
            details={"ip_address": ip_address},
        )
        self.rate_limiter.reset(rate_limit_key)
        self.session.commit()
        return LoginResult(user=user, auth_session=auth_session, session_token=session_token)

    def logout(self, auth_session: AuthSession, user: User) -> None:
        now = datetime.now(UTC)
        self.auth_sessions.revoke(auth_session, revoked_at=now)
        self._audit(
            actor_user_id=user.id,
            actor_email_snapshot=user.email,
            action="auth.logout",
            outcome=AuditOutcome.SUCCESS,
            details={},
        )
        self.session.commit()

    def change_password(
        self,
        *,
        user: User,
        auth_session: AuthSession,
        current_password: str,
        new_password: str,
    ) -> None:
        if not verify_password(current_password, user.password_hash):
            self._audit(
                actor_user_id=user.id,
                actor_email_snapshot=user.email,
                action="auth.password_change.failure",
                outcome=AuditOutcome.FAILURE,
                details={"reason": "invalid_current_password"},
            )
            self.session.commit()
            raise AppError(
                code="INVALID_CURRENT_PASSWORD",
                message="Current password is incorrect.",
                status_code=400,
            )

        user.password_hash = hash_password(new_password)
        now = datetime.now(UTC)
        self.auth_sessions.revoke_other_user_sessions(
            user_id=user.id,
            keep_session_id=auth_session.id,
            revoked_at=now,
        )
        self._audit(
            actor_user_id=user.id,
            actor_email_snapshot=user.email,
            action="auth.password_changed",
            outcome=AuditOutcome.SUCCESS,
            details={"other_sessions_revoked": True},
        )
        self.session.commit()

    def _audit_login_failure(
        self,
        *,
        email: str,
        user: User | None,
        reason: str,
        ip_address: str | None,
        user_agent: str | None,
    ) -> None:
        self._audit(
            actor_user_id=user.id if user is not None else None,
            actor_email_snapshot=email,
            action="auth.login.failure",
            outcome=AuditOutcome.FAILURE,
            details={
                "reason": reason,
                "ip_address": ip_address,
                "user_agent_present": bool(user_agent),
            },
        )

    def _audit(
        self,
        *,
        actor_user_id,
        actor_email_snapshot: str | None,
        action: str,
        outcome: AuditOutcome,
        details: dict[str, object],
    ) -> None:
        self.session.add(
            AuditLog(
                actor_user_id=actor_user_id,
                actor_email_snapshot=actor_email_snapshot,
                action=action,
                outcome=outcome,
                details=details,
            )
        )
