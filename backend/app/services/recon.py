"""Monthly reconciliation: CTR vs roster vs forecast, exceptions, and three-level sign-off."""

import calendar
from collections import defaultdict
from datetime import date, datetime

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import (
    SIGNOFF_ORDER,
    SIGNOFF_TITLES,
    Account,
    Employee,
    Holiday,
    JobCodeMap,
    Leave,
    Reconciliation,
    ReconReview,
    RosterEntry,
    Sow,
    TimesheetLine,
    User,
)
from .mapping import Matcher, remap_lines


def month_bounds(month: str) -> tuple[date, date]:
    y, m = map(int, month.split("-"))
    return date(y, m, 1), date(y, m, calendar.monthrange(y, m)[1])


def build(db: Session, account_id: int, month: str, user: User) -> Reconciliation:
    account = db.get(Account, account_id)
    if not account:
        raise HTTPException(404, "Unknown account")
    rec = db.scalar(select(Reconciliation).where(Reconciliation.account_id == account_id, Reconciliation.month == month))
    if rec and rec.status != "Draft":
        raise HTTPException(409, f"{account.name} {month} is {rec.status}; reopen it before rebuilding.")
    # Map any lines that were loaded before their job code was mapped.
    month_lines = db.scalars(select(TimesheetLine).where(TimesheetLine.month == month)).all()
    auto_mapped, _ = remap_lines(db, [ln for ln in month_lines if ln.sow_id is None])
    snapshot = compute(db, account, month)
    snapshot["auto_mapped"] = auto_mapped
    if rec is None:
        rec = Reconciliation(account_id=account_id, month=month)
        db.add(rec)
    rec.snapshot, rec.status, rec.built_at, rec.built_by = snapshot, "Draft", datetime.now(), user.id
    db.flush()
    return rec


