from datetime import date

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..audit import audit
from ..db import get_db
from ..models import (
    AuditLog,
    BillingEntity,
    Budget,
    ClientAlias,
    Employee,
    FxRate,
    RateCard,
    User,
)
from ..security import current_user, require_roles
from ..services.mapping import resolve_account
from ..services.tabular import norm
from ..services.uploads import upload_rate_card
from .common import run_upload

router = APIRouter(prefix="/api/admin", tags=["admin"])
finance = require_roles("finance")
pmo = require_roles("pmo")
viewers = require_roles("finance", "pmo", "management")
audit_viewers = require_roles("finance", "management")


# ------------------------------------------------------------------ rate card
@router.get("/rate-card")
def rate_card(db: Session = Depends(get_db), user: User = Depends(current_user)):
    money = user.role in ("admin", "finance", "management", "pmo")
    rows = db.scalars(select(RateCard).order_by(RateCard.role, RateCard.klass, RateCard.valid_from)).all()
    return [
        {"id": r.id, "klass": r.klass, "role": r.role, "location": r.location, "currency": r.currency,
         "day_rate": r.day_rate, "cost_per_day": r.cost_per_day if money else None,
         "margin": round((r.day_rate - r.cost_per_day) / r.day_rate * 100, 1) if money and r.cost_per_day else None,
         "valid_from": r.valid_from, "valid_to": r.valid_to}
        for r in rows
    ]


class RateIn(BaseModel):
    klass: str = ""
    role: str = Field(min_length=1, max_length=100)
    location: str = Field(min_length=1, max_length=20)
    currency: str = Field(min_length=3, max_length=3)
    day_rate: float = Field(gt=0)
    cost_per_day: float | None = Field(default=None, ge=0)
    valid_from: date | None = None
    valid_to: date | None = None


@router.post("/rate-card", status_code=201)
def add_rate(body: RateIn, db: Session = Depends(get_db), me: User = Depends(finance)):
    if body.valid_from and body.valid_to and body.valid_to < body.valid_from:
        raise HTTPException(422, "Valid To is before Valid From")
    r = RateCard(**body.model_dump() | {"currency": body.currency.upper()})
    db.add(r)
    db.flush()
    audit(db, me, "create", "Rate card", r.id, role=r.role, day_rate=r.day_rate)
    db.commit()
    return {"id": r.id}


@router.patch("/rate-card/{rid}")
def set_cost(rid: int, body: dict, db: Session = Depends(get_db), me: User = Depends(finance)):
    r = db.get(RateCard, rid)
    if not r:
        raise HTTPException(404, "Rate not found")
    cost = body.get("cost_per_day")
    if cost is not None and (not isinstance(cost, (int, float)) or cost < 0):
        raise HTTPException(422, "Cost per day must be 0 or more")
    r.cost_per_day = cost
    audit(db, me, "update", "Rate card", r.id, cost_per_day=cost)
    db.commit()
    return {"ok": True}


@router.post("/rate-card/upload")
async def upload_rates(file: UploadFile = File(...), db: Session = Depends(get_db), me: User = Depends(finance)):
    return await run_upload(db, me, "Rate card", file, upload_rate_card)


# ------------------------------------------------------------------ employees
def emp_out(e: Employee) -> dict:
    return {"id": e.id, "code": e.code, "name": e.name, "designation": e.designation, "location": e.location,
            "type": e.type, "cost_per_day": e.cost_per_day, "currency": e.currency, "email": e.email,
            "zoho_id": e.zoho_id, "active": e.active}


@router.get("/employees")
def employees(db: Session = Depends(get_db), _=Depends(viewers)):
    return [emp_out(e) for e in db.scalars(select(Employee).order_by(Employee.name))]


class EmployeeIn(BaseModel):
    code: str = Field(min_length=2, max_length=20)
    name: str = Field(min_length=1, max_length=100)
    designation: str = ""
    location: str = Field(min_length=1, max_length=20)
    type: str = "Employee"
    cost_per_day: float = Field(ge=0)
    currency: str = "GBP"
    email: str = ""
    zoho_id: str = ""
    active: bool = True


@router.post("/employees", status_code=201)
def add_employee(body: EmployeeIn, db: Session = Depends(get_db), me: User = Depends(pmo)):
    code = body.code.strip().upper()
    if db.scalar(select(Employee).where(Employee.code == code)):
        raise HTTPException(409, f"Employee {code} already exists")
    e = Employee(**body.model_dump() | {"code": code, "currency": body.currency.upper()})
    db.add(e)
    db.flush()
    audit(db, me, "create", "Employee", e.id, code=e.code, name=e.name, cost_per_day=e.cost_per_day, active=e.active)
    db.commit()
    return emp_out(e)


