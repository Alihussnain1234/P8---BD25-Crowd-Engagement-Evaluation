# Database Design

Database target: PostgreSQL  
ORM target: SQLAlchemy  
Local fallback: SQLite-compatible subset where practical  
Timestamp convention: `timestamptz` in UTC for PostgreSQL

## Enumerations And Controlled Values

| Name | Values |
| --- | --- |
| `user_role` | `viewer`, `analyst`, `administrator` |
| `user_status` | `active`, `disabled` |
| `dataset_status` | `uploaded`, `validated`, `imported`, `failed`, `deactivated` |
| `validation_severity` | `error`, `warning` |
| `row_validation_status` | `accepted`, `accepted_with_warnings`, `rejected` |
| `aggregation_interval` | `daily`, `weekly`, `monthly`, `dayOfWeek` |
| `date_value_type` | `calendar_date`, `category_label` |
| `report_status` | `queued`, `generated`, `failed` |

PostgreSQL may use enum types or check constraints. SQLite fallback should use text fields with application-level validation.

Implementation note, 2026-07-30:

- SQLAlchemy models use Python enums persisted as validated text values with Alembic check constraints. This keeps the PostgreSQL target and SQLite fallback aligned for local demonstration and tests.
- JSON columns are implemented with SQLAlchemy's portable `JSON` type. PostgreSQL deployments can later tune selected columns to `jsonb`/GIN indexes if raw-field search becomes a measured need.
- `audit_logs.ip_address` is implemented as `varchar(64)` rather than PostgreSQL `inet` so the same migration applies to SQLite. API validation should still validate the field as an IP address when request logging is implemented.
- `saved_reports.metadata` is mapped as the SQL column `metadata`, while the ORM/Pydantic attribute is `report_metadata` to avoid SQLAlchemy's reserved `metadata` attribute.
- Local demo users are seeded only through `python -m app.scripts.seed_demo` when `SEED_DEMO_ACCOUNTS=true` and complete `DEMO_*_EMAIL` plus `DEMO_*_PASSWORD` environment pairs are supplied. No default passwords are stored in source control.
- The implemented schema includes `auth_sessions` for server-side HTTP-only cookie sessions.

## Entity: `users`

Stores authenticated user accounts.

| Field | Type | Required | Constraints |
| --- | --- | --- | --- |
| `id` | `uuid` | Yes | Primary key. |
| `email` | `citext` or `varchar(320)` | Yes | Unique, lower-cased. |
| `display_name` | `varchar(120)` | Yes | Non-empty. |
| `password_hash` | `text` | Yes | Never plain text. |
| `role` | `user_role` or `varchar(32)` | Yes | Viewer, Analyst or Administrator. |
| `status` | `user_status` or `varchar(32)` | Yes | Defaults to `active`. |
| `last_login_at` | `timestamptz` | No | Updated after successful login. |
| `created_at` | `timestamptz` | Yes | Defaults to now. |
| `updated_at` | `timestamptz` | Yes | Updated on change. |
| `disabled_at` | `timestamptz` | No | Set when user disabled. |

Indexes:

- Unique index on `lower(email)`.
- Index on `role`.
- Index on `status`.

Retention/deletion:

- Users should be disabled, not hard deleted, if referenced by datasets, reports or audit logs.
- If a user must be removed for policy reasons, audit records should retain a non-identifying actor snapshot.

## Entity: `datasets`

Represents an upload/import batch.

| Field | Type | Required | Constraints |
| --- | --- | --- | --- |
| `id` | `uuid` | Yes | Primary key. |
| `source_filename` | `varchar(255)` | Yes | Original uploaded filename only, no client path. |
| `stored_filename` | `varchar(255)` | Yes | Server-generated stored name. |
| `file_sha256` | `char(64)` | Yes | Hash of uploaded file. |
| `uploaded_by_user_id` | `uuid` | Yes | FK to `users.id`. |
| `status` | `dataset_status` | Yes | Defaults to `uploaded`. |
| `total_rows` | `integer` | Yes | Must be >= 0. |
| `accepted_rows` | `integer` | Yes | Must be >= 0. |
| `warning_rows` | `integer` | Yes | Must be >= 0. |
| `rejected_rows` | `integer` | Yes | Must be >= 0. |
| `validation_started_at` | `timestamptz` | No | Set during validation. |
| `validation_completed_at` | `timestamptz` | No | Set after validation. |
| `imported_at` | `timestamptz` | No | Set after import completes. |
| `deactivated_at` | `timestamptz` | No | Set by Administrator. |
| `deactivated_by_user_id` | `uuid` | No | FK to `users.id`. |
| `created_at` | `timestamptz` | Yes | Defaults to now. |
| `updated_at` | `timestamptz` | Yes | Updated on change. |

Foreign keys:

- `uploaded_by_user_id` references `users(id)` with `restrict` delete.
- `deactivated_by_user_id` references `users(id)` with `set null` delete.

Indexes:

- Index on `status`.
- Index on `uploaded_by_user_id`.
- Index on `created_at desc`.
- Unique index on `file_sha256` may be used as a duplicate-upload warning, not an automatic rejection.

