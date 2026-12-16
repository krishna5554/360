"""Timesheet imports: the client CTR (long or wide) and the Zoho Analytics timelog."""

from collections import defaultdict
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Account, Employee, Sow, TimesheetLine
from .locks import locked_status
from .mapping import Matcher
from .tabular import (
    Columns,
    UploadRefused,
    cell,
    month_key,
    month_label,
    norm,
    parse_date,
    parse_number,
    read_table,
)

HOURS_PER_DAY = 8.0
STATUSES = {"approved": "Approved", "pending": "Pending", "notsubmitted": "Not Submitted", "submitted": "Pending"}

CTR_HINT = (
    "No timesheet rows found. Expected columns like Staff Name, Employee ID, Job Code, Project Description, "
    "Approving Manager, Date and Hours (one row per day), or one column per day of the month. Nothing was loaded."
)


def _date_header(h) -> date | None:
    try:
        return parse_date(h) if h else None
    except ValueError:
        return None


def import_timesheets(db: Session, filename: str, content: bytes) -> dict:
    headers, rows = read_table(filename, content)
    cols = Columns(headers)
    if cols.find("Total Divided Hours") is not None:
        return _import_timelog(db, headers, rows, cols)
    return _import_ctr(db, headers, rows, cols)


# ------------------------------------------------------------------ shared


def _check_locks(db: Session, lines: list[dict], matcher: Matcher) -> None:
    """Refuse the whole file if any line falls in a signed-off account month."""
    sow_acc = {s.id: s.account_id for s in db.scalars(select(Sow))}
    seen = set()
    for ln in lines:
        m = matcher.match(ln["job_code"], ln["project"], ln["client"])
        ln["sow_id"], ln["job_map_id"] = (m.sow_id, m.id) if m else (None, None)
        acc_id = sow_acc.get(ln["sow_id"]) or (matcher.account_id(ln["client"]) if ln["client"] else None)
        key = (acc_id, ln["month"])
        if acc_id is None or key in seen:
            continue
        seen.add(key)
        status = locked_status(db, acc_id, ln["month"])
        if status:
            acc = db.get(Account, acc_id)
            raise UploadRefused(
                f"{month_label(ln['month'])} is signed off for {acc.name} ({status}); "
                "reopen it first. Nothing was uploaded."
            )


def _save(db: Session, lines: list[dict]) -> tuple[int, int, int]:
    new = updated = unchanged = 0
    fields = ("staff_name", "employee_id", "hours", "days", "client", "approving_manager", "status", "source", "sow_id", "job_map_id")
    for ln in lines:
        ex = db.scalar(
            select(TimesheetLine).where(
                TimesheetLine.staff_code == ln["staff_code"],
                TimesheetLine.date == ln["date"],
                TimesheetLine.job_code == ln["job_code"],
                TimesheetLine.project == ln["project"],
            )
        )
        if ex is None:
            db.add(TimesheetLine(**ln))
            new += 1
        elif any(getattr(ex, f) != ln[f] for f in fields):
            for f in fields:
                setattr(ex, f, ln[f])
            updated += 1
        else:
            unchanged += 1
    db.flush()
    return new, updated, unchanged


def _employees(db: Session) -> dict[str, Employee]:
    return {e.code.lower(): e for e in db.scalars(select(Employee))}


# ------------------------------------------------------------------ client CTR


