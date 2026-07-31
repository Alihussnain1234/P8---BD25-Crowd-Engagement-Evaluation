from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.auth_session import AuthSession


class AuthSessionRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(
        self,
        *,
        user_id: uuid.UUID,
        session_token_hash: str,
        expires_at: datetime,
        ip_address: str | None,
        user_agent: str | None,
    ) -> AuthSession:
        auth_session = AuthSession(
            user_id=user_id,
            session_token_hash=session_token_hash,
            expires_at=expires_at,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self.session.add(auth_session)
        self.session.flush()
        return auth_session

    def get_by_token_hash(self, session_token_hash: str) -> AuthSession | None:
        statement = select(AuthSession).where(AuthSession.session_token_hash == session_token_hash)
        return self.session.scalar(statement)

    def revoke(self, auth_session: AuthSession, *, revoked_at: datetime) -> AuthSession:
        auth_session.revoked_at = revoked_at
        self.session.flush()
        return auth_session

    def revoke_other_user_sessions(
        self,
        *,
        user_id: uuid.UUID,
        keep_session_id: uuid.UUID,
        revoked_at: datetime,
    ) -> None:
        statement = (
            update(AuthSession)
            .where(AuthSession.user_id == user_id)
            .where(AuthSession.id != keep_session_id)
            .where(AuthSession.revoked_at.is_(None))
            .values(revoked_at=revoked_at, updated_at=revoked_at)
        )
        self.session.execute(statement)