Retention/deletion:

- Imported datasets should not be hard deleted during normal use.
- Deactivation excludes records from default analytics but preserves records, issues and audit evidence.

## Entity: `auth_sessions`

Stores server-side authenticated browser sessions.

| Field | Type | Required | Constraints |
| --- | --- | --- | --- |
| `id` | `uuid` | Yes | Primary key. |
| `user_id` | `uuid` | Yes | FK to `users.id`. |
| `session_token_hash` | `char(64)` | Yes | HMAC-SHA256 hash of opaque cookie token; unique. |
| `expires_at` | `timestamptz` | Yes | API rejects expired sessions. |
| `revoked_at` | `timestamptz` | No | Set on logout or server-side invalidation. |
| `last_seen_at` | `timestamptz` | No | Reserved for future session activity tracking. |
| `ip_address` | `varchar(64)` | No | Optional diagnostic value. |
| `user_agent` | `text` | No | Optional diagnostic value. |
| `created_at` | `timestamptz` | Yes | Defaults to now. |
| `updated_at` | `timestamptz` | Yes | Updated on change. |

Foreign keys:

- `user_id` references `users(id)` with `restrict` delete.

Indexes:

- Unique index on `session_token_hash`.
- `(user_id, expires_at)` for current-session and expiry lookup.
- `revoked_at` for revocation cleanup/reporting.

Retention/deletion:

- Logout and password-change invalidation revoke sessions rather than deleting them immediately.
- Future retention jobs may delete expired/revoked sessions after the audit retention period is documented.

## Entity: `footfall_records`

Stores one processed source row with raw and normalised values.

| Field | Type | Required | Constraints |
| --- | --- | --- | --- |
| `id` | `uuid` | Yes | Primary key. |
| `dataset_id` | `uuid` | Yes | FK to `datasets.id`. |
| `source_row_number` | `integer` | Yes | Data row number after the header; first data row is 1; must be >= 1. |
| `source_file_line_number` | `integer` | Yes | Physical CSV line number including the header; first data row is 2; must be >= 2. |
| `raw_values` | `jsonb` | Yes | Exact source values for all columns. |
| `area` | `varchar(160)` | Yes | Non-empty. |
| `aggregation_interval` | `aggregation_interval` or `varchar(32)` | Yes | Controlled interval. |
| `source_date_value` | `varchar(40)` | Yes | Exact `Date` source value. |
| `date_value_type` | `date_value_type` or `varchar(32)` | Yes | `calendar_date` or `category_label`. |
| `parsed_date` | `date` | No | Required when `date_value_type = calendar_date`. |
| `date_label` | `varchar(40)` | No | Required when `date_value_type = category_label`. |
| `total_footfall` | `numeric(14,4)` | Yes | Must be >= 0. |
| `average_footfall` | `numeric(14,4)` | Yes | Must be >= 0. |
| `total_visiting` | `numeric(14,4)` | Yes | Must be >= 0. |
| `average_visiting` | `numeric(14,4)` | Yes | Must be >= 0. |
| `total_passing_through` | `numeric(14,4)` | Yes | Must be >= 0. |
| `average_passing_through` | `numeric(14,4)` | Yes | Must be >= 0. |
| `event_name_raw` | `text` | No | Exact source value, blank allowed. |
| `event_name_normalised` | `varchar(160)` | No | Trimmed name or null. |
| `event_status_raw` | `varchar(40)` | No | Exact source value. |
| `event_took_place` | `boolean` | No | True for `YES`; false/null for blank according to service semantics. |
| `validation_status` | `row_validation_status` or `varchar(32)` | Yes | Accepted state. |
| `created_at` | `timestamptz` | Yes | Defaults to now. |

Constraints:

- Unique constraint on `(dataset_id, source_row_number)`.
- Unique constraint on `(dataset_id, source_file_line_number)`.
- Check: `date_value_type = 'calendar_date'` requires `parsed_date is not null`.
- Check: `date_value_type = 'category_label'` requires `date_label is not null`.
- Check all numeric metric values are non-negative.

Foreign keys:

- `dataset_id` references `datasets(id)` with `restrict` delete.

Indexes:

- `(dataset_id, source_row_number)` unique.
- `(dataset_id, source_file_line_number)` unique.
- `(aggregation_interval, parsed_date)` for time-series queries.
- `(aggregation_interval, date_label)` for day-of-week/category analytics.
- `(event_took_place, event_name_normalised)`.
- `(dataset_id, validation_status)`.
- GIN index on `raw_values` only if raw field search is needed.

Retention/deletion:

- Records are retained with their dataset.
- Normal application routes should deactivate datasets instead of deleting records.

## Entity: `import_issues`

Stores validation errors and warnings.

