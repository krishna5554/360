"""Map timesheet lines to SOWs through the job-code map."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import Account, ClientAlias, JobCodeMap, Sow, TimesheetLine
from .locks import locked_status
from .tabular import norm


def resolve_account(db: Session, name: str) -> Account | None:
    if not name:
        return None
    acc = db.scalar(select(Account).where(func.lower(Account.name) == name.strip().lower()))
    if acc:
        return acc
    alias = db.scalar(select(ClientAlias).where(ClientAlias.alias_key == norm(name)))
    return alias.account if alias else None


class Matcher:
    """Pick the most specific job-code map row for a line (job, project, client)."""

    def __init__(self, db: Session):
        self.db = db
        self.by_job: dict[str, list[JobCodeMap]] = {}
        for m in db.scalars(select(JobCodeMap)):
            self.by_job.setdefault(m.job_key, []).append(m)
        self._acc_cache: dict[str, int | None] = {}

    def account_id(self, client: str) -> int | None:
        k = norm(client)
        if k not in self._acc_cache:
            acc = resolve_account(self.db, client)
            self._acc_cache[k] = acc.id if acc else None
        return self._acc_cache[k]

    def match(self, job: str, project: str = "", client: str = "") -> JobCodeMap | None:
        best, best_score = None, -1
        line_acc = self.account_id(client) if client else None
        for m in self.by_job.get(norm(job), []):
            score = 0
            if m.project_key:
                if m.project_key != norm(project):
                    continue
                score += 1
            if m.client_key:
                if client and self.account_id(m.client) != line_acc:
                    continue
                score += 1
            if score > best_score:
                best, best_score = m, score
        return best


def remap_lines(db: Session, lines=None) -> tuple[int, list[dict]]:
    """Re-tag timesheet lines with their SOW. Lines in signed-off months are held, not changed."""
    matcher = Matcher(db)
    mapped, held = 0, []
    sow_acc = {s.id: s.account_id for s in db.scalars(select(Sow))}
    lines = lines if lines is not None else db.scalars(select(TimesheetLine)).all()
    for line in lines:
        m = matcher.match(line.job_code, line.project, line.client)
        new_sow = m.sow_id if m else None
        accounts = {sow_acc.get(line.sow_id), sow_acc.get(new_sow)} - {None}
        locked = any(locked_status(db, a, line.month) for a in accounts)
        if new_sow == line.sow_id:
            if not locked:
                line.job_map_id = m.id if m else None  # same SOW: only the rate source changes
            continue
        if locked:
            held.append({"staff": line.staff_name, "job": line.job_code, "date": line.date.isoformat()})
            continue
        if new_sow != line.sow_id:
            mapped += 1
        line.sow_id, line.job_map_id = new_sow, (m.id if m else None)
    db.flush()
    return mapped, held
