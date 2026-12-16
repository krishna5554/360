from collections import defaultdict
from datetime import date

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..audit import audit
from ..db import get_db
from ..models import (
    Employee,
    Holiday,
    JobCodeMap,
    Leave,
    RosterEntry,
    Sow,
    TimesheetLine,
    User,
)
from ..security import require_roles
from ..services.ctr import import_timesheets
from ..services.mapping import remap_lines
from ..services.tabular import norm
from ..services.uploads import upload_holidays, upload_job_map, upload_leave
from .common import run_upload

router = APIRouter(prefix="/api", tags=["timesheets"])
pmo = require_roles("pmo")
delivery = require_roles("pmo", "finance", "management")


@router.get("/timesheets")
def timesheets(month: str, unmapped: bool = False, db: Session = Depends(get_db), _=Depends(delivery)):
    q = select(TimesheetLine).where(TimesheetLine.month == month)
    if unmapped:
        q = q.where(TimesheetLine.sow_id.is_(None))
    people = defaultdict(lambda: {"dates": set(), "days": 0.0, "not_approved": 0.0, "hours": 0.0, "jobs": [], "sows": []})
    lines = db.scalars(q).all()
    for ln in lines:
        p = people[(ln.staff_code, ln.staff_name)]
        p["dates"].add(ln.date)
        p["days"] += ln.days
        p["hours"] += ln.hours
        if ln.status != "Approved":
            p["not_approved"] += ln.days
        if ln.job_code not in p["jobs"]:
            p["jobs"].append(ln.job_code)
        code = ln.sow.code if ln.sow else "Unmapped"
        if code not in p["sows"]:
            p["sows"].append(code)
    rows = [
        {"code": code, "staff": name, "dates_logged": len(p["dates"]), "days": round(p["days"], 2),
         "not_approved": round(p["not_approved"], 2), "hours": round(p["hours"], 2), "job_codes": p["jobs"],
         "sows": p["sows"]}
        for (code, name), p in sorted(people.items(), key=lambda x: x[0][1])
    ]
    return {"month": month, "lines": len(lines), "people": len(rows), "rows": rows}


@router.post("/timesheets/upload")
async def upload_timesheets(file: UploadFile = File(...), db: Session = Depends(get_db), me: User = Depends(pmo)):
    return await run_upload(db, me, "CTR", file, import_timesheets)


@router.post("/timesheets/sync-zoho-people")
def sync_zoho_people(me: User = Depends(pmo)):
    return {"title": "Zoho People (mock mode)", "summary": "Mock mode: timesheets are loaded from the demo data. "
            "Live sync arrives in Release 4.", "errors": []}


@router.post("/timesheets/pull-analytics")
def pull_analytics(me: User = Depends(pmo)):
    return {"title": "Zoho Analytics (mock mode)", "summary": "Mock mode: upload the timelog export with "
            "Upload timesheets instead. The live pull arrives in Release 5.", "errors": []}


# ------------------------------------------------------------------ roster
@router.get("/roster")
def roster(month: str, db: Session = Depends(get_db), _=Depends(delivery)):
    rows = db.scalars(select(RosterEntry).where(RosterEntry.month == month)).all()
    return [
        {"account": r.sow.account.name, "sow": r.sow.code, "team": r.sow.team, "staff": r.employee.name,
         "code": r.employee.code, "forecast_days": r.forecast_days, "day_rate": r.day_rate}
        for r in sorted(rows, key=lambda r: (r.sow.account.name, r.sow.code, r.employee.name))
    ]


# ------------------------------------------------------------------ job-code map
def jm_out(m: JobCodeMap) -> dict:
    return {"id": m.id, "job": m.job, "project": m.project, "client": m.client,
            "client_account": m.sow.account.name, "sow": m.sow.code, "sow_id": m.sow_id,
            "team": m.budget_group or m.sow.team, "work_item_code": m.work_item_code, "description": m.description,
            "wbs": m.wbs, "cc": m.cc, "auc": m.auc, "day_rate": m.day_rate}


@router.get("/job-codes")
def job_codes(db: Session = Depends(get_db), _=Depends(delivery)):
    return [jm_out(m) for m in db.scalars(select(JobCodeMap).order_by(JobCodeMap.job_key, JobCodeMap.project_key))]


@router.post("/job-codes/upload")
async def upload_job_codes(file: UploadFile = File(...), db: Session = Depends(get_db), me: User = Depends(pmo)):
    return await run_upload(db, me, "Job-code map", file, upload_job_map)


class JobMapIn(BaseModel):
    job: str = Field(min_length=1, max_length=80)
    project: str = ""
    client: str = ""
    sow_id: int
    work_item_code: str = ""
    budget_group: str = ""
    description: str = ""
    day_rate: float | None = Field(default=None, ge=0)


@router.post("/job-codes", status_code=201)
def add_job_code(body: JobMapIn, db: Session = Depends(get_db), me: User = Depends(pmo)):
    if not db.get(Sow, body.sow_id):
        raise HTTPException(404, "Unknown SOW")
    keys = dict(job_key=norm(body.job), project_key=norm(body.project), client_key=norm(body.client))
    if db.scalar(select(JobCodeMap).filter_by(**keys)):
        raise HTTPException(409, "That job, project and client is already mapped; edit the existing row")
    m = JobCodeMap(**body.model_dump(), **keys)
    db.add(m)
    db.flush()
    mapped, held = remap_lines(db)
    audit(db, me, "create", "Job-code map", m.id, job=m.job, sow_id=m.sow_id, mapped=mapped, held=len(held))
    db.commit()
    return jm_out(m)


