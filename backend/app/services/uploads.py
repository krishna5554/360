"""Reference-data uploads: rate card, job-code map, holidays and leave.

Every upload:
- refuses a file with the wrong headers and saves nothing;
- checks every row and reports each bad row with its row number and reason;
- is idempotent: uploading the same file again reports rows as unchanged.
"""

from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import Employee, Holiday, JobCodeMap, Leave, RateCard, Sow
from .mapping import remap_lines, resolve_account
from .tabular import (
    Columns,
    UploadRefused,
    cell,
    norm,
    parse_date,
    parse_number,
    read_table,
)


def _fmt(d: date | None) -> str:
    return d.strftime("%d %b %Y") if d else ""


def _result(title: str, parts: list[tuple[str, int]], errors: list[dict], extra: str = "", **counts):
    summary = " · ".join(f"{n} {label}" for label, n in parts)
    if extra:
        summary += f" · {extra}"
    return {"title": title, "summary": summary, "errors": errors, "counts": counts}


# ---------------------------------------------------------------- rate card

RATE_REQUIRED = ["Class", "Role", "Location", "Currency", "Day Rate"]


def upload_rate_card(db: Session, filename: str, content: bytes) -> dict:
    headers, rows = read_table(filename, content)
    cols = Columns(headers)
    missing = [c for c in RATE_REQUIRED if cols.find(c) is None]
    if missing:
        raise UploadRefused(
            "The rate card needs the columns Class, Role, Location, Currency and Day Rate "
            "(Valid From and Valid To are optional). "
            f"Missing: {', '.join(missing)}. Nothing was saved."
        )
    errors, seen, good = [], {}, []
    for rn, r in rows:
        klass, role = cell(cols.get(r, "Class")), cell(cols.get(r, "Role"))
        loc, cur = cell(cols.get(r, "Location")), cell(cols.get(r, "Currency")).upper()
        if not klass:
            errors.append({"row": rn, "reason": "Class is empty"})
            continue
        if not role:
            errors.append({"row": rn, "reason": "Role is empty"})
            continue
        if not loc:
            errors.append({"row": rn, "reason": "Location is empty"})
            continue
        if len(cur) != 3 or not cur.isalpha():
            errors.append({"row": rn, "reason": "Currency must be a 3-letter code such as GBP"})
            continue
        try:
            rate = parse_number(cols.get(r, "Day Rate"))
        except ValueError:
            rate = None
        if rate is None or rate <= 0:
            errors.append({"row": rn, "reason": "Day Rate must be a number above 0"})
            continue
        try:
            vf = parse_date(cols.get(r, "Valid From"))
        except ValueError:
            errors.append({"row": rn, "reason": "Valid From is not a date"})
            continue
        try:
            vt = parse_date(cols.get(r, "Valid To"))
        except ValueError:
            errors.append({"row": rn, "reason": "Valid To is not a date"})
            continue
        if vf and vt and vt < vf:
            errors.append({"row": rn, "reason": "Valid To is before Valid From"})
            continue
        key = (klass.lower(), role.lower(), loc.lower(), cur, vf)
        if key in seen:
            errors.append(
                {"row": rn, "reason": f"Same class, role, location, currency and Valid From as row {seen[key]}"}
            )
            continue
        # The location check comes after the duplicate check so a duplicate is named as such.
        if len(loc) > 20:
            errors.append({"row": rn, "reason": "Location is longer than 20 characters"})
            continue
        seen[key] = rn
        good.append((klass, role, loc, cur, rate, vf, vt))

    created = updated = unchanged = no_cost = 0
    for klass, role, loc, cur, rate, vf, vt in good:
        existing = db.scalar(
            select(RateCard).where(
                func.lower(RateCard.klass) == klass.lower(),
                func.lower(RateCard.role) == role.lower(),
                func.lower(RateCard.location) == loc.lower(),
                RateCard.currency == cur,
                RateCard.valid_from.is_(None) if vf is None else RateCard.valid_from == vf,
            )
        )
        if existing is None:
            existing = RateCard(klass=klass, role=role, location=loc, currency=cur, day_rate=rate, valid_from=vf, valid_to=vt)
            db.add(existing)
            created += 1
        elif existing.day_rate != rate or existing.valid_to != vt:
            existing.day_rate, existing.valid_to = rate, vt
            updated += 1
        else:
            unchanged += 1
        if existing.cost_per_day is None:
            no_cost += 1
    return _result(
        "Rate card uploaded",
        [("rows read", len(rows)), ("created", created), ("updated", updated), ("unchanged", unchanged),
         ("skipped", len(errors)), ("with no day cost yet", no_cost)],
        errors,
        rows=len(rows), created=created, updated=updated, unchanged=unchanged, skipped=len(errors), no_day_cost=no_cost,
    )


