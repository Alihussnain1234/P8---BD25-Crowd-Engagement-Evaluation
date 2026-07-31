from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import hash_password
from app.models.enums import UserRole
from app.models.user import User
from app.repositories.users import UserRepository


@dataclass(frozen=True)
class DemoAccount:
    email: str
    password: str
    display_name: str
    role: UserRole


def configured_demo_accounts(settings: Settings) -> list[DemoAccount]:
    candidates: Iterable[tuple[str | None, str | None, str, UserRole]] = (
        (
            settings.demo_admin_email,
            settings.demo_admin_password,
            "Demo Administrator",
            UserRole.ADMINISTRATOR,
        ),
        (
            settings.demo_analyst_email,
            settings.demo_analyst_password,
            "Demo Analyst",
            UserRole.ANALYST,
        ),
        (
            settings.demo_viewer_email,
            settings.demo_viewer_password,
            "Demo Viewer",
            UserRole.VIEWER,
        ),
    )
    return [
        DemoAccount(email=email.strip().lower(), password=password, display_name=name, role=role)
        for email, password, name, role in candidates
        if email and password
    ]


def seed_demo_accounts(session: Session, settings: Settings) -> list[User]:
    if not settings.seed_demo_accounts:
        return []

    repository = UserRepository(session)
    seeded: list[User] = []
    for account in configured_demo_accounts(settings):
        user = repository.get_by_email(account.email)
        if user is None:
            user = User(
                email=account.email,
                display_name=account.display_name,
                password_hash=hash_password(account.password),
                role=account.role,
            )
            session.add(user)
        else:
            user.display_name = account.display_name
            user.password_hash = hash_password(account.password)
            user.role = account.role
            user.activate()
        seeded.append(user)

    session.flush()
    return seeded
