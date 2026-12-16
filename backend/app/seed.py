"""Invented demo data. Every name, client, code and figure here is made up."""

from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session

from . import config
from .db import Base
from .models import (
    Account,
    AuditLog,
    BillingEntity,
    Budget,
    Deal,
    Employee,
    FxRate,
    Holiday,
    JobCodeMap,
    Leave,
    RateCard,
    ReconReview,
    RosterEntry,
    Sow,
    TimesheetLine,
    User,
)
from .security import hash_password
from .services.tabular import norm

USERS = [
    ("Anil Kumar", "pmolead@sandhata.com", "pmo", "PMO Lead", "+919000010003"),
    ("Chief Financial Officer", "cfo@sandhata.com", "management", "CFO", ""),
    ("Emma Collins", "sales@sandhata.com", "sales", "Sales Director", "+447700900101"),
    ("James Walker", "finance@sandhata.com", "finance", "Finance Manager", "+447700900102"),
    ("Meera Iyer", "pmohead@sandhata.com", "pmo", "PMO Head", "+919000010004"),
    ("Priya Nair", "sowlead@sandhata.com", "pmo", "SOW Lead", "+919000010002"),
    ("Ravi Shankar", "accounthead@sandhata.com", "sales", "Account Head", "+919000010001"),
    ("System Admin", "admin@sandhata.com", "admin", "Administrator", ""),
]

EMPLOYEES = [
    ("SAN1001", "Karthik Reddy", "Tech Lead", "India", 150),
    ("SAN1002", "Divya Menon", "Senior Integration Engineer", "India", 115),
    ("SAN1003", "Rahul Verma", "Integration Engineer", "India", 85),
    ("SAN1004", "Sneha Patil", "QA Automation Engineer", "India", 78),
    ("SAN1005", "Arjun Das", "DevOps Engineer", "India", 105),
    ("SAN1006", "Lakshmi Rao", "Senior Integration Engineer", "India", 115),
    ("SAN1007", "Vikram Singh", "Integration Engineer", "India", 90),
    ("SAN2001", "Oliver Brown", "Solution Architect", "UK", 620),
    ("SAN3001", "Anil Prakash", "Release Manager", "India", 180),
    ("SAN3002", "Rhea Pillai", "Deployment Manager", "India", 180),
    ("SAN3004", "Ravi Desai", "Account Delivery Lead", "UK", 320),
    ("SAN9001", "Nandini Iyer", "Finance Executive", "India", 0),
    ("SAN9002", "Divya Francis", "Test Manager", "India", 180),
    ("SAN9003", "Hannah Wright", "Head of Delivery", "UK", 0),
]

ACCOUNTS = [
    ("Vertex Telecom UK", "Telecommunications", "Ravi Shankar"),
    ("Northbridge Bank", "Banking", "Ravi Shankar"),
    ("Harbourline Insurance", "Insurance", "Emma Collins"),
    ("Kestrel Retail Group", "Retail", "Emma Collins"),
    ("Meridian Health Trust", "Healthcare", "Ravi Shankar"),
]

# name, account, stage, value, probability, close, pmo_accepted
DEALS = [
    ("Kestrel loyalty API discovery", 3, "Qualification", 95_300, 10, date(2027, 3, 31), False),
    ("Meridian patient portal integration", 4, "Qualification", 100_000, 10, date(2027, 4, 30), False),
    ("Harbourline claims test automation", 2, "Needs Analysis", 140_000, 25, date(2027, 2, 28), False),
    ("Northbridge open banking uplift", 1, "Proposal", 190_000, 50, date(2027, 1, 31), False),
    ("Vertex 5G billing mediation", 0, "Negotiation", 420_000, 75, date(2027, 1, 15), False),
    ("Vertex API platform phase 2", 0, "Closed-Won", 380_000, 100, date(2026, 3, 20), True),
    ("Vertex release and deployment", 0, "Closed-Won", 160_000, 100, date(2026, 9, 1), True),
    ("Northbridge integration platform", 1, "Closed-Won", 160_000, 100, date(2026, 11, 28), False),
    ("Kestrel store systems refresh", 3, "Closed-Lost", 150_000, 0, date(2026, 10, 10), False),
]

RATE_CARD = [
    ("", "Delivery Manager", "Offshore", 450, 190),
    ("", "DevOps Engineer", "Offshore", 300, 105),
    ("", "Integration Engineer", "Offshore", 260, 85),
    ("", "QA Automation Engineer", "Offshore", 230, 78),
    ("", "Senior Integration Engineer", "Offshore", 330, 115),
]

