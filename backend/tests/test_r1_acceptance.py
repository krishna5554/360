"""Release 1 acceptance: R1-01 to R1-29, run in order on one fresh demo database,
exactly as Tester 1 ran them. Each assertion matches the test-case doc's Expected line."""

from sqlalchemy import func, select

from app.db import SessionLocal
from app.models import Holiday, JobCodeMap, Leave, RateCard, TimesheetLine
from conftest import Api


def count(model):
    with SessionLocal() as db:
        return db.scalar(select(func.count()).select_from(model))


def reasons(res):
    return [(e["row"], e["reason"]) for e in res["errors"]]


def test_r1_01_admin_adds_a_user(login):
    admin = login("admin")
    users = admin.get("/api/users").json()
    assert len(users) == 8 and all(u["active"] for u in users)
    r = admin.post("/api/users", {"name": "Test User One", "email": "tester1@sandhata.com", "role": "pmo",
                                  "title": "SOW Lead", "password": "Tester1-pass", "active": True})
    assert r.status_code == 201, r.text
    row = next(u for u in admin.get("/api/users").json() if u["email"] == "tester1@sandhata.com")
    assert (row["name"], row["role"], row["title"], row["active"]) == ("Test User One", "pmo", "SOW Lead", True)


def test_r1_02_menu_follows_role(login):
    sales = login("sales")
    assert sales.get("/api/timesheets", params={"month": "2026-12"}).status_code == 403
    assert sales.get("/api/invoicing/queue").status_code == 403
    dash = sales.get("/api/dashboard").json()
    assert dash["financials"] is None
    assert dash["open_pipeline"] == 945_300 and dash["win_rate"] == 75.0


def test_r1_03_rate_card_upload_then_again(login):
    fin = login("finance")
    r = fin.upload("/api/admin/rate-card/upload", "01_rate_card_valid.xlsx").json()
    assert r["summary"] == "12 rows read · 12 created · 0 updated · 0 unchanged · 0 skipped · 12 with no day cost yet"
    before = count(RateCard)
    r = fin.upload("/api/admin/rate-card/upload", "01_rate_card_valid.xlsx").json()
    assert r["counts"]["unchanged"] == 12 and r["counts"]["created"] == 0
    assert count(RateCard) == before


def test_r1_04_rate_card_bad_rows(login):
    r = login("finance").upload("/api/admin/rate-card/upload", "01_rate_card_bad_rows.csv").json()
    assert r["counts"]["created"] == 1 and r["counts"]["skipped"] == 9
    assert reasons(r) == [
        (2, "Class is empty"),
        (3, "Role is empty"),
        (4, "Currency must be a 3-letter code such as GBP"),
        (5, "Day Rate must be a number above 0"),
        (6, "Day Rate must be a number above 0"),
        (7, "Valid From is not a date"),
        (8, "Valid To is before Valid From"),
        (10, "Same class, role, location, currency and Valid From as row 9"),
        (11, "Location is longer than 20 characters"),
    ]


def test_r1_05_wrong_rate_card_refused(login):
    before = count(RateCard)
    r = login("finance").upload("/api/admin/rate-card/upload", "01_rate_card_wrong_header.xlsx")
    assert r.status_code == 400
    assert r.json()["detail"].startswith("The rate card needs the columns Class, Role, Location, Currency and Day Rate")
    assert "Missing: Role, Location, Currency, Day Rate." in r.json()["detail"]
    assert count(RateCard) == before


def test_r1_06_fx_rates_listed(login):
    fin = login("finance")
    assert {f["currency"] for f in fin.get("/api/admin/fx-rates").json()} >= {"GBP", "USD", "EUR", "INR"}
    assert fin.post("/api/admin/fx-rates", {"currency": "AUD", "rate_to_gbp": 0.52, "valid_from": "2026-12-01"}).status_code == 201