# ---------------------------------------------------------------- job-code map

JOBMAP_COLUMNS = ["Job", "Project", "Client", "SOW", "Work item code", "Budget group", "Description", "WBS", "CC", "AUC", "Day rate"]


def upload_job_map(db: Session, filename: str, content: bytes) -> dict:
    headers, rows = read_table(filename, content)
    cols = Columns(headers)
    missing = [c for c in ("Job", "SOW") if cols.find(c) is None]
    if missing:
        raise UploadRefused(
            f"Missing column(s): {', '.join(missing)}. Upload columns: {', '.join(JOBMAP_COLUMNS)}. Nothing was saved."
        )
    sows = {s.code.lower(): s for s in db.scalars(select(Sow))}
    errors, seen, good = [], {}, []
    for rn, r in rows:
        job = cell(cols.get(r, "Job"))
        project, client = cell(cols.get(r, "Project")), cell(cols.get(r, "Client"))
        sow_code = cell(cols.get(r, "SOW"))
        if not job:
            errors.append({"row": rn, "reason": "Job is empty"})
            continue
        sow = sows.get(sow_code.lower())
        if sow is None:
            errors.append({"row": rn, "reason": f"Unknown SOW '{sow_code}'" if sow_code else "SOW is empty"})
            continue
        if client:
            acc = resolve_account(db, client)
            if acc is None:
                errors.append({"row": rn, "reason": f"Unknown client '{client}': add it under Admin → Client names"})
                continue
            if acc.id != sow.account_id:
                errors.append({"row": rn, "reason": f"{sow.code} belongs to {sow.account.name}, not {acc.name}"})
                continue
        raw_rate = cols.get(r, "Day rate")
        try:
            rate = parse_number(raw_rate)
        except ValueError:
            errors.append({"row": rn, "reason": f"Day rate '{cell(raw_rate)}' is not a number"})
            continue
        if rate is not None and rate < 0:
            errors.append({"row": rn, "reason": "Day rate must be 0 or more"})
            continue
        key = (norm(job), norm(project), norm(client))
        if key in seen:
            errors.append({"row": rn, "reason": f"Same Job, Project and Client as row {seen[key]}"})
            continue
        seen[key] = rn
        good.append(
            dict(
                job=job, job_key=key[0], project=project, project_key=key[1], client=client, client_key=key[2],
                sow_id=sow.id, work_item_code=cell(cols.get(r, "Work item code")),
                budget_group=cell(cols.get(r, "Budget group")), description=cell(cols.get(r, "Description")),
                wbs=cell(cols.get(r, "WBS")), cc=cell(cols.get(r, "CC")), auc=cell(cols.get(r, "AUC")), day_rate=rate,
            )
        )
    new = updated = unchanged = 0
    for g in good:
        ex = db.scalar(
            select(JobCodeMap).where(
                JobCodeMap.job_key == g["job_key"],
                JobCodeMap.project_key == g["project_key"],
                JobCodeMap.client_key == g["client_key"],
            )
        )
        if ex is None:
            db.add(JobCodeMap(**g))
            new += 1
        elif any(getattr(ex, k) != v for k, v in g.items()):
            for k, v in g.items():
                setattr(ex, k, v)
            updated += 1
        else:
            unchanged += 1
    db.flush()
    mapped, held = remap_lines(db)
    parts = [("rows", len(rows)), ("new", new), ("updated", updated)]
    if unchanged:
        parts.append(("unchanged", unchanged))
    parts += [("skipped", len(errors)), ("timesheet lines mapped", mapped)]
    res = _result(
        "Job-code map uploaded", parts, errors,
        extra=f"{len(held)} held (month signed off or invoiced)",
        rows=len(rows), new=new, updated=updated, unchanged=unchanged, skipped=len(errors), mapped=mapped, held=len(held),
    )
    res["held"] = held
    return res