def _import_ctr(db: Session, headers, rows, cols: Columns) -> dict:
    id_col = cols.find("Employee ID", "Emp ID", "Employee Code", "Staff ID")
    name_col = cols.find("Staff Name", "Employee Name", "Name", "Emp Name")
    job_col = cols.find("Job Code", "Job", "Job Name")
    date_col, hours_col = cols.find("Date"), cols.find("Hours")
    day_cols = [(i, d) for i, h in enumerate(headers) if (d := _date_header(h))]
    long = date_col is not None and hours_col is not None
    if (id_col is None and name_col is None) or job_col is None or not (long or day_cols):
        raise UploadRefused(CTR_HINT)
    emps = _employees(db)
    errors, lines, seen = [], [], {}

    def add(rn, r, d: date, hours_raw):
        try:
            hours = parse_number(hours_raw)
        except ValueError:
            errors.append({"row": rn, "reason": f"Hours '{cell(hours_raw)}' is not a number"})
            return
        if not hours:
            return
        if hours < 0:
            errors.append({"row": rn, "reason": "Hours must be above 0"})
            return
        code = cell(r[id_col]) if id_col is not None else ""
        name = cell(r[name_col]) if name_col is not None else ""
        emp = emps.get(code.lower()) if code else None
        job, project = cell(r[job_col]), cell(cols.get(r, "Project Description", "Project"))
        key = (code or name, d, job, project)
        if key in seen:
            errors.append({"row": rn, "reason": f"Same person, date and job code as row {seen[key]}"})
            return
        seen[key] = rn
        status = STATUSES.get(norm(cols.get(r, "Status")), "Approved")
        lines.append(
            dict(
                staff_code=code or name, staff_name=name or (emp.name if emp else code), employee_id=emp.id if emp else None,
                date=d, month=month_key(d), hours=hours, days=round(hours / HOURS_PER_DAY, 4), job_code=job,
                project=project, client=cell(cols.get(r, "Client", "Client Name")),
                approving_manager=cell(cols.get(r, "Approving Manager")), status=status, source="ctr",
            )
        )

    for rn, r in rows:
        if not (cell(r[job_col]) and ((id_col is not None and cell(r[id_col])) or (name_col is not None and cell(r[name_col])))):
            errors.append({"row": rn, "reason": "Staff or Job Code is missing"})
            continue
        if long:
            raw = r[date_col]
            try:
                d = parse_date(raw)
            except ValueError:
                raise UploadRefused(f"Unrecognised date: {cell(raw)} (row {rn}). Nothing was loaded.")
            if d is None:
                errors.append({"row": rn, "reason": "Date is missing"})
                continue
            add(rn, r, d, r[hours_col])
        else:
            for i, d in day_cols:
                add(rn, r, d, r[i] if i < len(r) else None)
    if not lines:
        if errors:
            raise UploadRefused(
                "No timesheet lines could be loaded. " + "; ".join(f"Row {e['row']}: {e['reason']}" for e in errors)
            )
        raise UploadRefused(CTR_HINT)
    matcher = Matcher(db)
    _check_locks(db, lines, matcher)
    new, updated, unchanged = _save(db, lines)
    unknown = sorted({ln["staff_code"] for ln in lines if ln["employee_id"] is None})
    unknown_lines = sum(1 for ln in lines if ln["employee_id"] is None)
    parts = [f"{len(lines)} lines", f"{new} new", f"{updated} updated"]
    if unchanged:
        parts.append(f"{unchanged} unchanged")
    parts.append(f"{unknown_lines} with unknown staff" + (f" ({', '.join(unknown)})" if unknown else ""))
    if errors:
        parts.append(f"{len(errors)} rows skipped")
    return {
        "title": "CTR uploaded",
        "summary": " · ".join(parts),
        "errors": errors,
        "counts": {"lines": len(lines), "new": new, "updated": updated, "unchanged": unchanged,
                   "unknown_staff_lines": unknown_lines, "skipped": len(errors)},
        "audit": {"layout": "long" if long else "wide", "rows": len(lines), "created": new, "updated": updated,
                  "unknown_staff_lines": unknown_lines},
    }


# ------------------------------------------------------------------ Zoho Analytics timelog


def _is_totals(r, cols: Columns) -> bool:
    for name in ("Emp ID", "Emp Name", "Job Name"):
        if norm(cols.get(r, name)) in ("total", "totals", "grandtotal"):
            return True
    return False


