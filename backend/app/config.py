import os
from datetime import date
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("P360_DATA_DIR", BASE_DIR / "data"))
DATABASE_URL = os.environ.get("P360_DATABASE_URL", f"sqlite:///{DATA_DIR / 'p360.db'}")
SECRET_KEY = os.environ.get("P360_SECRET_KEY", "dev-only-secret-change-me-in-production-0123456789")
TOKEN_HOURS = 12
DEMO_PASSWORD = "Project360!"
# The demo data loads timesheets up to the day before this date.
DEMO_AS_OF = date.fromisoformat(os.environ.get("P360_DEMO_AS_OF", "2026-12-15"))
MOCK_INTEGRATIONS = True
