from __future__ import annotations

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.services.seed import configured_demo_accounts, seed_demo_accounts


def main() -> None:
    settings = get_settings()
    if not settings.seed_demo_accounts:
        raise SystemExit("SEED_DEMO_ACCOUNTS must be true to run the local demo seed.")

    if not configured_demo_accounts(settings):
        raise SystemExit("No complete DEMO_*_EMAIL and DEMO_*_PASSWORD pairs are configured.")

    with SessionLocal() as session:
        seeded = seed_demo_accounts(session, settings)
        session.commit()

    print(f"Seeded {len(seeded)} local demo account(s).")


if __name__ == "__main__":
    main()