| Field | Type | Required | Constraints |
| --- | --- | --- | --- |
| `id` | `uuid` | Yes | Primary key. |
| `dataset_id` | `uuid` | Yes | FK to `datasets.id`. |
| `footfall_record_id` | `uuid` | No | FK to `footfall_records.id` when a record exists. |
| `source_row_number` | `integer` | No | Data row number after the header; required for row-level issues. |
| `source_file_line_number` | `integer` | No | Physical CSV line number; useful for file lookup. |
| `rule_id` | `varchar(16)` | Yes | Example: `VAL-006`. |
| `field_name` | `varchar(120)` | No | Source field or row scope. |
| `severity` | `validation_severity` or `varchar(16)` | Yes | Error or warning. |
| `message` | `text` | Yes | User-facing message. |
| `raw_value` | `text` | No | Source value where useful. |
| `may_import_record` | `boolean` | Yes | Mirrors rule definition. |
| `created_at` | `timestamptz` | Yes | Defaults to now. |

Foreign keys:

- `dataset_id` references `datasets(id)` with `restrict` delete.
- `footfall_record_id` references `footfall_records(id)` with `set null` delete, though normal deletion is restricted.

Indexes:

- `(dataset_id, severity)`.
- `(dataset_id, source_row_number)`.
- `(dataset_id, source_file_line_number)`.
- `(rule_id)`.

Retention/deletion:

- Issues are retained for the life of the dataset.
- They are audit evidence and should not be silently removed.

## Entity: `audit_logs`

Append-only audit trail for accountability.

| Field | Type | Required | Constraints |
| --- | --- | --- | --- |
| `id` | `uuid` | Yes | Primary key. |
| `actor_user_id` | `uuid` | No | FK to `users.id`; null for anonymous failed login where user is unknown. |
| `actor_email_snapshot` | `varchar(320)` | No | Captures actor identity at time of event. |
| `action` | `varchar(80)` | Yes | Example: `auth.login.success`, `dataset.import.completed`. |
| `target_type` | `varchar(80)` | No | Example: `dataset`, `report`, `user`. |
| `target_id` | `uuid` | No | Entity ID where applicable. |
| `outcome` | `varchar(32)` | Yes | `success`, `failure`, `denied`. |
| `request_id` | `uuid` | No | Correlates logs for a request. |
| `ip_address` | `inet` | No | Optional for local demo; minimise retention. |
| `user_agent` | `text` | No | Optional for diagnostics. |
| `details` | `jsonb` | No | No passwords, full tokens or secrets. |
| `created_at` | `timestamptz` | Yes | Defaults to now. |

Foreign keys:

- `actor_user_id` references `users(id)` with `set null` delete.

Indexes:

- `(created_at desc)`.
- `(actor_user_id, created_at desc)`.
- `(action, created_at desc)`.
- `(target_type, target_id)`.

Retention/deletion:

- Append-only through application routes.
- Retain at least for the assessment/demo lifetime.
- Any future deletion policy must preserve professional accountability and be documented.

## Entity: `saved_reports`

Stores generated report metadata and optional file references.

| Field | Type | Required | Constraints |
| --- | --- | --- | --- |
| `id` | `uuid` | Yes | Primary key. |
| `title` | `varchar(180)` | Yes | Non-empty. |
| `created_by_user_id` | `uuid` | Yes | FK to `users.id`. |
| `dataset_id` | `uuid` | No | FK to `datasets.id`; null if report spans separated datasets later. |
| `report_type` | `varchar(40)` | Yes | `csv_export`, `summary_report`, `event_comparison`. |
| `status` | `report_status` or `varchar(32)` | Yes | Defaults to `queued`. |
| `filters` | `jsonb` | Yes | Interval, date range, event filters and record scope. |
| `metadata` | `jsonb` | Yes | Generation timestamp, disclaimer flags, record counts. |
| `file_path` | `text` | No | Server-side generated path/reference if persisted. |
| `file_sha256` | `char(64)` | No | Hash of generated file. |
| `generated_at` | `timestamptz` | No | Set when ready. |
| `created_at` | `timestamptz` | Yes | Defaults to now. |
| `updated_at` | `timestamptz` | Yes | Updated on change. |

Foreign keys:

- `created_by_user_id` references `users(id)` with `restrict` delete.
- `dataset_id` references `datasets(id)` with `set null` delete.

Indexes:

- `(created_by_user_id, created_at desc)`.
- `(dataset_id)`.
- `(report_type, created_at desc)`.

Retention/deletion:

- Report metadata is retained for audit.
- Generated files may be deleted under a future retention setting, but metadata and audit logs remain.

## Relationship Summary

- One user uploads many datasets.
- One user has many authentication sessions.
- One dataset has many footfall records.
- One dataset has many import issues.
- One footfall record may have many import issues.
- One user creates many audit logs, although anonymous failures may have no user ID.
- One user creates many saved reports.
- One dataset may be referenced by many saved reports.

## Traceability Guarantees

The design preserves:

- Source filename through `datasets.source_filename`.
- File identity through `datasets.file_sha256`.
- Source data row through `footfall_records.source_row_number`.
- Source file location through `footfall_records.source_file_line_number`.
- Original values through `footfall_records.raw_values`.
- Validation issues through `import_issues`.
- User action history through `audit_logs`.
- Export/report metadata through `saved_reports.filters` and `saved_reports.metadata`.
