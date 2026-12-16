"""Dashboard, menu badges, exceptions, approvals, sales, PMO and later-release pages."""

from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import config
from ..audit import audit
from ..db import engine, get_db
from ..models import SIGNOFF_TITLES, Account, Deal, Reconciliation, Sow, User
from ..security import current_user, require_roles
from ..services.recon import next_status

router = APIRouter(prefix="/api", tags=["home"])
STAGES = ["Qualification", "Needs Analysis", "Proposal", "Negotiation", "Closed-Won", "Closed-Lost"]
OPEN = STAGES[:4]
FINANCIAL_ROLES = ("admin", "management", "finance", "pmo")


def _latest_recons(db: Session) -> list[Reconciliation]:
    latest = {}
    for r in db.scalars(select(Reconciliation)):
        if r.account_id not in latest or r.month > latest[r.account_id].month:
            latest[r.account_id] = r
    return list(latest.values())


def _awaiting(db: Session, user: User) -> list[Reconciliation]:
    out = []
    for r in db.scalars(select(Reconciliation)):
        nxt = next_status(r.status)
        if nxt and user.title in SIGNOFF_TITLES[nxt]:
            out.append(r)
    return out


def _pmo_inbox(db: Session):
    return db.scalars(select(Deal).where(Deal.stage == "Closed-Won", Deal.pmo_accepted.is_(False))).all()


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db), user: User = Depends(current_user)):
    deals = db.scalars(select(Deal)).all()
    by_stage = {s: 0.0 for s in STAGES}
    for d in deals:
        by_stage[d.stage] += d.value
    open_deals = [d for d in deals if d.stage in OPEN]
    won = sum(1 for d in deals if d.stage == "Closed-Won")
    lost = sum(1 for d in deals if d.stage == "Closed-Lost")
    pos_waiting = db.scalars(select(Sow).where(Sow.status == "PO requested")).all()
    out = {
        "open_pipeline": sum(d.value for d in open_deals),
        "weighted_pipeline": sum(d.value * d.probability / 100 for d in open_deals),
        "win_rate": round(won / (won + lost) * 100, 1) if won + lost else 0,
        "awaiting_pmo": len(_pmo_inbox(db)),
        "pos_awaiting": len(pos_waiting),
        "po_followups_overdue": len(pos_waiting),
        "pipeline_by_stage": [{"stage": s, "value": by_stage[s]} for s in STAGES],
        "financials": None,
    }
    if user.role in FINANCIAL_ROLES:
        recs = db.scalars(select(Reconciliation)).all()
        months = defaultdict(lambda: {"invoiceable": 0.0, "cost": 0.0, "forecast": 0.0, "actual": 0.0})
        for r in recs:
            m = months[r.month]
            for k in m:
                m[k] += r.snapshot.get(k, 0)
        out["financials"] = {
            "by_month": [{"month": k, **{kk: round(vv, 2) for kk, vv in v.items()}} for k, v in sorted(months.items())],
            "approved_months": sum(1 for r in recs if r.status == "Approved"),
            "awaiting_signoff": sum(1 for r in recs if r.status != "Approved"),
            "open_exceptions": sum(r.snapshot.get("exception_count", 0) for r in _latest_recons(db) if r.status == "Draft"),
        }
    return out


@router.get("/nav")
def nav_badges(db: Session = Depends(get_db), user: User = Depends(current_user)):
    drafts_with_exceptions = [r for r in _latest_recons(db) if r.status == "Draft" and r.snapshot.get("exception_count")]
    return {
        "exceptions": len(drafts_with_exceptions),
        "approvals": len(_awaiting(db, user)),
        "pmo": len(_pmo_inbox(db)) + len(db.scalars(select(Sow).where(Sow.status == "PO requested")).all()),
    }


@router.get("/exceptions")
def exceptions(db: Session = Depends(get_db), _=Depends(require_roles("pmo", "finance", "management", "sales"))):
    out = []
    for r in sorted(_latest_recons(db), key=lambda r: r.account.name):
        ex = r.snapshot.get("exceptions", {})
        out.append({"recon_id": r.id, "account": r.account.name, "month": r.month, "status": r.status,
                    "counts": {k: len(v) for k, v in ex.items()}, "total": r.snapshot.get("exception_count", 0)})
    return out


