from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Reconciliation


def locked_status(db: Session, account_id: int, month: str) -> str | None:
    """Return the sign-off status if the account's month is signed off (past Draft), else None."""
    rec = db.scalar(
        select(Reconciliation).where(Reconciliation.account_id == account_id, Reconciliation.month == month)
    )
    if rec and rec.status != "Draft":
        return rec.status
    return None
