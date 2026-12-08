from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import Date, DateTime, Enum, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.enums import ContactSourceEnum, ContentTypeEnum, ScanStatusEnum, StoreEnum


class Base(DeclarativeBase):
    pass


def db_enum(enum_class: type[StrEnum], name: str) -> Enum:
    """Store the values ("google_play"), as the migration defines them, not the member names ("GOOGLE_PLAY")."""
    return Enum(enum_class, name=name, values_callable=lambda members: [member.value for member in members])


class AppRecord(Base):
    __tablename__ = "apps"
    __table_args__ = (
        UniqueConstraint("store", "app_id", "country", name="uq_apps_store_app_id_country"),
        Index("ix_apps_last_update_date", "last_update_date"),
        Index("ix_apps_developer_name", "developer_name"),
        Index("ix_apps_content_type", "content_type"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    store: Mapped[StoreEnum] = mapped_column(db_enum(StoreEnum, "store_enum"), nullable=False)
    app_id: Mapped[str] = mapped_column(String(255), nullable=False)
    package_name: Mapped[str | None] = mapped_column(String(255))
    app_name: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[ContentTypeEnum | None] = mapped_column(
        db_enum(ContentTypeEnum, "content_type_enum")
    )
    genre: Mapped[str | None] = mapped_column(String(255))
    developer_name: Mapped[str | None] = mapped_column(String(255))
    store_url: Mapped[str | None] = mapped_column(Text)
    icon_url: Mapped[str | None] = mapped_column(Text)
    country: Mapped[str] = mapped_column(String(8), default="us", nullable=False)
    last_update_date: Mapped[date | None] = mapped_column(Date)
    stale_days: Mapped[int | None] = mapped_column(Integer)
    support_email: Mapped[str | None] = mapped_column(String(255))
    developer_website: Mapped[str | None] = mapped_column(Text)
    developer_phone: Mapped[str | None] = mapped_column(String(64))
    developer_phone_raw: Mapped[str | None] = mapped_column(String(128))
    developer_address: Mapped[str | None] = mapped_column(Text)
    support_url: Mapped[str | None] = mapped_column(Text)
    privacy_url: Mapped[str | None] = mapped_column(Text)
    contact_source: Mapped[ContactSourceEnum] = mapped_column(
        db_enum(ContactSourceEnum, "contact_source_enum"),
        default=ContactSourceEnum.NOT_FOUND,
        nullable=False,
    )
    scan_status: Mapped[ScanStatusEnum] = mapped_column(
        db_enum(ScanStatusEnum, "scan_status_enum"),
        default=ScanStatusEnum.QUEUED,
        nullable=False,
    )
    last_scanned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    scans: Mapped[list[ScanRecord]] = relationship(
        back_populates="app", cascade="all, delete-orphan", order_by=lambda: ScanRecord.scanned_at.desc()
    )


class ScanRecord(Base):
    __tablename__ = "scans"
    __table_args__ = (Index("ix_scans_scanned_at", "scanned_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    app_ref: Mapped[int | None] = mapped_column(ForeignKey("apps.id", ondelete="CASCADE"))
    status: Mapped[ScanStatusEnum] = mapped_column(
        db_enum(ScanStatusEnum, "scan_status_enum"), nullable=False
    )
    source_type: Mapped[str] = mapped_column(String(128), nullable=False)
    scanned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    error_message: Mapped[str | None] = mapped_column(Text)
    raw_snapshot_path: Mapped[str | None] = mapped_column(Text)

    app: Mapped[AppRecord | None] = relationship(back_populates="scans")