@router.get("/approvals")
def approvals(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return [{"recon_id": r.id, "account": r.account.name, "month": r.month, "status": r.status,
             "next_status": next_status(r.status), "invoiceable": r.snapshot.get("invoiceable", 0)}
            for r in _awaiting(db, user)]


# ------------------------------------------------------------------ sales
@router.get("/accounts")
def accounts(db: Session = Depends(get_db), _=Depends(current_user)):
    deals = db.scalars(select(Deal)).all()
    sows = db.scalars(select(Sow)).all()
    return [
        {"id": a.id, "name": a.name, "industry": a.industry, "owner": a.owner, "currency": a.currency,
         "open_pipeline": sum(d.value for d in deals if d.account_id == a.id and d.stage in OPEN),
         "sows": sum(1 for s in sows if s.account_id == a.id)}
        for a in db.scalars(select(Account).order_by(Account.name))
    ]


@router.get("/deals")
def deals(db: Session = Depends(get_db), _=Depends(current_user)):
    return [
        {"id": d.id, "name": d.name, "account": d.account.name, "stage": d.stage, "value": d.value,
         "probability": d.probability, "owner": d.owner, "close_date": d.close_date, "pmo_accepted": d.pmo_accepted}
        for d in db.scalars(select(Deal).order_by(Deal.close_date))
    ]


# ------------------------------------------------------------------ PMO (Release 2 preview)
@router.get("/pmo/inbox")
def pmo_inbox(db: Session = Depends(get_db), _=Depends(current_user)):
    return [{"id": d.id, "name": d.name, "account": d.account.name, "value": d.value, "close_date": d.close_date,
             "owner": d.owner} for d in _pmo_inbox(db)]


@router.post("/pmo/inbox/{deal_id}/accept")
def accept_deal(deal_id: int, db: Session = Depends(get_db), me: User = Depends(require_roles("pmo"))):
    d = db.get(Deal, deal_id)
    if not d or d.stage != "Closed-Won":
        raise HTTPException(404, "Deal not found in the PMO inbox")
    d.pmo_accepted = True
    audit(db, me, "accept", "Deal", d.id, name=d.name)
    db.commit()
    return {"ok": True}


@router.get("/sows")
def sows(db: Session = Depends(get_db), _=Depends(current_user)):
    return [
        {"id": s.id, "code": s.code, "account": s.account.name, "account_id": s.account_id, "title": s.title,
         "team": s.team, "billing": s.billing, "value": s.value, "start": s.start, "end": s.end, "status": s.status,
         "po_number": s.po_number, "po_value": s.po_value}
        for s in db.scalars(select(Sow).order_by(Sow.code))
    ]


# ------------------------------------------------------------------ invoicing and reports (R3 / R5 previews)
@router.get("/invoicing/queue")
def invoicing_queue(db: Session = Depends(get_db), _=Depends(require_roles("finance", "pmo", "management"))):
    out = []
    for r in db.scalars(select(Reconciliation).where(Reconciliation.status == "Approved")):
        for s in r.snapshot.get("by_sow", []):
            if s["invoiceable"]:
                out.append({"account": r.account.name, "month": r.month, "sow": s["sow"], "days": s["approved"],
                            "amount": s["invoiceable"], "status": "Ready to invoice"})
    return out


@router.get("/reports/pnl")
def pnl(db: Session = Depends(get_db), _=Depends(require_roles("finance", "management", "pmo"))):
    rows = []
    for r in sorted(db.scalars(select(Reconciliation)).all(), key=lambda r: (r.month, r.account.name)):
        rev, cost = r.snapshot.get("invoiceable", 0), r.snapshot.get("cost", 0)
        rows.append({"account": r.account.name, "month": r.month, "status": r.status, "revenue": rev, "cost": cost,
                     "margin": round((rev - cost) / rev * 100, 1) if rev else None})
    return rows


# ------------------------------------------------------------------ integrations and demo reset
@router.get("/integrations")
def integrations(_=Depends(current_user)):
    mode = "Mock" if config.MOCK_INTEGRATIONS else "Live"
    return [
        {"name": "Excel / CSV uploads", "release": "R1", "mode": "Live", "detail": "CTR, timelog, leave, holidays, job codes, rate card"},
        {"name": "Zoho People", "release": "R4", "mode": mode, "detail": "Employees, leave and timesheets"},
        {"name": "Zoho CRM", "release": "R4", "mode": mode, "detail": "Accounts and closed-won deals into the PMO inbox"},
        {"name": "Zoho Books", "release": "R5", "mode": mode, "detail": "Invoice posting and payments"},
        {"name": "Xero", "release": "R5", "mode": mode, "detail": "Invoice posting for UK entities"},
        {"name": "Zoho Analytics", "release": "R5", "mode": mode, "detail": "Timelog pull and P&L dashboards"},
    ]


@router.post("/system/reset-demo")
def reset_demo(db: Session = Depends(get_db), me: User = Depends(require_roles("admin"))):
    from ..seed import reset

    db.close()
    from ..db import SessionLocal

    with SessionLocal() as s:
        reset(engine, s)
    return {"ok": True, "message": "Demo data reset. Sign in again."}