# ---------------------------------------------------------------- holidays


def upload_holidays(db: Session, filename: str, content: bytes) -> dict:
    headers, rows = read_table(filename, content)
    cols = Columns(headers)
    if any(cols.find(c) is None for c in ("Location", "Date", "Name")):
        raise UploadRefused("Expected columns Location, Date and Name. Nothing was saved.")
    locations = {loc.lower(): loc for loc in db.scalars(select(Employee.location).distinct())}
    errors, seen, good = [], {}, []
    for rn, r in rows:
        loc_raw, name = cell(cols.get(r, "Location")), cell(cols.get(r, "Name"))
        raw_date = cols.get(r, "Date")
        if not loc_raw:
            errors.append({"row": rn, "reason": "Location is missing"})
            continue
        loc = locations.get(loc_raw.lower())
        if loc is None:
            known = " and ".join(sorted(locations.values()))
            errors.append({"row": rn, "reason": f"{loc_raw} has no employees; holidays are kept for {known}"})
            continue
        try:
            d = parse_date(raw_date)
        except ValueError:
            errors.append({"row": rn, "reason": f"'{cell(raw_date)}' is not a date"})
            continue
        if d is None:
            errors.append({"row": rn, "reason": "Date is missing"})
            continue
        if not name:
            errors.append({"row": rn, "reason": "Name is missing"})
            continue
        if len(name) > 100:
            errors.append({"row": rn, "reason": "Name is longer than 100 characters"})
            continue
        key = (loc, d)
        if key in seen:
            errors.append({"row": rn, "reason": f"Same location and date as row {seen[key]}"})
            continue
        seen[key] = rn
        good.append((loc, d, name))
    new = updated = unchanged = 0
    for loc, d, name in good:
        ex = db.scalar(select(Holiday).where(Holiday.location == loc, Holiday.date == d))
        if ex is None:
            db.add(Holiday(location=loc, date=d, name=name))
            new += 1
        elif ex.name != name:
            ex.name = name
            updated += 1
        else:
            unchanged += 1
    parts = [("rows", len(rows)), ("new", new), ("updated", updated)]
    if unchanged:
        parts.append(("unchanged", unchanged))
    parts.append(("skipped", len(errors)))
    return _result("Holidays uploaded", parts, errors,
                   rows=len(rows), new=new, updated=updated, unchanged=unchanged, skipped=len(errors))


# ---------------------------------------------------------------- leave


def _holiday_map(db: Session) -> dict[tuple[str, date], str]:
    return {(h.location, h.date): h.name for h in db.scalars(select(Holiday))}


def working_days(start: date, end: date, location: str, holidays: dict) -> list[date]:
    out, d = [], start
    while d <= end:
        if d.weekday() < 5 and (location, d) not in holidays:
            out.append(d)
        d += timedelta(days=1)
    return out


