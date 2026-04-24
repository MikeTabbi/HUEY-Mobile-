"""
All HUEY database models.
Each model maps to a PostgreSQL table.
"""

import uuid
from datetime import date, datetime, time

from sqlalchemy import (
    Boolean, CheckConstraint, Date, DateTime, ForeignKey, Integer,
    Numeric, String, Text, Time, UniqueConstraint, func,
)
from sqlalchemy.dialects.postgresql import INET, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import (
    Base, Role, ServiceHourStatus, ShiftStatus, TaskPriority,
    TaskStatus, TimeEntryStatus, TimestampMixin, UUIDMixin,
    VerificationMethod,
)


# ── Department ───────────────────────────────────────────

class Department(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "departments"

    name: Mapped[str] = mapped_column(String(200), unique=True, nullable=False)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    location: Mapped[str | None] = mapped_column(String(300))
    geofence_lat: Mapped[float | None] = mapped_column(Numeric(10, 7))
    geofence_lng: Mapped[float | None] = mapped_column(Numeric(10, 7))
    geofence_radius_m: Mapped[int] = mapped_column(Integer, default=200)

    # Relationships
    profiles: Mapped[list["Profile"]] = relationship(back_populates="department")
    schedules: Mapped[list["Schedule"]] = relationship(back_populates="department")
    time_entries: Mapped[list["TimeEntry"]] = relationship(back_populates="department")
    tasks: Mapped[list["Task"]] = relationship(back_populates="department")
    documents: Mapped[list["Document"]] = relationship(back_populates="department")
    channels: Mapped[list["Channel"]] = relationship(back_populates="department")


# ── Profile (User) ───────────────────────────────────────

class Profile(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "profiles"

    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str | None] = mapped_column(String(255))  # NULL for SSO-only users
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20))
    avatar_url: Mapped[str | None] = mapped_column(String(500))
    role: Mapped[Role] = mapped_column(nullable=False, default=Role.STUDENT)
    department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id")
    )
    student_id: Mapped[str | None] = mapped_column(String(20), unique=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationships
    department: Mapped[Department | None] = relationship(back_populates="profiles")

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"


# ── Schedule (Shifts) ────────────────────────────────────

class Schedule(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "schedules"

    department_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id"), nullable=False
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id"), nullable=False
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id"), nullable=False
    )
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    title: Mapped[str | None] = mapped_column(String(200))
    notes: Mapped[str | None] = mapped_column(Text)
    status: Mapped[ShiftStatus] = mapped_column(default=ShiftStatus.PUBLISHED)

    # Relationships
    department: Mapped[Department] = relationship(back_populates="schedules")
    employee: Mapped[Profile] = relationship(foreign_keys=[employee_id])
    creator: Mapped[Profile] = relationship(foreign_keys=[created_by])


# ── Time Entry (Clock In/Out) ────────────────────────────

class TimeEntry(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "time_entries"

    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id"), nullable=False, index=True
    )
    department_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id"), nullable=False
    )
    schedule_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schedules.id")
    )
    clock_in: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    clock_out: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    clock_in_lat: Mapped[float | None] = mapped_column(Numeric(10, 7))
    clock_in_lng: Mapped[float | None] = mapped_column(Numeric(10, 7))
    clock_out_lat: Mapped[float | None] = mapped_column(Numeric(10, 7))
    clock_out_lng: Mapped[float | None] = mapped_column(Numeric(10, 7))
    is_within_geofence: Mapped[bool | None] = mapped_column(Boolean)
    total_minutes: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[TimeEntryStatus] = mapped_column(default=TimeEntryStatus.PENDING)
    approved_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id")
    )
    notes: Mapped[str | None] = mapped_column(Text)

    # Relationships
    employee: Mapped[Profile] = relationship(foreign_keys=[employee_id])
    department: Mapped[Department] = relationship(back_populates="time_entries")


# ── Task ─────────────────────────────────────────────────

class Task(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "tasks"

    department_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id"), nullable=False
    )
    assigned_to: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id")
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    priority: Mapped[TaskPriority] = mapped_column(default=TaskPriority.MEDIUM)
    status: Mapped[TaskStatus] = mapped_column(default=TaskStatus.OPEN)
    due_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_recurring: Mapped[bool] = mapped_column(Boolean, default=False)
    recurrence_rule: Mapped[str | None] = mapped_column(String(200))

    # Relationships
    department: Mapped[Department] = relationship(back_populates="tasks")
    assignee: Mapped[Profile | None] = relationship(foreign_keys=[assigned_to])
    checklist_items: Mapped[list["TaskChecklistItem"]] = relationship(
        back_populates="task", cascade="all, delete-orphan"
    )