def _import_timelog(db: Session, headers, rows, cols: Columns) -> dict:
    day_cols = [(i, d) for i, h in enumerate(headers) if (d := _date_header(h))]
    if not day_cols:
        raise UploadRefused("The timelog file has no day columns (headers like 01-Dec-2026). Nothing was loaded.")
    # First pass: values above 1 mean the file is in hours; refuse it whole.
    for rn, r in rows:
        if _is_totals(r, cols):
            continue
        for i, d in day_cols:
            try:
                v = parse_number(r[i])
            except ValueError:
                continue
            if v is not None and v > 1:
                who = cell(cols.get(r, "Emp ID")) or cell(cols.get(r, "Emp Name"))
                raise UploadRefused(
                    f"Row {rn}: {who} has {v:g} on {d.strftime('%d-%b-%Y')}. The values look like hours, not days "
                    "(each day should be between 0 and 1). Nothing was loaded."
                )
    emps = _employees(db)
    errors, lines, seen = [], [], {}
    for rn, r in rows:
        if _is_totals(r, cols):
            errors.append({"row": rn, "reason": "Totals row"})
            continue
        code, name = cell(cols.get(r, "Emp ID")), cell(cols.get(r, "Emp Name"))
        if not code:
            errors.append({"row": rn, "reason": "No Emp ID"})
            continue
        status = STATUSES.get(norm(cols.get(r, "Status")))
        if not cell(cols.get(r, "Status")):
            errors.append({"row": rn, "reason": "No Status"})
            continue
        status = status or cell(cols.get(r, "Status"))
        vals, bad = [], None
        for i, d in day_cols:
            try:
                v = parse_number(r[i])
            except ValueError:
                bad = f"'{cell(r[i])}' on {d.strftime('%d-%b-%Y')} is not a number"
                break
            if v and v < 0:
                bad = f"{v:g} on {d.strftime('%d-%b-%Y')} is below 0"
                break
            if v:
                vals.append((d, v))
        if bad:
            errors.append({"row": rn, "reason": bad})
            continue
        if not vals:
            errors.append({"row": rn, "reason": "No days logged"})
            continue
        job, project = cell(cols.get(r, "Job Name", "Job")), cell(cols.get(r, "Project Name", "Project"))
        clash = next((seen[(code, d, job, project)] for d, _ in vals if (code, d, job, project) in seen), None)
        if clash:
            errors.append({"row": rn, "reason": f"Same person, date and job as row {clash}"})
            continue
        for d, _ in vals:
            seen[(code, d, job, project)] = rn
        emp = emps.get(code.lower())
        for d, v in vals:
            lines.append(
                dict(
                    staff_code=code, staff_name=name or (emp.name if emp else code), employee_id=emp.id if emp else None,
                    date=d, month=month_key(d), hours=round(v * HOURS_PER_DAY, 2), days=v,
                    job_code=cell(cols.get(r, "Job Name", "Job")), project=cell(cols.get(r, "Project Name", "Project")),
                    client=cell(cols.get(r, "Client Name", "Client")), approving_manager="", status=status, source="timelog",
                )
            )
    if not lines:
        raise UploadRefused("No timelog rows could be loaded. " + "; ".join(f"Row {e['row']}: {e['reason']}" for e in errors))
    matcher = Matcher(db)
    _check_locks(db, lines, matcher)
    # Uploading again replaces each person's timelog lines for the days the file covers:
    # lines no longer in the file are removed (unless their month is signed off), the rest are upserted.
    first, last = min(d for _, d in day_cols), max(d for _, d in day_cols)
    keep = {(ln["staff_code"], ln["date"], ln["job_code"], ln["project"]) for ln in lines}
    sow_acc = {s.id: s.account_id for s in db.scalars(select(Sow))}
    stale = [
        old
        for old in db.scalars(
            select(TimesheetLine).where(
                TimesheetLine.staff_code.in_({ln["staff_code"] for ln in lines}),
                TimesheetLine.date.between(first, last),
                TimesheetLine.source == "timelog",
            )
        )
        if (old.staff_code, old.date, old.job_code, old.project) not in keep
    ]
    for old in stale:
        acc_id = sow_acc.get(old.sow_id)
        status = acc_id and locked_status(db, acc_id, old.month)
        if status:
            acc = db.get(Account, acc_id)
            raise UploadRefused(
                f"{month_label(old.month)} is signed off for {acc.name} ({status}); "
                "reopen it first. Nothing was uploaded."
            )
    for old in stale:
        db.delete(old)
    db.flush()
    new, updated, unchanged = _save(db, lines)
    by_status = defaultdict(float)
    for ln in lines:
        by_status[ln["status"]] += ln["days"]
    total = sum(by_status.values())
    people = {ln["staff_code"] for ln in lines}
    job_lines = {(ln["staff_code"], ln["job_code"], ln["project"]) for ln in lines}
    dates = [ln["date"] for ln in lines]
    sow_acc = {s.id: s.account.name for s in db.scalars(select(Sow))}
    accounts = sorted({sow_acc[ln["sow_id"]] for ln in lines if ln["sow_id"]})
    unknown_lines = len({(ln["staff_code"], ln["job_code"]) for ln in lines if ln["employee_id"] is None})
    status_txt = ", ".join(f"{s} {by_status[s]:.2f}" for s in ("Approved", "Pending", "Not Submitted") if by_status.get(s))
    parts = [
        f"{len(people)} people",
        f"{len(job_lines)} job lines",
        f"{total:.2f} days ({status_txt})",
        f"{min(dates).strftime('%d %b %Y')} to {max(dates).strftime('%d %b %Y')}",
    ]
    if accounts:
        parts.append(", ".join(accounts))
    parts.append(f"{len(errors)} rows skipped")
    if unknown_lines:
        parts.append(f"{unknown_lines} line with unknown staff" if unknown_lines == 1 else f"{unknown_lines} lines with unknown staff")
    return {
        "title": "Timelog uploaded",
        "summary": " · ".join(parts),
        "errors": errors,
        "counts": {"people": len(people), "job_lines": len(job_lines), "days": round(total, 2),
                   "by_status": {k: round(v, 2) for k, v in by_status.items()}, "skipped": len(errors),
                   "unknown_staff_lines": unknown_lines, "new": new, "updated": updated, "accounts": accounts},
        "audit": {"layout": "days", "days": round(total, 2), "rows": len(lines), "skipped": len(errors)},
    }
