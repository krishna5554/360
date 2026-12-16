"""Rules beyond the R1 script: security, idempotency, reopen and rebuild."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from conftest import Api, fresh_demo


@pytest.fixture()
def c():
    fresh_demo()
    with TestClient(app) as client:
        yield client


def test_requires_sign_in(c):
    assert c.get("/api/dashboard").status_code == 401
    assert c.get("/api/dashboard", headers={"Authorization": "Bearer nonsense"}).status_code == 401


def test_wrong_password_refused(c):
    r = c.post("/api/auth/login", json={"email": "admin@sandhata.com", "password": "nope"})
    assert r.status_code == 401


def test_only_admin_manages_users(c):
    assert Api(c, "finance@sandhata.com").get("/api/users").status_code == 403


def test_inactive_user_cannot_sign_in(c):
    admin = Api(c, "admin@sandhata.com")
    uid = next(u["id"] for u in admin.get("/api/users").json() if u["email"] == "sales@sandhata.com")
    r = admin.put(f"/api/users/{uid}", {"name": "Emma Collins", "email": "sales@sandhata.com", "role": "sales",
                                       "title": "Sales Director", "active": False})
    assert r.status_code == 200
    assert c.post("/api/auth/login", json={"email": "sales@sandhata.com", "password": "Project360!"}).status_code == 403


def test_duplicate_user_email_refused(c):
    admin = Api(c, "admin@sandhata.com")
    r = admin.post("/api/users", {"name": "X", "email": "SALES@sandhata.com", "role": "sales", "password": "longenough"})
    assert r.status_code == 409


def test_ctr_reupload_is_idempotent(c):
    pmo = Api(c, "sowlead@sandhata.com")
    first = pmo.upload("/api/timesheets/upload", "07_ctr_hours_long_valid.csv").json()
    again = pmo.upload("/api/timesheets/upload", "07_ctr_hours_long_valid.csv").json()
    assert first["counts"]["new"] == 9
    assert again["counts"]["new"] == 0 and again["counts"]["unchanged"] == 9


def test_reopen_then_rebuild_shows_new_figures(c):
    pmo, head = Api(c, "sowlead@sandhata.com"), Api(c, "pmohead@sandhata.com")
    nov = next(r for r in pmo.get("/api/recon").json() if r["account"] == "Vertex Telecom UK" and r["month"] == "2026-11")
    assert pmo.post(f"/api/recon/{nov['id']}/reopen").status_code == 403
    assert head.post(f"/api/recon/{nov['id']}/reopen", {"comment": "late timesheets"}).json()["status"] == "Draft"
    before = pmo.get(f"/api/recon/{nov['id']}").json()["snapshot"]["actual"]
    sow_id = next(s["id"] for s in pmo.get("/api/sows").json() if s["code"] == "SOW-VRTX-2026-0001")
    assert pmo.post("/api/job-codes", {"job": "VX-INFRA-SUPPORT", "sow_id": sow_id, "day_rate": 400}).status_code == 201
    after = pmo.post("/api/recon/build", {"account_id": nov["account_id"], "month": "2026-11"}).json()
    assert after["snapshot"]["actual"] > before
    assert pmo.get(f"/api/recon/{nov['id']}").json()["snapshot"]["actual"] == after["snapshot"]["actual"]


def test_signoff_needs_pmo_role(c):
    fin = Api(c, "finance@sandhata.com")
    rid = fin.get("/api/recon").json()[0]["id"]
    assert fin.post(f"/api/recon/{rid}/signoff").status_code == 403


def test_sales_dashboard_has_no_financials(c):
    assert Api(c, "sales@sandhata.com").get("/api/dashboard").json()["financials"] is None
    assert Api(c, "cfo@sandhata.com").get("/api/dashboard").json()["financials"] is not None
