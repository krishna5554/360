from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..audit import audit
from ..db import get_db
from ..models import SIGNOFF_TITLES, Reconciliation, User
from ..security import require_roles
from ..services import recon as svc

router = APIRouter(prefix="/api/recon", tags=["reconciliation"])
pmo = require_roles("pmo")
delivery = require_roles("pmo", "finance", "management")


def summary(r: Reconciliation) -> dict:
    return {"id": r.id, "account": r.account.name, "account_id": r.account_id, "month": r.month, "status": r.status,
            "built_at": r.built_at}


def detail(r: Reconciliation) -> dict:
    nxt = svc.next_status(r.status)
    return {
        **summary(r),
        "snapshot": r.snapshot,
        "next_status": nxt,
        "next_titles": list(SIGNOFF_TITLES.get(nxt, ())) if nxt else [],
        "reviews": [{"status": v.status, "user": v.user.name, "title": v.user.title, "comment": v.comment, "at": v.at}
                    for v in r.reviews],
    }


@router.get("")
def list_recons(db: Session = Depends(get_db), _=Depends(delivery)):
    rows = db.scalars(select(Reconciliation)).all()
    return [summary(r) for r in sorted(rows, key=lambda r: (r.month, r.account.name), reverse=True)]


@router.get("/{rid}")
def get_recon(rid: int, db: Session = Depends(get_db), _=Depends(delivery)):
    r = db.get(Reconciliation, rid)
    if not r:
        raise HTTPException(404, "Reconciliation not found")
    return detail(r)


class BuildIn(BaseModel):
    account_id: int
    month: str = Field(pattern=r"^\d{4}-\d{2}$")


@router.post("/build")
def build(body: BuildIn, db: Session = Depends(get_db), me: User = Depends(pmo)):
    r = svc.build(db, body.account_id, body.month, me)
    audit(db, me, "build", "Reconciliation", r.id, account=r.account.name, month=r.month,
          actual=r.snapshot["actual"], exceptions=r.snapshot["exception_count"])
    db.commit()
    return detail(r)


class CommentIn(BaseModel):
    comment: str = Field(default="", max_length=500)


@router.post("/{rid}/signoff")
def sign_off(rid: int, body: CommentIn, db: Session = Depends(get_db), me: User = Depends(pmo)):
    r = db.get(Reconciliation, rid)
    if not r:
        raise HTTPException(404, "Reconciliation not found")
    svc.sign_off(db, r, me, body.comment)
    audit(db, me, "review", "Reconciliation", r.id, status=r.status)
    db.commit()
    return detail(r)


@router.post("/{rid}/reopen")
def reopen(rid: int, body: CommentIn, db: Session = Depends(get_db), me: User = Depends(pmo)):
    r = db.get(Reconciliation, rid)
    if not r:
        raise HTTPException(404, "Reconciliation not found")
    svc.reopen(db, r, me, body.comment)
    audit(db, me, "reopen", "Reconciliation", r.id, reason=body.comment)
    db.commit()
    return detail(r)