def compute(db: Session, account: Account, month: str) -> dict:
    start, end = month_bounds(month)
    sows = {s.id: s for s in db.scalars(select(Sow).where(Sow.account_id == account.id))}
    roster = db.scalars(select(RosterEntry).where(RosterEntry.month == month, RosterEntry.sow_id.in_(sows))).all()
    rostered = {r.employee_id for r in roster}
    roster_rate = {(r.sow_id, r.employee_id): r.day_rate for r in roster}
    jobmaps = {m.id: m for m in db.scalars(select(JobCodeMap))}
    lines = db.scalars(
        select(TimesheetLine).where(TimesheetLine.month == month, TimesheetLine.sow_id.in_(sows))
    ).all()
    emps = {e.id: e for e in db.scalars(select(Employee))}
    holidays = {(h.location, h.date) for h in db.scalars(select(Holiday).where(Holiday.date.between(start, end)))}
    leave = defaultdict(set)
    for lv in db.scalars(select(Leave).where(Leave.date.between(start, end))):
        if lv.days >= 1:
            leave[lv.employee_id].add(lv.date)

    # Unmapped lines that belong to this account: their client resolves here, or the person is on its roster.
    matcher = Matcher(db)
    unmapped = [
        ln
        for ln in db.scalars(select(TimesheetLine).where(TimesheetLine.month == month, TimesheetLine.sow_id.is_(None)))
        if (ln.client and matcher.account_id(ln.client) == account.id) or ln.employee_id in rostered
    ]

    forecast = sum(r.forecast_days for r in roster)
    actual = sum(ln.days for ln in lines)
    invoiceable = cost = exc_cost = 0.0
    not_approved = defaultdict(float)
    no_rate = defaultdict(float)
    by_sow = defaultdict(lambda: {"forecast": 0.0, "actual": 0.0, "approved": 0.0, "invoiceable": 0.0})
    by_person = defaultdict(lambda: {"forecast": 0.0, "actual": 0.0})
    logged_dates = defaultdict(set)
    ctr_people = {}
    for r in roster:
        by_sow[r.sow_id]["forecast"] += r.forecast_days
        by_person[(r.employee_id, r.employee.code, r.employee.name)]["forecast"] += r.forecast_days
    for ln in lines:
        emp = emps.get(ln.employee_id)
        day_cost = (emp.cost_per_day if emp else 0) * ln.days
        cost += day_cost
        by_sow[ln.sow_id]["actual"] += ln.days
        by_person[(ln.employee_id, emp.code if emp else ln.staff_code, emp.name if emp else ln.staff_name)]["actual"] += ln.days
        ctr_people[ln.staff_code] = ln.staff_name
        if ln.employee_id:
            logged_dates[ln.employee_id].add(ln.date)
        jm = jobmaps.get(ln.job_map_id)
        rate = (jm.day_rate if jm and jm.day_rate else None) or roster_rate.get((ln.sow_id, ln.employee_id))
        if ln.status != "Approved":
            not_approved[(ln.staff_name, ln.staff_code, sows[ln.sow_id].code, ln.status)] += ln.days
            exc_cost += day_cost
            continue
        if not rate:
            no_rate[(ln.staff_name if ln.employee_id else "Unknown", sows[ln.sow_id].code)] += ln.days
            exc_cost += day_cost
            continue
        by_sow[ln.sow_id]["approved"] += ln.days
        by_sow[ln.sow_id]["invoiceable"] += ln.days * rate
        invoiceable += ln.days * rate

    # Timesheet defaulters: rostered people with fewer logged days than working days in the month.
    defaulters = []
    for emp_id in sorted(rostered, key=lambda i: emps[i].name):
        emp = emps[emp_id]
        expected = [
            d
            for d in (date(start.year, start.month, n) for n in range(1, end.day + 1))
            if d.weekday() < 5 and (emp.location, d) not in holidays and d not in leave[emp_id]
        ]
        missing = [d for d in expected if d not in logged_dates[emp_id]]
        if missing:
            defaulters.append({"staff": emp.name, "code": emp.code, "expected": len(expected),
                               "logged": len(logged_dates[emp_id] & set(expected)),
                               "missing": [d.day for d in missing]})
    unmapped_by_job = defaultdict(lambda: {"days": 0.0, "hours": 0.0, "staff": set(), "description": ""})
    for ln in unmapped:
        emp = emps.get(ln.employee_id)
        exc_cost += (emp.cost_per_day if emp else 0) * ln.days
        u = unmapped_by_job[ln.job_code]
        u["days"] += ln.days
        u["hours"] += ln.hours
        u["staff"].add(ln.staff_name)
        u["description"] = u["description"] or ln.project
    missing_from_ctr = [
        {"staff": emps[e].name, "code": emps[e].code, "team": next(sows[r.sow_id].team for r in roster if r.employee_id == e)}
        for e in sorted(rostered, key=lambda i: emps[i].name)
        if not logged_dates[e]
    ]
    all_rostered_codes = {
        r.employee.code
        for r in db.scalars(select(RosterEntry).where(RosterEntry.month == month))
        if r.sow.account_id == account.id
    }
    not_on_roster = [
        {"staff": name, "code": code} for code, name in sorted(ctr_people.items(), key=lambda x: x[1])
        if code not in all_rostered_codes
    ]
    exceptions = {
        "defaulters": defaulters,
        "unmapped": [
            {"job_code": j, "description": u["description"], "days": round(u["days"], 2), "hours": round(u["hours"], 2),
             "staff": ", ".join(sorted(u["staff"]))}
            for j, u in sorted(unmapped_by_job.items())
        ],
        "not_approved": [
            {"staff": s, "code": c, "sow": sow, "status": st, "days": round(d, 2)}
            for (s, c, sow, st), d in sorted(not_approved.items())
        ],
        "missing_from_ctr": missing_from_ctr,
        "not_on_roster": not_on_roster,
        "no_rate": [{"staff": s, "sow": sow, "days": round(d, 2)} for (s, sow), d in sorted(no_rate.items())],
    }
    return {
        "forecast": round(forecast, 2),
        "actual": round(actual, 2),
        "invoiceable": round(invoiceable, 2),
        "cost": round(cost, 2),
        "exception_count": sum(len(v) for v in exceptions.values()),
        "exception_cost": round(exc_cost, 2),
        "currency": account.currency,
        "exceptions": exceptions,
        "by_sow": [
            {"sow": sows[s].code, "team": sows[s].team, **{k: round(v, 2) for k, v in d.items()}}
            for s, d in sorted(by_sow.items(), key=lambda x: sows[x[0]].code)
        ],
        "by_person": [
            {"staff": name, "code": code, "forecast": round(d["forecast"], 2), "actual": round(d["actual"], 2),
             "variance": round(d["actual"] - d["forecast"], 2)}
            for (_, code, name), d in sorted(by_person.items(), key=lambda x: x[0][2])
        ],
    }


def next_status(current: str) -> str | None:
    i = SIGNOFF_ORDER.index(current)
    return SIGNOFF_ORDER[i + 1] if i + 1 < len(SIGNOFF_ORDER) else None


def sign_off(db: Session, rec: Reconciliation, user: User, comment: str = "") -> Reconciliation:
    target = next_status(rec.status)
    if target is None:
        raise HTTPException(409, "This month is already approved.")
    if not rec.built_at:
        raise HTTPException(409, "Build the reconciliation before signing it off.")
    allowed = SIGNOFF_TITLES[target]
    if user.title not in allowed:
        raise HTTPException(403, f"'{target}' must be done by: {', '.join(allowed)}")
    rec.status = target
    rec.reviews.append(ReconReview(user_id=user.id, status=target, comment=comment, at=datetime.now()))
    db.flush()
    return rec


def reopen(db: Session, rec: Reconciliation, user: User, reason: str = "") -> Reconciliation:
    if user.title != "PMO Head" and user.role != "admin":
        raise HTTPException(403, "Only the PMO Head or an admin can reopen a signed-off month")
    rec.status = "Draft"
    rec.reviews.append(ReconReview(user_id=user.id, status="Reopened", comment=reason, at=datetime.now()))
    db.flush()
    return rec
