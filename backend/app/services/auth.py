from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import verify_password
from app.models import Admin, Judge


def authenticate_user(db: Session, email: str, password: str):
    admin = db.scalar(select(Admin).where(Admin.email == email))
    if admin and verify_password(password, admin.password_hash):
        return admin, "admin"

    judge = db.scalar(select(Judge).where(Judge.email == email))
    if judge and judge.password_hash and verify_password(password, judge.password_hash):
        return judge, "judge"

    return None