def test_r1_07_add_employees_with_day_costs(login):
    pmo = login("sowlead")
    for code, name, desig, loc, cost, email, active in [
        ("TST1001", "Asha Menon", "Integration Developer", "India", 90, "asha.menon@sandhata.com", True),
        ("TST1002", "Ben Carter", "Integration Architect", "UK", 480, "ben.carter@sandhata.com", True),
        ("TST1003", "Chitra Rao", "Test Engineer", "India", 70, "chitra.rao@sandhata.com", True),
        ("TST1004", "Deepa Shah", "Release Coordinator", "India", 75, "deepa.shah@sandhata.com", False),
    ]:
        r = pmo.post("/api/admin/employees", {"code": code, "name": name, "designation": desig, "location": loc,
                                              "cost_per_day": cost, "email": email, "active": active})
        assert r.status_code == 201, r.text
    emps = {e["code"]: e for e in pmo.get("/api/admin/employees").json()}
    assert {"TST1001", "TST1002", "TST1003", "TST1004"} <= set(emps)
    assert emps["TST1004"]["active"] is False and emps["TST1001"]["cost_per_day"] == 90


def test_r1_08_client_names_duplicate_refused(login):
    pmo = login("sowlead")
    accounts = {a["name"]: a["id"] for a in pmo.get("/api/accounts").json()}
    for alias, acc in [("Vertex Group", "Vertex Telecom UK"), ("VXS", "Vertex Telecom UK"), ("Northbridge", "Northbridge Bank")]:
        assert pmo.post("/api/admin/client-names", {"alias": alias, "account_id": accounts[acc]}).status_code == 201
    r = pmo.post("/api/admin/client-names", {"alias": "vertex group", "account_id": accounts["Northbridge Bank"]})
    assert r.status_code == 409
    assert r.json()["detail"] == "'Vertex Group' is already a client name for Vertex Telecom UK"


def test_r1_09_upload_job_code_map(login):
    r = login("sowlead").upload("/api/job-codes/upload", "03_job_code_map_valid.xlsx").json()
    c = r["counts"]
    assert (c["rows"], c["new"], c["updated"], c["skipped"], c["held"]) == (6, 5, 1, 0, 1)
    assert r["held"] == [{"staff": "Arjun Das", "job": "VX-INFRA-SUPPORT", "date": "2026-11-27"}]
    assert "1 held (month signed off or invoiced)" in r["summary"]


def test_r1_10_job_code_bad_rows(login):
    r = login("sowlead").upload("/api/job-codes/upload", "03_job_code_map_bad_rows.xlsx").json()
    assert r["counts"]["new"] == 1 and r["counts"]["skipped"] == 7
    assert reasons(r) == [
        (2, "Job is empty"),
        (3, "Unknown SOW 'SOW-XXXX-2026-9999'"),
        (4, "Unknown client 'Acme Widgets': add it under Admin → Client names"),
        (5, "SOW-VRTX-2026-0001 belongs to Vertex Telecom UK, not Northbridge Bank"),
        (6, "Day rate 'abc' is not a number"),
        (7, "Day rate must be 0 or more"),
        (9, "Same Job, Project and Client as row 8"),
    ]


def test_r1_11_wrong_job_code_file_refused(login):
    before = count(JobCodeMap)
    r = login("sowlead").upload("/api/job-codes/upload", "03_job_code_map_wrong_header.csv")
    assert r.status_code == 400 and r.json()["detail"].startswith("Missing column(s): SOW")
    assert count(JobCodeMap) == before


def test_r1_12_upload_holidays(login):
    r = login("sowlead").upload("/api/holidays/upload", "04_holidays_valid.csv").json()
    assert r["summary"] == "5 rows · 4 new · 1 updated · 0 skipped"


