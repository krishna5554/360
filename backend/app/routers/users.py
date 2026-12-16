from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..audit import audit
from ..db import get_db
from ..models import ROLES, User
from ..security import hash_password, require_roles
from .auth import user_out

router = APIRouter(prefix="/api/users", tags=["users"])
admin_only = require_roles("admin")
TITLES = ["Administrator", "CFO", "Account Head", "Sales Director", "SOW Lead", "PMO Lead", "PMO Head",
          "Finance Manager", "Finance Executive"]


class UserIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=3, max_length=200)
    role: str
    title: str = ""
    phone: str = ""
    password: str | None = None
    active: bool = True


@router.get("")
def list_users(db: Session = Depends(get_db), _=Depends(admin_only)):
    return [user_out(u) for u in db.scalars(select(User).order_by(User.name))]


@router.get("/options")
def options(_=Depends(admin_only)):
    return {"roles": list(ROLES), "titles": TITLES}


def _validate(db: Session, body: UserIn, user_id: int | None = None):
    if body.role not in ROLES:
        raise HTTPException(422, f"Role must be one of: {', '.join(ROLES)}")
    if "@" not in body.email:
        raise HTTPException(422, "Enter a valid email address")
    clash = db.scalar(select(User).where(func.lower(User.email) == body.email.strip().lower()))
    if clash and clash.id != user_id:
        raise HTTPException(409, f"{body.email} is already a user")


@router.post("", status_code=201)
def create_user(body: UserIn, db: Session = Depends(get_db), me: User = Depends(admin_only)):
    _validate(db, body)
    if not body.password or len(body.password) < 8:
        raise HTTPException(422, "Set a password of at least 8 characters")
    u = User(name=body.name.strip(), email=body.email.strip().lower(), role=body.role, title=body.title,
             phone=body.phone, active=body.active, password_hash=hash_password(body.password))
    db.add(u)
    db.flush()
    audit(db, me, "create", "User", u.id, name=u.name, role=u.role, title=u.title)
    db.commit()
    return user_out(u)


@router.put("/{user_id}")
def update_user(user_id: int, body: UserIn, db: Session = Depends(get_db), me: User = Depends(admin_only)):
    u = db.get(User, user_id)
    if not u:
        raise HTTPException(404, "User not found")
    _validate(db, body, user_id)
    u.name, u.email, u.role, u.title, u.phone, u.active = (
        body.name.strip(), body.email.strip().lower(), body.role, body.title, body.phone, body.active)
    if body.password:
        if len(body.password) < 8:
            raise HTTPException(422, "Set a password of at least 8 characters")
        u.password_hash = hash_password(body.password)
    audit(db, me, "update", "User", u.id, name=u.name, role=u.role, title=u.title, active=u.active)
    db.commit()
    return user_out(u)
