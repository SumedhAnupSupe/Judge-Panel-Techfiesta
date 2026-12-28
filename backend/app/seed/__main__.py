"""Run the development seed dataset with: python -m app.seed."""

import os

from app.core.config import settings
from app.database.session import SessionLocal
from app.seed.fixtures import seed_database


def main() -> None:
    environment = settings.app_env.strip().lower()
    if environment not in {"development", "dev", "test"}:
        raise SystemExit(
            "Refusing to seed a non-development database. "
            "Set APP_ENV=development or APP_ENV=test explicitly."
        )

    admin_email = os.getenv("SEED_ADMIN_EMAIL", "").strip()
    admin_name = os.getenv("SEED_ADMIN_NAME", "TechFiesta Admin").strip()
    admin_password = os.getenv("SEED_ADMIN_PASSWORD", "")
    judge_password = os.getenv("SEED_JUDGE_PASSWORD", "judge-password")
    if not admin_email or not admin_password:
        raise SystemExit(
            "SEED_ADMIN_EMAIL and SEED_ADMIN_PASSWORD must be set before seeding."
        )

    with SessionLocal.begin() as session:
        counts = seed_database(
            session,
            admin_name=admin_name,
            admin_email=admin_email,
            admin_password=admin_password,
            judge_password=judge_password,
        )

    print("Development seed completed:")
    for table, count in counts.items():
        print(f"  {table}: {count}")


if __name__ == "__main__":
    main()