class TaskChecklistItem(Base, UUIDMixin):
    __tablename__ = "task_checklist_items"

    task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False
    )
    label: Mapped[str] = mapped_column(String(500), nullable=False)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    completed_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id")
    )
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Relationships
    task: Mapped[Task] = relationship(back_populates="checklist_items")


# ── Service Event ────────────────────────────────────────

class ServiceEvent(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "service_events"

    title: Mapped[str] = mapped_column(String(300), nullable=False)
    organization: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    location: Mapped[str | None] = mapped_column(String(300))
    event_date: Mapped[date] = mapped_column(Date, nullable=False)
    start_time: Mapped[time | None] = mapped_column(Time)
    end_time: Mapped[time | None] = mapped_column(Time)
    hours_awarded: Mapped[float] = mapped_column(Numeric(4, 2), nullable=False)
    qr_code_data: Mapped[str | None] = mapped_column(String(500), unique=True)
    max_attendees: Mapped[int | None] = mapped_column(Integer)
    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id")
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    __table_args__ = (
        CheckConstraint("hours_awarded > 0", name="ck_service_events_hours_positive"),
    )


# ── Service Hours ────────────────────────────────────────

class ServiceHour(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "service_hours"

    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id"), nullable=False, index=True
    )
    event_name: Mapped[str] = mapped_column(String(300), nullable=False)
    organization: Mapped[str] = mapped_column(String(300), nullable=False)
    service_date: Mapped[date] = mapped_column(Date, nullable=False)
    hours: Mapped[float] = mapped_column(Numeric(4, 2), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    verification_method: Mapped[VerificationMethod] = mapped_column(nullable=False)
    status: Mapped[ServiceHourStatus] = mapped_column(default=ServiceHourStatus.PENDING)
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id")
    )
    reviewer_notes: Mapped[str | None] = mapped_column(Text)
    evidence_url: Mapped[str | None] = mapped_column(String(500))
    signature_url: Mapped[str | None] = mapped_column(String(500))
    qr_event_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("service_events.id")
    )

    # Relationships
    student: Mapped[Profile] = relationship(foreign_keys=[student_id])
    reviewer: Mapped[Profile | None] = relationship(foreign_keys=[reviewed_by])

    __table_args__ = (
        CheckConstraint("hours > 0 AND hours <= 12", name="ck_service_hours_range"),
        CheckConstraint("service_date <= CURRENT_DATE", name="ck_service_date_not_future"),
    )


# ── Messaging ────────────────────────────────────────────

class Channel(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "channels"

    department_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    is_announcement: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id"), nullable=False
    )

    # Relationships
    department: Mapped[Department] = relationship(back_populates="channels")
    messages: Mapped[list["Message"]] = relationship(back_populates="channel")


class Message(Base, UUIDMixin):
    __tablename__ = "messages"

    channel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("channels.id"), nullable=False
    )
    sender_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id"), nullable=False
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    is_announcement: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    channel: Mapped[Channel] = relationship(back_populates="messages")
    sender: Mapped[Profile] = relationship(foreign_keys=[sender_id])


# ── Documents ────────────────────────────────────────────

class Document(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "documents"

    department_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id"), nullable=False
    )
    uploaded_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    file_url: Mapped[str] = mapped_column(String(500), nullable=False)
    file_type: Mapped[str | None] = mapped_column(String(100))
    file_size: Mapped[int | None] = mapped_column(Integer)
    folder: Mapped[str] = mapped_column(String(200), default="/")
    requires_ack: Mapped[bool] = mapped_column(Boolean, default=False)

    # Relationships
    department: Mapped[Department] = relationship(back_populates="documents")


# ── Audit Log (append-only) ──────────────────────────────

class AuditLog(Base, UUIDMixin):
    __tablename__ = "audit_log"

    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id")
    )
    action: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    resource_type: Mapped[str | None] = mapped_column(String(100))
    resource_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    details: Mapped[dict] = mapped_column(JSONB, default=dict)
    ip_address: Mapped[str | None] = mapped_column(INET)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


# ── JWT Blocklist ────────────────────────────────────────

class JWTBlocklist(Base):
    __tablename__ = "jwt_blocklist"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    jti: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id"), nullable=False
    )
    revoked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


# ── Refresh Tokens ───────────────────────────────────────

class RefreshToken(Base, UUIDMixin):
    __tablename__ = "refresh_tokens"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id"), nullable=False, index=True
    )
    token_hash: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    device_info: Mapped[str | None] = mapped_column(String(300))
    ip_address: Mapped[str | None] = mapped_column(INET)
    is_revoked: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