def test_r1_13_holiday_bad_rows_and_wrong_file(login):
    pmo = login("sowlead")
    r = pmo.upload("/api/holidays/upload", "04_holidays_bad_rows.xlsx").json()
    assert (r["counts"]["rows"], r["counts"]["new"], r["counts"]["skipped"]) == (7, 1, 6)
    # Bug 3: every bad row is returned, not just the first three.
    assert reasons(r) == [
        (2, "USA has no employees; holidays are kept for India and UK"),
        (3, "Location is missing"),
        (4, "Date is missing"),
        (5, "'31/02/2027' is not a date"),
        (7, "Same location and date as row 6"),
        (8, "Name is longer than 100 characters"),
    ]
    before = count(Holiday)
    r = pmo.upload("/api/holidays/upload", "04_holidays_wrong_header.csv")
    assert r.status_code == 400 and r.json()["detail"].startswith("Expected columns Location, Date and Name.")
    assert count(Holiday) == before


def test_r1_14_upload_leave(login):
    r = login("sowlead").upload("/api/leave/upload", "05_leaves_valid.xlsx").json()
    assert r["summary"] == "5 rows · 10 new · 0 updated · 0 skipped"


def test_r1_15_leave_bad_rows_wrong_file_and_lists(login):
    pmo = login("sowlead")
    r = pmo.upload("/api/leave/upload", "05_leaves_bad_rows.csv").json()
    assert (r["counts"]["rows"], r["counts"]["new"], r["counts"]["skipped"]) == (13, 1, 12)
    assert reasons(r) == [
        (2, "19 Dec 2026 is a weekend"),
        (3, "25 Dec 2026 is a public holiday in India (Christmas)"),
        (4, "Unknown employee 'TST1098'"),
        (5, "TST1004 Deepa Shah is inactive"),
        (6, "A single date cannot have more than 1 day"),
        (7, "To is before From"),
        (8, "The range is longer than 31 days"),
        (9, "Days 3 does not match the 5 working days from 04 Jan 2027 to 08 Jan 2027"),
        (10, "Days 'half' is not a number"),
        (12, "Same employee and date as row 11"),
        (13, "No Date (or From and To)"),
        (14, "Leave type is longer than 30 characters"),
    ]
    before = count(Leave)
    r = pmo.upload("/api/leave/upload", "05_leaves_wrong_header.csv")
    assert r.status_code == 400
    assert r.json()["detail"].startswith("Expected columns Employee ID (or Zoho ID or Email) and Date (or From and To)")
    assert count(Leave) == before
    hol = pmo.get("/api/holidays").json()
    assert any(h["date"] == "2027-01-26" and h["name"] == "Republic Day" for h in hol)
    dec = pmo.get("/api/leave", params={"month": "2026-12"}).json()
    assert {lv["code"] for lv in dec} >= {"TST1001", "TST1002", "TST1003"}
    assert not any(lv["code"] == "TST1002" and lv["date"] == "2026-12-28" for lv in dec)  # UK holiday skipped


def test_r1_16_ctr_long(login):
    r = login("sowlead").upload("/api/timesheets/upload", "07_ctr_hours_long_valid.csv").json()
    assert r["title"] == "CTR uploaded"
    assert r["summary"] == "9 lines · 9 new · 0 updated · 1 with unknown staff (TST1099)"


def test_r1_17_ctr_wide(login):
    r = login("sowlead").upload("/api/timesheets/upload", "07_ctr_hours_wide_valid.xlsx").json()
    assert r["summary"] == "8 lines · 8 new · 0 updated · 0 with unknown staff"


def test_r1_18_bad_date_and_wrong_ctr_refused(login):
    pmo = login("sowlead")
    before = count(TimesheetLine)
    r = pmo.upload("/api/timesheets/upload", "07_ctr_hours_bad_date.csv")
    assert r.status_code == 400 and "Unrecognised date: 2026-12-32" in r.json()["detail"]
    r = pmo.upload("/api/timesheets/upload", "07_ctr_hours_wrong_header.csv")
    assert r.status_code == 400
    assert r.json()["detail"].startswith("No timesheet rows found. Expected columns like Staff Name, Employee ID")
    assert count(TimesheetLine) == before


