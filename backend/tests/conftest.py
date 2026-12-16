import os
import sys
import tempfile
from pathlib import Path

import pytest

_tmp = tempfile.mkdtemp(prefix="p360-test-")
os.environ["P360_DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["P360_DATA_DIR"] = _tmp
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient

from app.db import SessionLocal, engine
from app.main import app
from app.seed import reset

SAMPLES = Path(__file__).resolve().parents[2] / "samples"
PASSWORD = "Project360!"


def fresh_demo():
    with SessionLocal() as db:
        reset(engine, db)


class Api:
    """A signed-in test client: api.get/post/upload with the user's token."""

    def __init__(self, client: TestClient, email: str):
        self.client = client
        r = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
        assert r.status_code == 200, r.text
        self.user = r.json()["user"]
        self.h = {"Authorization": f"Bearer {r.json()['token']}"}

    def get(self, url, **kw):
        return self.client.get(url, headers=self.h, **kw)

    def post(self, url, json=None):
        return self.client.post(url, headers=self.h, json=json or {})

    def put(self, url, json):
        return self.client.put(url, headers=self.h, json=json)

    def upload_bytes(self, url, name, text):
        return self.client.post(url, headers=self.h, files={"file": (name, text.encode())})

    def upload(self, url, name):
        with open(SAMPLES / name, "rb") as f:
            return self.client.post(url, headers=self.h, files={"file": (name, f.read())})


@pytest.fixture(scope="module")
def client():
    fresh_demo()
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def login(client):
    cache = {}

    def _login(who: str) -> Api:
        if who not in cache:
            cache[who] = Api(client, f"{who}@sandhata.com")
        return cache[who]

    return _login
