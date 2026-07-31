"""create core domain tables

Revision ID: 0002_create_core_domain_tables
Revises: 0001_create_app_metadata
Create Date: 2026-07-30
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "0002_create_core_domain_tables"
down_revision = "0001_create_app_metadata"
branch_labels = None
depends_on = None

USER_ROLE_VALUES = "'viewer', 'analyst', 'administrator'"
USER_STATUS_VALUES = "'active', 'disabled'"
DATASET_STATUS_VALUES = "'uploaded', 'validated', 'imported', 'failed', 'deactivated'"
VALIDATION_SEVERITY_VALUES = "'error', 'warning'"
ROW_VALIDATION_STATUS_VALUES = "'accepted', 'accepted_with_warnings', 'rejected'"
AGGREGATION_INTERVAL_VALUES = "'daily', 'weekly', 'monthly', 'dayOfWeek'"
DATE_VALUE_TYPE_VALUES = "'calendar_date', 'category_label'"
AUDIT_OUTCOME_VALUES = "'success', 'failure', 'denied'"
REPORT_TYPE_VALUES = "'csv_export', 'summary_report', 'event_comparison'"
REPORT_STATUS_VALUES = "'queued', 'generated', 'failed'"


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("display_name", sa.String(length=120), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("disabled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint(f"role in ({USER_ROLE_VALUES})", name="users_role_valid"),
        sa.CheckConstraint(f"status in ({USER_STATUS_VALUES})", name="users_status_valid"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_users_role", "users", ["role"])
    op.create_index("ix_users_status", "users", ["status"])

    op.create_table(
        "datasets",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("source_filename", sa.String(length=255), nullable=False),
        sa.Column("stored_filename", sa.String(length=255), nullable=False),
        sa.Column("file_sha256", sa.String(length=64), nullable=False),
        sa.Column("uploaded_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("total_rows", sa.Integer(), nullable=False),
        sa.Column("accepted_rows", sa.Integer(), nullable=False),
        sa.Column("warning_rows", sa.Integer(), nullable=False),
        sa.Column("rejected_rows", sa.Integer(), nullable=False),
        sa.Column("validation_started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("validation_completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("imported_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deactivated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deactivated_by_user_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("total_rows >= 0", name="dataset_total_rows_non_negative"),
        sa.CheckConstraint("accepted_rows >= 0", name="dataset_accepted_rows_non_negative"),
        sa.CheckConstraint("warning_rows >= 0", name="dataset_warning_rows_non_negative"),
        sa.CheckConstraint("rejected_rows >= 0", name="dataset_rejected_rows_non_negative"),
        sa.CheckConstraint(f"status in ({DATASET_STATUS_VALUES})", name="datasets_status_valid"),
        sa.ForeignKeyConstraint(["deactivated_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["uploaded_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_datasets_created_at", "datasets", ["created_at"])
    op.create_index("ix_datasets_file_sha256", "datasets", ["file_sha256"])
    op.create_index("ix_datasets_status", "datasets", ["status"])
    op.create_index("ix_datasets_uploaded_by_user_id", "datasets", ["uploaded_by_user_id"])

    op.create_table(
        "footfall_records",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("dataset_id", sa.Uuid(), nullable=False),
        sa.Column("source_row_number", sa.Integer(), nullable=False),
        sa.Column("source_file_line_number", sa.Integer(), nullable=False),
        sa.Column("raw_values", sa.JSON(), nullable=False),
        sa.Column("area", sa.String(length=160), nullable=False),
        sa.Column("aggregation_interval", sa.String(length=32), nullable=False),
        sa.Column("source_date_value", sa.String(length=40), nullable=False),
        sa.Column("date_value_type", sa.String(length=32), nullable=False),
        sa.Column("parsed_date", sa.Date(), nullable=True),
        sa.Column("date_label", sa.String(length=40), nullable=True),
        sa.Column("total_footfall", sa.Numeric(14, 4), nullable=False),
        sa.Column("average_footfall", sa.Numeric(14, 4), nullable=False),
        sa.Column("total_visiting", sa.Numeric(14, 4), nullable=False),
        sa.Column("average_visiting", sa.Numeric(14, 4), nullable=False),
        sa.Column("total_passing_through", sa.Numeric(14, 4), nullable=False),
        sa.Column("average_passing_through", sa.Numeric(14, 4), nullable=False),
        sa.Column("event_name_raw", sa.Text(), nullable=True),
        sa.Column("event_name_normalised", sa.String(length=160), nullable=True),
        sa.Column("event_status_raw", sa.String(length=40), nullable=True),
        sa.Column("event_took_place", sa.Boolean(), nullable=True),
        sa.Column("validation_status", sa.String(length=32), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("source_row_number >= 1", name="record_source_row_number_min"),
        sa.CheckConstraint(
            "source_file_line_number >= 2", name="record_source_file_line_number_min"
        ),
        sa.CheckConstraint(
            """
            (
                date_value_type = 'calendar_date'
                AND parsed_date IS NOT NULL
                AND date_label IS NULL
            )
            OR
            (
                date_value_type = 'category_label'
                AND date_label IS NOT NULL
                AND parsed_date IS NULL
            )
            """,
            name="record_date_value_type_consistent",
        ),
        sa.CheckConstraint("total_footfall >= 0", name="record_total_footfall_non_negative"),
        sa.CheckConstraint("average_footfall >= 0", name="record_average_footfall_non_negative"),
        sa.CheckConstraint("total_visiting >= 0", name="record_total_visiting_non_negative"),
        sa.CheckConstraint("average_visiting >= 0", name="record_average_visiting_non_negative"),
        sa.CheckConstraint(
            "total_passing_through >= 0",
            name="record_total_passing_through_non_negative",
        ),
        sa.CheckConstraint(
            "average_passing_through >= 0",
            name="record_average_passing_through_non_negative",
        ),
        sa.CheckConstraint(
            f"aggregation_interval in ({AGGREGATION_INTERVAL_VALUES})",
            name="records_aggregation_interval_valid",
        ),
        sa.CheckConstraint(
            f"date_value_type in ({DATE_VALUE_TYPE_VALUES})", name="records_date_value_type_valid"
        ),
        sa.CheckConstraint(
            f"validation_status in ({ROW_VALIDATION_STATUS_VALUES})",
            name="records_validation_status_valid",
        ),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "dataset_id", "source_file_line_number", name="uq_record_dataset_file_line"
        ),
        sa.UniqueConstraint("dataset_id", "source_row_number", name="uq_record_dataset_source_row"),
    )
    op.create_index(
        "ix_records_dataset_interval_date",
        "footfall_records",
        ["dataset_id", "aggregation_interval", "parsed_date"],
    )
    op.create_index(
        "ix_records_dataset_validation",
        "footfall_records",
        ["dataset_id", "validation_status"],
    )
    op.create_index(
        "ix_records_event",
        "footfall_records",
        ["event_took_place", "event_name_normalised"],
    )
    op.create_index(
        "ix_records_interval_date_label",
        "footfall_records",
        ["aggregation_interval", "date_label"],
    )
    op.create_index(
        "ix_records_interval_parsed_date",
        "footfall_records",
        ["aggregation_interval", "parsed_date"],
    )

    op.create_table(
        "import_issues",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("dataset_id", sa.Uuid(), nullable=False),
        sa.Column("footfall_record_id", sa.Uuid(), nullable=True),
        sa.Column("source_row_number", sa.Integer(), nullable=True),
        sa.Column("source_file_line_number", sa.Integer(), nullable=True),
        sa.Column("rule_id", sa.String(length=16), nullable=False),
        sa.Column("field_name", sa.String(length=120), nullable=True),
        sa.Column("severity", sa.String(length=16), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("raw_value", sa.Text(), nullable=True),
        sa.Column("may_import_record", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint(
            f"severity in ({VALIDATION_SEVERITY_VALUES})", name="import_issues_severity_valid"
        ),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["footfall_record_id"], ["footfall_records.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_import_issues_dataset_file_line",
        "import_issues",
        ["dataset_id", "source_file_line_number"],
    )
    op.create_index(
        "ix_import_issues_dataset_severity", "import_issues", ["dataset_id", "severity"]
    )
    op.create_index(
        "ix_import_issues_dataset_source_row", "import_issues", ["dataset_id", "source_row_number"]
    )
    op.create_index("ix_import_issues_rule_id", "import_issues", ["rule_id"])

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(), nullable=True),
        sa.Column("actor_email_snapshot", sa.String(length=320), nullable=True),
        sa.Column("action", sa.String(length=80), nullable=False),
        sa.Column("target_type", sa.String(length=80), nullable=True),
        sa.Column("target_id", sa.Uuid(), nullable=True),
        sa.Column("outcome", sa.String(length=32), nullable=False),
        sa.Column("request_id", sa.Uuid(), nullable=True),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("user_agent", sa.Text(), nullable=True),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint(f"outcome in ({AUDIT_OUTCOME_VALUES})", name="audit_logs_outcome_valid"),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_audit_logs_action_created_at", "audit_logs", ["action", "created_at"])
    op.create_index("ix_audit_logs_actor_created_at", "audit_logs", ["actor_user_id", "created_at"])
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"])
    op.create_index("ix_audit_logs_target", "audit_logs", ["target_type", "target_id"])

    op.create_table(
        "saved_reports",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("dataset_id", sa.Uuid(), nullable=True),
        sa.Column("report_type", sa.String(length=40), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("filters", sa.JSON(), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=False),
        sa.Column("file_path", sa.Text(), nullable=True),
        sa.Column("file_sha256", sa.String(length=64), nullable=True),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint(
            f"report_type in ({REPORT_TYPE_VALUES})", name="saved_reports_report_type_valid"
        ),
        sa.CheckConstraint(
            f"status in ({REPORT_STATUS_VALUES})", name="saved_reports_status_valid"
        ),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_saved_reports_created_by_created_at",
        "saved_reports",
        ["created_by_user_id", "created_at"],
    )
    op.create_index("ix_saved_reports_dataset_id", "saved_reports", ["dataset_id"])
    op.create_index(
        "ix_saved_reports_type_created_at", "saved_reports", ["report_type", "created_at"]
    )


def downgrade() -> None:
    op.drop_index("ix_saved_reports_type_created_at", table_name="saved_reports")
    op.drop_index("ix_saved_reports_dataset_id", table_name="saved_reports")
    op.drop_index("ix_saved_reports_created_by_created_at", table_name="saved_reports")
    op.drop_table("saved_reports")

    op.drop_index("ix_audit_logs_target", table_name="audit_logs")
    op.drop_index("ix_audit_logs_created_at", table_name="audit_logs")
    op.drop_index("ix_audit_logs_actor_created_at", table_name="audit_logs")
    op.drop_index("ix_audit_logs_action_created_at", table_name="audit_logs")
    op.drop_table("audit_logs")

    op.drop_index("ix_import_issues_rule_id", table_name="import_issues")
    op.drop_index("ix_import_issues_dataset_source_row", table_name="import_issues")
    op.drop_index("ix_import_issues_dataset_severity", table_name="import_issues")
    op.drop_index("ix_import_issues_dataset_file_line", table_name="import_issues")
    op.drop_table("import_issues")

    op.drop_index("ix_records_interval_parsed_date", table_name="footfall_records")
    op.drop_index("ix_records_interval_date_label", table_name="footfall_records")
    op.drop_index("ix_records_event", table_name="footfall_records")
    op.drop_index("ix_records_dataset_validation", table_name="footfall_records")
    op.drop_index("ix_records_dataset_interval_date", table_name="footfall_records")
    op.drop_table("footfall_records")

    op.drop_index("ix_datasets_uploaded_by_user_id", table_name="datasets")
    op.drop_index("ix_datasets_status", table_name="datasets")
    op.drop_index("ix_datasets_file_sha256", table_name="datasets")
    op.drop_index("ix_datasets_created_at", table_name="datasets")
    op.drop_table("datasets")

    op.drop_index("ix_users_status", table_name="users")
    op.drop_index("ix_users_role", table_name="users")
    op.drop_table("users")
