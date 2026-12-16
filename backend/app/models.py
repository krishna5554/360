from datetime import date, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base

ROLES = ("admin", "management", "sales", "pmo", "finance")
SIGNOFF_ORDER = ("Draft", "SOW Lead Reviewed", "PMO Lead Reviewed", "Approved")
# Who may move a reconciliation into each status (by user title).
SIGNOFF_TITLES = {
    "SOW Lead Reviewed": ("SOW Lead", "PMO Lead", "PMO Head"),
    "PMO Lead Reviewed": ("PMO Lead", "PMO Head"),
    "Approved": ("PMO Head",),
}


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(200), unique=True)
    role: Mapped[str] = mapped_column(String(20))
    title: Mapped[str] = mapped_column(String(60), default="")
    phone: Mapped[str] = mapped_column(String(30), default="")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    password_hash: Mapped[str] = mapped_column(String(200))


class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(primary_key=True)
    at: Mapped[datetime] = mapped_column(DateTime)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    action: Mapped[str] = mapped_column(String(40))
    entity: Mapped[str] = mapped_column(String(60))
    entity_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    detail: Mapped[dict] = mapped_column(JSON, default=dict)
    user: Mapped[User | None] = relationship()


class Account(Base):
    __tablename__ = "accounts"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    industry: Mapped[str] = mapped_column(String(60), default="")
    owner: Mapped[str] = mapped_column(String(100), default="")
    currency: Mapped[str] = mapped_column(String(3), default="GBP")