def upload_leave(db: Session, filename: str, content: bytes) -> dict:
    headers, rows = read_table(filename, content)
    cols = Columns(headers)
    has_emp = cols.find("Employee ID", "Emp ID", "Employee Code", "Zoho ID", "Email") is not None
    has_date = cols.find("Date") is not None or (cols.find("From") is not None and cols.find("To") is not None)
    if not (has_emp and has_date):
        raise UploadRefused(
            "Expected columns Employee ID (or Zoho ID or Email) and Date (or From and To), "
            "with optional Days and Leave Type. Nothing was saved."
        )
    emps = list(db.scalars(select(Employee)))
    by_code = {e.code.lower(): e for e in emps}
    by_zoho = {e.zoho_id.lower(): e for e in emps if e.zoho_id}
    by_email = {e.email.lower(): e for e in emps if e.email}
    holidays = _holiday_map(db)
    errors, seen, good = [], {}, []
    for rn, r in rows:
        code = cell(cols.get(r, "Employee ID", "Emp ID", "Employee Code"))
        zoho, email = cell(cols.get(r, "Zoho ID")), cell(cols.get(r, "Email"))
        ident = code or zoho or email
        emp = by_code.get(code.lower()) if code else by_zoho.get(zoho.lower()) if zoho else by_email.get(email.lower())
        if not ident:
            errors.append({"row": rn, "reason": "No Employee ID, Zoho ID or Email"})
            continue
        if emp is None:
            errors.append({"row": rn, "reason": f"Unknown employee '{ident}'"})
            continue
        if not emp.active:
            errors.append({"row": rn, "reason": f"{emp.code} {emp.name} is inactive"})
            continue
        ltype = cell(cols.get(r, "Leave Type", "Type")) or "Annual"
        if len(ltype) > 30:
            errors.append({"row": rn, "reason": "Leave type is longer than 30 characters"})
            continue
        raw_days = cols.get(r, "Days")
        try:
            days = parse_number(raw_days)
        except ValueError:
            errors.append({"row": rn, "reason": f"Days '{cell(raw_days)}' is not a number"})
            continue
        try:
            single = parse_date(cols.get(r, "Date"))
            frm, to = parse_date(cols.get(r, "From")), parse_date(cols.get(r, "To"))
        except ValueError as e:
            errors.append({"row": rn, "reason": f"'{e}' is not a date"})
            continue
        if single is None and frm and not to:
            single = frm
        if single is not None:
            if single.weekday() >= 5:
                errors.append({"row": rn, "reason": f"{_fmt(single)} is a weekend"})
                continue
            hol = holidays.get((emp.location, single))
            if hol:
                errors.append({"row": rn, "reason": f"{_fmt(single)} is a public holiday in {emp.location} ({hol})"})
                continue
            days = 1.0 if days is None else days
            if days > 1:
                errors.append({"row": rn, "reason": "A single date cannot have more than 1 day"})
                continue
            if days <= 0:
                errors.append({"row": rn, "reason": "Days must be above 0"})
                continue
            entries = [(single, days)]
        elif frm and to:
            if to < frm:
                errors.append({"row": rn, "reason": "To is before From"})
                continue
            if (to - frm).days + 1 > 31:
                errors.append({"row": rn, "reason": "The range is longer than 31 days"})
                continue
            wd = working_days(frm, to, emp.location, holidays)
            if not wd:
                errors.append({"row": rn, "reason": "The range has no working days"})
                continue
            if days is not None and abs(days - len(wd)) > 1e-9:
                errors.append(
                    {"row": rn, "reason": f"Days {days:g} does not match the {len(wd)} working days from {_fmt(frm)} to {_fmt(to)}"}
                )
                continue
            entries = [(d, 1.0) for d in wd]
        else:
            errors.append({"row": rn, "reason": "No Date (or From and To)"})
            continue
        clash = next((seen[(emp.id, d)] for d, _ in entries if (emp.id, d) in seen), None)
        if clash:
            errors.append({"row": rn, "reason": f"Same employee and date as row {clash}"})
            continue
        for d, n in entries:
            seen[(emp.id, d)] = rn
            good.append((emp, d, n, ltype))
    new = updated = unchanged = 0
    for emp, d, n, ltype in good:
        ex = db.scalar(select(Leave).where(Leave.employee_id == emp.id, Leave.date == d))
        if ex is None:
            db.add(Leave(employee_id=emp.id, date=d, days=n, type=ltype))
            new += 1
        elif ex.days != n or ex.type != ltype:
            ex.days, ex.type = n, ltype
            updated += 1
        else:
            unchanged += 1
    parts = [("rows", len(rows)), ("new", new), ("updated", updated)]
    if unchanged:
        parts.append(("unchanged", unchanged))
    parts.append(("skipped", len(errors)))
    return _result("Leave uploaded", parts, errors,
                   rows=len(rows), new=new, updated=updated, unchanged=unchanged, skipped=len(errors))