HOLIDAYS = [
    ("India", date(2026, 10, 2), "Gandhi Jayanti"),
    ("India", date(2026, 10, 20), "Dussehra"),
    ("India", date(2026, 11, 9), "Diwali"),
    ("India", date(2026, 12, 25), "Christmas Day"),
    ("UK", date(2026, 12, 25), "Christmas Day"),
    ("UK", date(2026, 12, 28), "Boxing Day substitute holiday"),
]

# employee code -> (sow index, job code, day rate)
ROSTER = {
    "SAN1001": (0, "VX-API-P2-DEV", 500),
    "SAN1002": (0, "VX-API-P2-DEV", 420),
    "SAN1003": (0, "VX-API-P2-DEV", 350),
    "SAN1004": (0, "VX-API-P2-DEV", 320),
    "SAN1005": (0, "VX-API-P2-DEV", 400),
    "SAN2001": (0, "VX-API-P2-DEV", 900),
    "SAN1006": (2, "NB-IPM-001", 420),
    "SAN1007": (2, "NB-IPM-001", 350),
}
FORECAST_DAYS = 18


def _weekdays(start: date, end: date):
    d = start
    while d <= end:
        if d.weekday() < 5:
            yield d
        d += timedelta(days=1)


def reset(engine, db: Session) -> None:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    pw = hash_password(config.DEMO_PASSWORD)
    users = {}
    for name, email, role, title, phone in USERS:
        users[email] = User(name=name, email=email, role=role, title=title, phone=phone, active=True, password_hash=pw)
        db.add(users[email])
    accounts = [Account(name=n, industry=i, owner=o) for n, i, o in ACCOUNTS]
    db.add_all(accounts)
    db.flush()
    for name, acc, stage, value, prob, close, accepted in DEALS:
        owner = ACCOUNTS[acc][2]
        db.add(Deal(name=name, account_id=accounts[acc].id, stage=stage, value=value, probability=prob,
                    owner=owner, close_date=close, pmo_accepted=accepted))
    emps = {}
    for code, name, desig, loc, cost in EMPLOYEES:
        first, last = name.lower().split(" ", 1)
        emps[code] = Employee(code=code, name=name, designation=desig, location=loc, cost_per_day=cost,
                              email=f"{first}.{last.replace(' ', '')}@sandhata.com", zoho_id=f"ZP{code[3:]}")
        db.add(emps[code])
    for klass, role, loc, rate, cost in RATE_CARD:
        db.add(RateCard(klass=klass, role=role, location=loc, currency="GBP", day_rate=rate, cost_per_day=cost))
    db.add_all([
        BillingEntity(name="Sandhata Technologies Ltd", country="United Kingdom", currency="GBP", tax_name="VAT", tax_rate=20),
        BillingEntity(name="Sandhata Technologies Pvt Ltd", country="India", currency="INR", tax_name="GST", tax_rate=18),
        BillingEntity(name="Sandhata Technologies Inc", country="United States", currency="USD", tax_name="Sales tax", tax_rate=0),
    ])
    db.add_all([
        FxRate(currency="GBP", rate_to_gbp=1.0, valid_from=date(2026, 4, 1)),
        FxRate(currency="USD", rate_to_gbp=0.79, valid_from=date(2026, 4, 1)),
        FxRate(currency="EUR", rate_to_gbp=0.85, valid_from=date(2026, 4, 1)),
        FxRate(currency="INR", rate_to_gbp=0.0094, valid_from=date(2026, 4, 1)),
    ])
    for acc, rev, cost in ((0, 1_200_000, 780_000), (1, 520_000, 330_000), (2, 250_000, 160_000)):
        db.add(Budget(account_id=accounts[acc].id, year="FY 2026-27", revenue=rev, cost=cost))
    sows = [
        Sow(code="SOW-VRTX-2026-0001", account_id=accounts[0].id, title="API platform phase 2", team="Integration Core",
            value=380_000, start=date(2026, 4, 1), end=date(2027, 3, 31), po_number="PO-VX-77120", po_value=380_000),
        Sow(code="SOW-VRTX-2026-0004", account_id=accounts[0].id, title="Release and deployment", team="Release Domain",
            value=160_000, start=date(2026, 10, 1), end=date(2027, 3, 31), po_number="PO-VX-77388", po_value=160_000),
        Sow(code="SOW-NBK-2026-0002", account_id=accounts[1].id, title="Integration platform", team="Northbridge Core",
            value=160_000, start=date(2026, 10, 1), end=date(2027, 6, 30), status="PO requested"),
        Sow(code="SOW-HBL-2026-0001", account_id=accounts[2].id, title="Claims test automation", team="Test Automation",
            billing="Fixed price", value=96_000, start=date(2026, 7, 1), end=date(2026, 12, 31), po_number="PO-HB-2231",
            po_value=96_000),
    ]
    db.add_all(sows)
    db.flush()
    jobmaps = [
        ("VX-API-P2-DEV", "", "", 0, "", "Integration Core", "API platform build", None),
        ("VX-API-P2-QA", "", "", 0, "", "Test Automation", "API platform test", None),
        ("NB-IPM-001", "", "", 2, "", "Northbridge Core", "Integration platform build", None),
        ("NB-IPM-002", "", "", 2, "", "Northbridge Core", "Integration platform support", 420),
        ("DEMO-RD-TEST", "", "", 1, "RLS-1103", "Release Domain", "Test Management", 400),
        ("Development", "Release Domain", "Vertex Telecom UK", 1, "RLS-1302", "Release Domain", "Release and Deployment", 450),
        ("Development", "Integration platform", "Northbridge Bank", 2, "", "Northbridge Core", "Integration platform", 420),
    ]
    for job, proj, client, s, wi, bg, desc, rate in jobmaps:
        db.add(JobCodeMap(job=job, job_key=norm(job), project=proj, project_key=norm(proj), client=client,
                          client_key=norm(client), sow_id=sows[s].id, work_item_code=wi, budget_group=bg,
                          description=desc, day_rate=rate))
    for loc, d, name in HOLIDAYS:
        db.add(Holiday(location=loc, date=d, name=name))
    db.flush()
    db.add_all([
        Leave(employee_id=emps["SAN1003"].id, date=date(2026, 10, 16), days=1, type="Annual"),
        Leave(employee_id=emps["SAN1002"].id, date=date(2026, 11, 13), days=1, type="Annual"),
        Leave(employee_id=emps["SAN1002"].id, date=date(2026, 12, 18), days=1, type="Casual"),
    ])
    holidays = {(loc, d) for loc, d, _ in HOLIDAYS}
    leave_days = {("SAN1003", date(2026, 10, 16)), ("SAN1002", date(2026, 11, 13)), ("SAN1002", date(2026, 12, 18))}
    last_day = config.DEMO_AS_OF - timedelta(days=1)
    for month in ("2026-10", "2026-11", "2026-12"):
        for code, (s, job, rate) in ROSTER.items():
            db.add(RosterEntry(sow_id=sows[s].id, employee_id=emps[code].id, month=month, forecast_days=FORECAST_DAYS,
                               day_rate=rate))
    for code, (s, job, _) in ROSTER.items():
        emp = emps[code]
        for d in _weekdays(date(2026, 10, 1), min(last_day, date(2026, 12, 31))):
            if (emp.location, d) in holidays or (code, d) in leave_days:
                continue
            line_job, sow_id = job, sows[s].id
            if code == "SAN1005" and d == date(2026, 11, 27):
                line_job, sow_id = "VX-INFRA-SUPPORT", None  # not mapped yet: held when the map arrives
            db.add(TimesheetLine(staff_code=code, staff_name=emp.name, employee_id=emp.id, date=d,
                                 month=f"{d.year}-{d.month:02d}", hours=8, days=1, job_code=line_job,
                                 approving_manager="Hannah Wright", status="Approved", source="ctr", sow_id=sow_id))
    db.flush()
    from .services.mapping import remap_lines

    remap_lines(db)
    _seed_recons(db, accounts, users)
    db.query(AuditLog).delete()
    db.commit()


def _seed_recons(db: Session, accounts, users):
    from .services.recon import build

    admin = users["admin@sandhata.com"]
    plan = [
        (accounts[0], "2026-10", ["sowlead", "pmolead", "pmohead"]),
        (accounts[0], "2026-11", ["sowlead"]),
        (accounts[1], "2026-11", []),
    ]
    for acc, month, signers in plan:
        rec = build(db, acc.id, month, admin)
        status_for = {"sowlead": "SOW Lead Reviewed", "pmolead": "PMO Lead Reviewed", "pmohead": "Approved"}
        for i, who in enumerate(signers):
            rec.status = status_for[who]
            rec.reviews.append(ReconReview(user_id=users[f"{who}@sandhata.com"].id, status=rec.status,
                                           comment="", at=datetime(2026, int(month[5:]) % 12 + 1, 3 + i, 10)))
        db.flush()