class ClientAlias(Base):
    __tablename__ = "client_aliases"
    id: Mapped[int] = mapped_column(primary_key=True)
    alias: Mapped[str] = mapped_column(String(100))
    alias_key: Mapped[str] = mapped_column(String(100), unique=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"))
    account: Mapped[Account] = relationship()


class Deal(Base):
    __tablename__ = "deals"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"))
    stage: Mapped[str] = mapped_column(String(30))
    value: Mapped[float] = mapped_column(Float)
    probability: Mapped[int] = mapped_column(Integer)
    owner: Mapped[str] = mapped_column(String(100))
    close_date: Mapped[date] = mapped_column(Date)
    pmo_accepted: Mapped[bool] = mapped_column(Boolean, default=False)
    account: Mapped[Account] = relationship()


class Employee(Base):
    __tablename__ = "employees"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    designation: Mapped[str] = mapped_column(String(100), default="")
    location: Mapped[str] = mapped_column(String(20))
    type: Mapped[str] = mapped_column(String(20), default="Employee")
    cost_per_day: Mapped[float] = mapped_column(Float, default=0)
    currency: Mapped[str] = mapped_column(String(3), default="GBP")
    email: Mapped[str] = mapped_column(String(200), default="")
    zoho_id: Mapped[str] = mapped_column(String(30), default="")
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class RateCard(Base):
    __tablename__ = "rate_card"
    __table_args__ = (UniqueConstraint("klass", "role", "location", "currency", "valid_from"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    klass: Mapped[str] = mapped_column(String(10), default="")
    role: Mapped[str] = mapped_column(String(100))
    location: Mapped[str] = mapped_column(String(20))
    currency: Mapped[str] = mapped_column(String(3))
    day_rate: Mapped[float] = mapped_column(Float)
    cost_per_day: Mapped[float | None] = mapped_column(Float, nullable=True)
    valid_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    valid_to: Mapped[date | None] = mapped_column(Date, nullable=True)


class BillingEntity(Base):
    __tablename__ = "billing_entities"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    country: Mapped[str] = mapped_column(String(40))
    currency: Mapped[str] = mapped_column(String(3))
    tax_name: Mapped[str] = mapped_column(String(20))
    tax_rate: Mapped[float] = mapped_column(Float)


class FxRate(Base):
    __tablename__ = "fx_rates"
    id: Mapped[int] = mapped_column(primary_key=True)
    currency: Mapped[str] = mapped_column(String(3))
    rate_to_gbp: Mapped[float] = mapped_column(Float)
    valid_from: Mapped[date] = mapped_column(Date)


class Budget(Base):
    __tablename__ = "budgets"
    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"))
    year: Mapped[str] = mapped_column(String(9))
    revenue: Mapped[float] = mapped_column(Float)
    cost: Mapped[float] = mapped_column(Float)
    account: Mapped[Account] = relationship()


class Sow(Base):
    __tablename__ = "sows"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"))
    title: Mapped[str] = mapped_column(String(120))
    team: Mapped[str] = mapped_column(String(60))
    billing: Mapped[str] = mapped_column(String(20), default="T&M")
    value: Mapped[float] = mapped_column(Float, default=0)
    day_rate: Mapped[float | None] = mapped_column(Float, nullable=True)
    start: Mapped[date] = mapped_column(Date)
    end: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), default="Signed")
    po_number: Mapped[str] = mapped_column(String(40), default="")
    po_value: Mapped[float] = mapped_column(Float, default=0)
    account: Mapped[Account] = relationship()


class RosterEntry(Base):
    """Account roster / resource forecast: who works on which SOW, and forecast days per month."""

    __tablename__ = "roster"
    __table_args__ = (UniqueConstraint("sow_id", "employee_id", "month"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    sow_id: Mapped[int] = mapped_column(ForeignKey("sows.id"))
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"))
    month: Mapped[str] = mapped_column(String(7))
    forecast_days: Mapped[float] = mapped_column(Float)
    day_rate: Mapped[float | None] = mapped_column(Float, nullable=True)
    sow: Mapped[Sow] = relationship()
    employee: Mapped[Employee] = relationship()


class JobCodeMap(Base):
    __tablename__ = "job_code_map"
    __table_args__ = (UniqueConstraint("job_key", "project_key", "client_key"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    job: Mapped[str] = mapped_column(String(80))
    job_key: Mapped[str] = mapped_column(String(80))
    project: Mapped[str] = mapped_column(String(100), default="")
    project_key: Mapped[str] = mapped_column(String(100), default="")
    client: Mapped[str] = mapped_column(String(100), default="")
    client_key: Mapped[str] = mapped_column(String(100), default="")
    sow_id: Mapped[int] = mapped_column(ForeignKey("sows.id"))
    work_item_code: Mapped[str] = mapped_column(String(40), default="")
    budget_group: Mapped[str] = mapped_column(String(60), default="")
    description: Mapped[str] = mapped_column(String(200), default="")
    wbs: Mapped[str] = mapped_column(String(40), default="")
    cc: Mapped[str] = mapped_column(String(40), default="")
    auc: Mapped[str] = mapped_column(String(40), default="")
    day_rate: Mapped[float | None] = mapped_column(Float, nullable=True)
    sow: Mapped[Sow] = relationship()


class Holiday(Base):
    __tablename__ = "holidays"
    __table_args__ = (UniqueConstraint("location", "date"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    location: Mapped[str] = mapped_column(String(20))
    date: Mapped[date] = mapped_column(Date)
    name: Mapped[str] = mapped_column(String(100))


class Leave(Base):
    __tablename__ = "leave"
    __table_args__ = (UniqueConstraint("employee_id", "date"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"))
    date: Mapped[date] = mapped_column(Date)
    days: Mapped[float] = mapped_column(Float)
    type: Mapped[str] = mapped_column(String(30))
    employee: Mapped[Employee] = relationship()


class TimesheetLine(Base):
    __tablename__ = "timesheet_lines"
    __table_args__ = (UniqueConstraint("staff_code", "date", "job_code", "project"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    staff_code: Mapped[str] = mapped_column(String(20))
    staff_name: Mapped[str] = mapped_column(String(100))
    employee_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id"), nullable=True)
    date: Mapped[date] = mapped_column(Date)
    month: Mapped[str] = mapped_column(String(7))
    hours: Mapped[float] = mapped_column(Float)
    days: Mapped[float] = mapped_column(Float)
    job_code: Mapped[str] = mapped_column(String(80))
    project: Mapped[str] = mapped_column(String(100), default="")
    client: Mapped[str] = mapped_column(String(100), default="")
    approving_manager: Mapped[str] = mapped_column(String(100), default="")
    status: Mapped[str] = mapped_column(String(20), default="Approved")
    source: Mapped[str] = mapped_column(String(20), default="ctr")
    sow_id: Mapped[int | None] = mapped_column(ForeignKey("sows.id"), nullable=True)
    job_map_id: Mapped[int | None] = mapped_column(ForeignKey("job_code_map.id"), nullable=True)
    sow: Mapped[Sow | None] = relationship()


class Reconciliation(Base):
    __tablename__ = "reconciliations"
    __table_args__ = (UniqueConstraint("account_id", "month"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"))
    month: Mapped[str] = mapped_column(String(7))
    status: Mapped[str] = mapped_column(String(30), default="Draft")
    built_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    built_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    snapshot: Mapped[dict] = mapped_column(JSON, default=dict)
    account: Mapped[Account] = relationship()
    reviews: Mapped[list["ReconReview"]] = relationship(
        back_populates="recon", order_by="ReconReview.at", cascade="all, delete-orphan"
    )


class ReconReview(Base):
    __tablename__ = "recon_reviews"
    id: Mapped[int] = mapped_column(primary_key=True)
    recon_id: Mapped[int] = mapped_column(ForeignKey("reconciliations.id"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    status: Mapped[str] = mapped_column(String(30))
    comment: Mapped[str] = mapped_column(String(500), default="")
    at: Mapped[datetime] = mapped_column(DateTime)
    recon: Mapped[Reconciliation] = relationship(back_populates="reviews")
    user: Mapped[User] = relationship()