def test_r1_19_timelog(login):
    r = login("sowlead").upload("/api/timesheets/upload", "08_timelog_valid.csv").json()
    assert r["title"] == "Timelog uploaded"
    assert r["summary"].startswith(
        "3 people · 5 job lines · 11.00 days (Approved 9.50, Pending 0.50, Not Submitted 1.00) · "
        "07 Dec 2026 to 11 Dec 2026 · Northbridge Bank, Vertex Telecom UK · 1 rows skipped"
    )
    assert reasons(r) == [(8, "Totals row")]


def test_r1_20_timelog_bad_rows(login):
    r = login("sowlead").upload("/api/timesheets/upload", "08_timelog_bad_rows.csv").json()
    c = r["counts"]
    assert (c["people"], c["days"], c["skipped"], c["unknown_staff_lines"]) == (2, 2, 5, 1)
    assert reasons(r) == [
        (4, "No Status"),
        (5, "'x' on 10-Dec-2026 is not a number"),
        (6, "No days logged"),
        (7, "No Emp ID"),
        (8, "Totals row"),
    ]


def test_r1_21_hours_not_days_refused(login):
    before = count(TimesheetLine)
    r = login("sowlead").upload("/api/timesheets/upload", "08_timelog_hours_not_days.csv")
    assert r.status_code == 400
    assert r.json()["detail"].startswith("Row 2: TST1003 has 8 on 14-Dec-2026. The values look like hours, not days")
    assert count(TimesheetLine) == before


def test_r1_22_signed_off_month_and_no_day_columns(login):
    pmo = login("sowlead")
    before = count(TimesheetLine)
    r = pmo.upload("/api/timesheets/upload", "08_timelog_signed_off_month.csv")
    assert r.status_code == 400
    assert r.json()["detail"] == (
        "November 2026 is signed off for Vertex Telecom UK (SOW Lead Reviewed); reopen it first. Nothing was uploaded."
    )
    r = pmo.upload("/api/timesheets/upload", "08_timelog_no_day_columns.csv")
    assert r.status_code == 400
    assert r.json()["detail"].startswith("The timelog file has no day columns (headers like 01-Dec-2026).")
    assert count(TimesheetLine) == before


def test_r1_23_december_list_shows_uploads(login):
    rows = {r["code"]: r for r in login("sowlead").get("/api/timesheets", params={"month": "2026-12"}).json()["rows"]}
    for code in ("TST1001", "TST1002", "TST1003"):
        assert rows[code]["days"] > 0 and "Unmapped" not in rows[code]["sows"]
    assert rows["TST1001"]["not_approved"] == 0.5
    assert rows["TST1002"]["not_approved"] == 1
    assert rows["TST1001"]["sows"] == ["SOW-VRTX-2026-0004"]


def test_r1_24_finance_cannot_upload(login):
    fin = login("finance")
    before = count(TimesheetLine)
    r = fin.upload("/api/timesheets/upload", "07_ctr_hours_long_valid.csv")
    assert r.status_code == 403 and r.json()["detail"] == "Requires role: pmo"
    assert count(TimesheetLine) == before
    assert fin.upload("/api/job-codes/upload", "03_job_code_map_valid.xlsx").status_code == 403
    assert len(fin.get("/api/job-codes").json()) > 0


def _vertex_id(api):
    return next(a["id"] for a in api.get("/api/accounts").json() if a["name"] == "Vertex Telecom UK")


def test_r1_25_build_december_and_panel_refreshes(login):
    pmo = login("sowlead")
    r = pmo.post("/api/recon/build", {"account_id": _vertex_id(pmo), "month": "2026-12"})
    assert r.status_code == 200, r.text
    rec = r.json()
    assert rec["status"] == "Draft" and rec["next_status"] == "SOW Lead Reviewed"
    s = rec["snapshot"]
    assert s["forecast"] == 108 and s["actual"] > 0 and s["invoiceable"] > 0 and s["exception_count"] > 0
    # Bug 1: the build response and a fresh read carry the same, current figures.
    again = pmo.get(f"/api/recon/{rec['id']}").json()
    assert again["snapshot"] == s and again["built_at"] == rec["built_at"]


