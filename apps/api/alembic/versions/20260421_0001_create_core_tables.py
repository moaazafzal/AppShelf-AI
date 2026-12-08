"""create core tables

Revision ID: 20260421_0001
Revises:
Create Date: 2026-04-21 13:30:00
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "20260421_0001"
down_revision = None
branch_labels = None
depends_on = None


# create_type=False: upgrade() creates the types once. Otherwise create_table() creates them a second time
# and fails with 'type "store_enum" already exists'.
store_enum = postgresql.ENUM("google_play", "app_store", name="store_enum", create_type=False)
content_type_enum = postgresql.ENUM("app", "game", name="content_type_enum", create_type=False)
contact_source_enum = postgresql.ENUM(
    "Google Play listing",
    "App Store linked support page",
    "App Store linked developer website",
    "Not found",
    name="contact_source_enum",
    create_type=False,
)
scan_status_enum = postgresql.ENUM(
    "queued", "running", "success", "partial", "error", name="scan_status_enum", create_type=False
)


def upgrade() -> None:
    bind = op.get_bind()
    store_enum.create(bind, checkfirst=True)
    content_type_enum.create(bind, checkfirst=True)
    contact_source_enum.create(bind, checkfirst=True)
    scan_status_enum.create(bind, checkfirst=True)

    op.create_table(
        "apps",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("store", store_enum, nullable=False),
        sa.Column("app_id", sa.String(length=255), nullable=False),
        sa.Column("package_name", sa.String(length=255), nullable=True),
        sa.Column("app_name", sa.String(length=255), nullable=False),
        sa.Column("content_type", content_type_enum, nullable=True),
        sa.Column("genre", sa.String(length=255), nullable=True),
        sa.Column("developer_name", sa.String(length=255), nullable=True),
        sa.Column("store_url", sa.Text(), nullable=True),
        sa.Column("icon_url", sa.Text(), nullable=True),
        sa.Column("country", sa.String(length=8), nullable=False, server_default="us"),
        sa.Column("last_update_date", sa.Date(), nullable=True),
        sa.Column("stale_days", sa.Integer(), nullable=True),
        sa.Column("support_email", sa.String(length=255), nullable=True),
        sa.Column("developer_website", sa.Text(), nullable=True),
        sa.Column("developer_phone", sa.String(length=64), nullable=True),
        sa.Column("developer_phone_raw", sa.String(length=128), nullable=True),
        sa.Column("developer_address", sa.Text(), nullable=True),
        sa.Column("support_url", sa.Text(), nullable=True),
        sa.Column("privacy_url", sa.Text(), nullable=True),
        sa.Column("contact_source", contact_source_enum, nullable=False, server_default="Not found"),
        sa.Column("scan_status", scan_status_enum, nullable=False, server_default="queued"),
        sa.Column("last_scanned_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.UniqueConstraint("store", "app_id", "country", name="uq_apps_store_app_id_country"),
    )
    op.create_index("ix_apps_last_update_date", "apps", ["last_update_date"])
    op.create_index("ix_apps_developer_name", "apps", ["developer_name"])
    op.create_index("ix_apps_content_type", "apps", ["content_type"])

    op.create_table(
        "scans",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("app_ref", sa.Integer(), sa.ForeignKey("apps.id", ondelete="CASCADE"), nullable=True),
        sa.Column("status", scan_status_enum, nullable=False),
        sa.Column("source_type", sa.String(length=128), nullable=False),
        sa.Column(
            "scanned_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("raw_snapshot_path", sa.Text(), nullable=True),
    )
    op.create_index("ix_scans_scanned_at", "scans", ["scanned_at"])


def downgrade() -> None:
    op.drop_index("ix_scans_scanned_at", table_name="scans")
    op.drop_table("scans")
    op.drop_index("ix_apps_content_type", table_name="apps")
    op.drop_index("ix_apps_developer_name", table_name="apps")
    op.drop_index("ix_apps_last_update_date", table_name="apps")
    op.drop_table("apps")

    bind = op.get_bind()
    scan_status_enum.drop(bind, checkfirst=True)
    contact_source_enum.drop(bind, checkfirst=True)
    content_type_enum.drop(bind, checkfirst=True)
    store_enum.drop(bind, checkfirst=True)

