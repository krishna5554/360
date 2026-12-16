from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..audit import audit
from ..models import User
from ..services.tabular import UploadRefused

MAX_UPLOAD_BYTES = 10 * 1024 * 1024


async def run_upload(db: Session, user: User, entity: str, file: UploadFile, fn) -> dict:
    content = await file.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "The file is larger than 10 MB.")
    try:
        res = fn(db, file.filename, content)
    except UploadRefused as e:
        db.rollback()
        audit(db, user, "upload refused", entity, file=file.filename, reason=str(e))
        db.commit()
        raise HTTPException(400, str(e))
    except Exception:
        db.rollback()
        raise
    detail = res.pop("audit", None) or res.get("counts", {})
    audit(db, user, "upload", entity, file=file.filename, **detail)
    db.commit()
    return res