@router.put("/job-codes/{mid}")
def edit_job_code(mid: int, body: JobMapIn, db: Session = Depends(get_db), me: User = Depends(pmo)):
    m = db.get(JobCodeMap, mid)
    if not m:
        raise HTTPException(404, "Mapping not found")
    for k, v in body.model_dump().items():
        setattr(m, k, v)
    m.job_key, m.project_key, m.client_key = norm(body.job), norm(body.project), norm(body.client)
    db.flush()
    mapped, held = remap_lines(db)
    audit(db, me, "update", "Job-code map", m.id, job=m.job, sow_id=m.sow_id, mapped=mapped, held=len(held))
    db.commit()
    return jm_out(m)


@router.delete("/job-codes/{mid}")
def delete_job_code(mid: int, db: Session = Depends(get_db), me: User = Depends(pmo)):
    m = db.get(JobCodeMap, mid)
    if not m:
        raise HTTPException(404, "Mapping not found")
    used = db.scalar(select(TimesheetLine).where(TimesheetLine.job_map_id == mid).limit(1))
    if used:
        raise HTTPException(409, "Timesheet lines use this mapping; edit it instead of removing it")
    audit(db, me, "delete", "Job-code map", m.id, job=m.job)
    db.delete(m)
    db.commit()
    return {"ok": True}


# ------------------------------------------------------------------ holidays and leave
@router.get("/holidays")
def holidays(db: Session = Depends(get_db), _=Depends(delivery)):
    return [{"id": h.id, "date": h.date, "location": h.location, "name": h.name}
            for h in db.scalars(select(Holiday).order_by(Holiday.date, Holiday.location))]


class HolidayIn(BaseModel):
    location: str = Field(min_length=1, max_length=20)
    date: date
    name: str = Field(min_length=1, max_length=100)


@router.post("/holidays", status_code=201)
def add_holiday(body: HolidayIn, db: Session = Depends(get_db), me: User = Depends(pmo)):
    if db.scalar(select(Holiday).where(Holiday.location == body.location, Holiday.date == body.date)):
        raise HTTPException(409, "There is already a holiday for that location and date")
    h = Holiday(**body.model_dump())
    db.add(h)
    db.flush()
    audit(db, me, "create", "Holiday", h.id, location=h.location, date=str(h.date), name=h.name)
    db.commit()
    return {"id": h.id}


@router.delete("/holidays/{hid}")
def delete_holiday(hid: int, db: Session = Depends(get_db), me: User = Depends(pmo)):
    h = db.get(Holiday, hid)
    if not h:
        raise HTTPException(404, "Holiday not found")
    audit(db, me, "delete", "Holiday", h.id, location=h.location, date=str(h.date))
    db.delete(h)
    db.commit()
    return {"ok": True}


@router.post("/holidays/upload")
async def holidays_upload(file: UploadFile = File(...), db: Session = Depends(get_db), me: User = Depends(pmo)):
    return await run_upload(db, me, "Holidays", file, upload_holidays)


@router.get("/leave")
def leave(month: str | None = None, db: Session = Depends(get_db), _=Depends(delivery)):
    q = select(Leave).order_by(Leave.date)
    rows = db.scalars(q).all()
    if month:
        rows = [lv for lv in rows if lv.date.strftime("%Y-%m") == month]
    return [{"id": lv.id, "date": lv.date, "staff": lv.employee.name, "code": lv.employee.code, "days": lv.days,
             "type": lv.type} for lv in rows]


class LeaveIn(BaseModel):
    employee_code: str
    date: date
    days: float = Field(gt=0, le=1)
    type: str = Field(default="Annual", max_length=30)


@router.post("/leave", status_code=201)
def add_leave(body: LeaveIn, db: Session = Depends(get_db), me: User = Depends(pmo)):
    emp = db.scalar(select(Employee).where(Employee.code == body.employee_code.upper()))
    if not emp:
        raise HTTPException(404, f"Unknown employee {body.employee_code}")
    if db.scalar(select(Leave).where(Leave.employee_id == emp.id, Leave.date == body.date)):
        raise HTTPException(409, "That person already has leave on that date")
    lv = Leave(employee_id=emp.id, date=body.date, days=body.days, type=body.type)
    db.add(lv)
    db.flush()
    audit(db, me, "create", "Leave", lv.id, code=emp.code, date=str(lv.date), days=lv.days)
    db.commit()
    return {"id": lv.id}


@router.delete("/leave/{lid}")
def delete_leave(lid: int, db: Session = Depends(get_db), me: User = Depends(pmo)):
    lv = db.get(Leave, lid)
    if not lv:
        raise HTTPException(404, "Leave not found")
    audit(db, me, "delete", "Leave", lv.id, code=lv.employee.code, date=str(lv.date))
    db.delete(lv)
    db.commit()
    return {"ok": True}


@router.post("/leave/upload")
async def leave_upload(file: UploadFile = File(...), db: Session = Depends(get_db), me: User = Depends(pmo)):
    return await run_upload(db, me, "Leave", file, upload_leave)
