"""Run the development seed dataset with: python -m app.seed."""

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

    with SessionLocal.begin() as session:
        counts = seed_database(session)

    print("Development seed completed:")
    for table, count in counts.items():
        print(f"  {table}: {count}")


if __name__ == "__main__":
    main()
