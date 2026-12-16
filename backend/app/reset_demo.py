"""python -m app.reset_demo : wipe the database and load fresh invented demo data."""

from .db import SessionLocal, engine
from .seed import reset

if __name__ == "__main__":
    with SessionLocal() as db:
        reset(engine, db)
    print("Demo data reset.")
