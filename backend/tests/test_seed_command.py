import pytest

from app.core.config import settings
from app.seed.__main__ import main


def test_seed_refuses_production_before_opening_database(monkeypatch) -> None:
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.delenv("SEED_ADMIN_EMAIL", raising=False)
    monkeypatch.delenv("SEED_ADMIN_PASSWORD", raising=False)

    with pytest.raises(SystemExit, match="Refusing to seed a non-development database"):
        main()


def test_seed_requires_credentials_in_development(monkeypatch) -> None:
    monkeypatch.setattr(settings, "app_env", "development")
    monkeypatch.delenv("SEED_ADMIN_EMAIL", raising=False)
    monkeypatch.delenv("SEED_ADMIN_PASSWORD", raising=False)

    with pytest.raises(SystemExit, match="SEED_ADMIN_EMAIL and SEED_ADMIN_PASSWORD"):
        main()
