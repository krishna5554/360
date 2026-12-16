from datetime import datetime

from sqlalchemy.orm import Session

from .models import AuditLog, User


def audit(db: Session, user: User | None, action: str, entity: str, entity_id=None, **detail):
    db.add(
        AuditLog(
            at=datetime.now(),
            user_id=user.id if user else None,
            action=action,
            entity=entity,
            entity_id=entity_id,
            detail=detail,
        )
    )
