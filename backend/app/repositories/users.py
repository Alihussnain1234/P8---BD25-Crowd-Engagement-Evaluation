from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.enums import UserRole, UserStatus
from app.models.user import User
from app.schemas.domain import UserCreate


class UserRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, user_in: UserCreate) -> User:
        user = User(
            email=user_in.email,
            display_name=user_in.display_name,
            password_hash=hash_password(user_in.password),
            role=user_in.role,
        )
        self.session.add(user)
        self.session.flush()
        return user

    def get(self, user_id: uuid.UUID) -> User | None:
        return self.session.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        return self.session.scalar(select(User).where(User.email == email.strip().lower()))

    def list(self, *, role: UserRole | None = None, status: UserStatus | None = None) -> list[User]:
        statement = select(User).order_by(User.email)
        if role is not None:
            statement = statement.where(User.role == role)
        if status is not None:
            statement = statement.where(User.status == status)
        return list(self.session.scalars(statement))

    def activate(self, user: User) -> User:
        user.activate()
        self.session.flush()
        return user

    def deactivate(self, user: User) -> User:
        user.deactivate()
        self.session.flush()
        return user