def _dec(api):
    return next(r for r in api.get("/api/recon").json() if r["account"] == "Vertex Telecom UK" and r["month"] == "2026-12")


def test_r1_26_exceptions_show_uploaded_people(login):
    pmo = login("sowlead")
    ex = pmo.get(f"/api/recon/{_dec(pmo)['id']}").json()["snapshot"]["exceptions"]
    assert [p["staff"] for p in ex["not_on_roster"]] == ["Asha Menon", "Ben Carter", "Dev Kapoor"]
    assert [p["code"] for p in ex["not_on_roster"]] == ["TST1001", "TST1002", "TST1099"]
    na = {(p["staff"], p["status"]): p["days"] for p in ex["not_approved"]}
    assert na == {("Ben Carter", "Not Submitted"): 1, ("Asha Menon", "Pending"): 0.5}
    # Known issue 6 is fixed: job-code day rates count, so Ben and Asha are not listed as having no rate.
    assert not any(p["staff"] in ("Ben Carter", "Asha Menon") for p in ex["no_rate"])


def test_r1_27_three_signoff_levels(login):
    sow, pmolead, pmohead = login("sowlead"), login("pmolead"), login("pmohead")
    rid = _dec(sow)["id"]
    r = sow.post(f"/api/recon/{rid}/signoff", {"comment": "Figures checked"})
    assert r.json()["status"] == "SOW Lead Reviewed"
    r = sow.post(f"/api/recon/{rid}/signoff")
    assert r.status_code == 403 and r.json()["detail"] == "'PMO Lead Reviewed' must be done by: PMO Lead, PMO Head"
    r = pmolead.post(f"/api/recon/{rid}/signoff").json()
    assert r["status"] == "PMO Lead Reviewed" and r["next_titles"] == ["PMO Head"]
    r = pmohead.post(f"/api/recon/{rid}/signoff").json()
    assert r["status"] == "Approved"
    assert [v["status"] for v in r["reviews"]] == ["SOW Lead Reviewed", "PMO Lead Reviewed", "Approved"]


def test_r1_28_approved_month_locked(login):
    head = login("pmohead")
    before = count(TimesheetLine)
    r = head.upload("/api/timesheets/upload", "08_timelog_valid.csv")
    assert r.status_code == 400
    assert r.json()["detail"] == (
        "December 2026 is signed off for Vertex Telecom UK (Approved); reopen it first. Nothing was uploaded."
    )
    assert count(TimesheetLine) == before
    r = head.post("/api/recon/build", {"account_id": _vertex_id(head), "month": "2026-12"})
    assert r.status_code == 409


def test_r1_29_audit_log(client):
    admin = Api(client, "admin@sandhata.com")  # signs in now, as the tester did
    log = admin.get("/api/admin/audit").json()
    assert log[0]["action"] == "login" and log[0]["user"] == "System Admin"
    actions = [(a["user"], a["action"], a["entity"]) for a in log]
    assert ("Meera Iyer", "review", "Reconciliation") in actions
    assert ("Priya Nair", "build", "Reconciliation") in actions
    statuses = [a["detail"].get("status") for a in log if a["action"] == "review"]
    assert statuses[:3] == ["Approved", "PMO Lead Reviewed", "SOW Lead Reviewed"]
    uploads = [a for a in log if a["action"] == "upload"]
    assert any(a["detail"]["file"] == "08_timelog_valid.csv" and a["detail"]["days"] == 11 for a in uploads)
    assert any(a["entity"] == "Client name" and a["detail"]["alias"] == "VXS" for a in log)
    assert any(a["entity"] == "Employee" and a["detail"]["code"] == "TST1004" for a in log)
    stamps = [a["at"] for a in log]
    assert stamps == sorted(stamps, reverse=True)