@router.put("/employees/{eid}")
def update_employee(eid: int, body: EmployeeIn, db: Session = Depends(get_db), me: User = Depends(pmo)):
    e = db.get(Employee, eid)
    if not e:
        raise HTTPException(404, "Employee not found")
    for k, v in body.model_dump().items():
        if k != "code":
            setattr(e, k, v)
    audit(db, me, "update", "Employee", e.id, code=e.code, cost_per_day=e.cost_per_day, active=e.active)
    db.commit()
    return emp_out(e)


# ------------------------------------------------------------------ billing entities, FX, budgets
@router.get("/billing-entities")
def billing_entities(db: Session = Depends(get_db), _=Depends(current_user)):
    return [
        {"id": b.id, "name": b.name, "country": b.country, "currency": b.currency, "tax_name": b.tax_name,
         "tax_rate": b.tax_rate}
        for b in db.scalars(select(BillingEntity).order_by(BillingEntity.name))
    ]


@router.get("/fx-rates")
def fx_rates(db: Session = Depends(get_db), _=Depends(current_user)):
    return [
        {"id": f.id, "currency": f.currency, "rate_to_gbp": f.rate_to_gbp, "valid_from": f.valid_from}
        for f in db.scalars(select(FxRate).order_by(FxRate.currency, FxRate.valid_from.desc()))
    ]


class FxIn(BaseModel):
    currency: str = Field(min_length=3, max_length=3)
    rate_to_gbp: float = Field(gt=0)
    valid_from: date


@router.post("/fx-rates", status_code=201)
def add_fx(body: FxIn, db: Session = Depends(get_db), me: User = Depends(finance)):
    f = FxRate(currency=body.currency.upper(), rate_to_gbp=body.rate_to_gbp, valid_from=body.valid_from)
    db.add(f)
    db.flush()
    audit(db, me, "create", "FX rate", f.id, currency=f.currency, rate_to_gbp=f.rate_to_gbp)
    db.commit()
    return {"id": f.id}


@router.get("/budgets")
def budgets(db: Session = Depends(get_db), _=Depends(viewers)):
    return [
        {"id": b.id, "account": b.account.name, "year": b.year, "revenue": b.revenue, "cost": b.cost,
         "margin": round((b.revenue - b.cost) / b.revenue * 100, 1) if b.revenue else None}
        for b in db.scalars(select(Budget))
    ]


# ------------------------------------------------------------------ client names
@router.get("/client-names")
def client_names(db: Session = Depends(get_db), _=Depends(viewers)):
    return [
        {"id": a.id, "alias": a.alias, "account": a.account.name, "account_id": a.account_id}
        for a in db.scalars(select(ClientAlias).order_by(ClientAlias.alias))
    ]


class AliasIn(BaseModel):
    alias: str = Field(min_length=1, max_length=100)
    account_id: int


@router.post("/client-names", status_code=201)
def add_client_name(body: AliasIn, db: Session = Depends(get_db), me: User = Depends(pmo)):
    from ..models import Account

    acc = db.get(Account, body.account_id)
    if not acc:
        raise HTTPException(404, "Unknown account")
    existing = resolve_account(db, body.alias)
    if existing:
        clash = db.scalar(select(ClientAlias).where(ClientAlias.alias_key == norm(body.alias)))
        shown = clash.alias if clash else existing.name
        raise HTTPException(409, f"'{shown}' is already a client name for {existing.name}")
    a = ClientAlias(alias=body.alias.strip(), alias_key=norm(body.alias), account_id=acc.id)
    db.add(a)
    db.flush()
    audit(db, me, "create", "Client name", a.id, alias=a.alias, account=acc.name)
    db.commit()
    return {"id": a.id, "alias": a.alias, "account": acc.name}


@router.delete("/client-names/{aid}")
def delete_client_name(aid: int, db: Session = Depends(get_db), me: User = Depends(pmo)):
    a = db.get(ClientAlias, aid)
    if not a:
        raise HTTPException(404, "Client name not found")
    audit(db, me, "delete", "Client name", a.id, alias=a.alias)
    db.delete(a)
    db.commit()
    return {"ok": True}


# ------------------------------------------------------------------ audit log
@router.get("/audit")
def audit_log(limit: int = 300, db: Session = Depends(get_db), _=Depends(audit_viewers)):
    rows = db.scalars(select(AuditLog).order_by(AuditLog.at.desc(), AuditLog.id.desc()).limit(min(limit, 1000)))
    return [
        {"id": a.id, "at": a.at, "user": a.user.name if a.user else "System", "action": a.action,
         "entity": a.entity, "entity_id": a.entity_id, "detail": a.detail}
        for a in rows
    ]
