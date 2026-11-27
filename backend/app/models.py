from __future__ import annotations

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    String,
    Text,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from app.timeutils import utcnow_iso

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[str] = mapped_column(String(32), nullable=False, default=utcnow_iso)
    updated_at: Mapped[str] = mapped_column(
        String(32), nullable=False, default=utcnow_iso, onupdate=utcnow_iso
    )

    __table_args__ = (
        CheckConstraint("role IN ('admin', 'staff')", name="role"),
        CheckConstraint("is_active IN (0, 1)", name="is_active"),
    )


class Participant(Base):
    __tablename__ = "participants"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    seq_no: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(254), nullable=False)
    qr_token: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    created_at: Mapped[str] = mapped_column(String(32), nullable=False, default=utcnow_iso)
    updated_at: Mapped[str] = mapped_column(
        String(32), nullable=False, default=utcnow_iso, onupdate=utcnow_iso
    )

    check_in: Mapped[CheckIn | None] = relationship(
        back_populates="participant", uselist=False, lazy="selectin"
    )
    stage_entry: Mapped[StageEntry | None] = relationship(
        back_populates="participant", uselist=False, lazy="selectin"
    )

    __table_args__ = (
        CheckConstraint(
            "code = upper(code) AND length(code) BETWEEN 4 AND 32",
            name="code_format",
        ),
    )


class CheckIn(Base):
    __tablename__ = "check_ins"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    participant_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("participants.id", ondelete="RESTRICT"),
        unique=True,
        nullable=False,
    )
    checked_in_at: Mapped[str] = mapped_column(String(32), nullable=False, default=utcnow_iso)
    operator_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    source: Mapped[str] = mapped_column(String(10), nullable=False)
    note: Mapped[str | None] = mapped_column(String(255), nullable=True)

    participant: Mapped[Participant] = relationship(back_populates="check_in")
    operator: Mapped[User] = relationship(lazy="selectin")

    __table_args__ = (
        CheckConstraint("source IN ('qr', 'manual')", name="source"),
    )


class StageEntry(Base):
    __tablename__ = "stage_entries"

    queue_no: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id: Mapped[str] = mapped_column(String(36), unique=True, nullable=False)
    participant_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("participants.id", ondelete="RESTRICT"),
        unique=True,
        nullable=False,
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="waiting")
    queued_at: Mapped[str] = mapped_column(String(32), nullable=False, default=utcnow_iso)
    called_at: Mapped[str | None] = mapped_column(String(32), nullable=True)
    completed_at: Mapped[str | None] = mapped_column(String(32), nullable=True)
    added_by: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    called_by: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="RESTRICT"), nullable=True
    )
    completed_by: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="RESTRICT"), nullable=True
    )

    participant: Mapped[Participant] = relationship(
        back_populates="stage_entry", lazy="selectin"
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('waiting', 'on_stage', 'completed')",
            name="status",
        ),
        CheckConstraint(
            "((status = 'waiting' AND called_at IS NULL AND completed_at IS NULL) OR "
            "(status = 'on_stage' AND called_at IS NOT NULL AND completed_at IS NULL) OR "
            "(status = 'completed' AND called_at IS NOT NULL AND completed_at IS NOT NULL))",
            name="status_times",
        ),
        Index(
            "uq_stage_single_current",
            "status",
            unique=True,
            sqlite_where=text("status = 'on_stage'"),
        ),
        Index(
            "ix_stage_waiting_order",
            "queue_no",
            sqlite_where=text("status = 'waiting'"),
        ),
        {"sqlite_autoincrement": True},
    )


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(30), nullable=False)
    entity_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    detail: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    ip: Mapped[str | None] = mapped_column(String(45), nullable=True)
    created_at: Mapped[str] = mapped_column(String(32), nullable=False, default=utcnow_iso)