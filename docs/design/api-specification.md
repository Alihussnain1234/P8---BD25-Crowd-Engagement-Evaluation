# API Specification

API style: REST JSON over HTTPS in production, HTTP allowed only for local development  
Base path: `/api/v1`  
Authentication: secure HTTP-only session cookie  
Error format: stable machine code plus user-safe message, no stack traces

## Roles

| Role | API meaning |
| --- | --- |
| Public | Unauthenticated caller. |
| Viewer | Authenticated user who can view dashboards and authorised exports. |
| Analyst | Viewer plus dataset import, validation review, event analysis and report generation. |
| Administrator | Full application administration and audit access. |

## Common Response Shapes

Error response:

```json
{
  "error": {
    "code": "string",
    "message": "User-safe message",
    "details": {},
    "request_id": "uuid"
  }
}
```

Paged list response:

```json
{
  "items": [],
  "page": 1,
  "page_size": 50,
  "total_items": 826
}
```

Analytics metadata included in analytics/export responses:

```json
{
  "filters": {},
  "aggregation_interval": "daily",
  "interval_mode": "single",
  "dataset_ids": ["uuid"],
  "record_count": 100,
  "category_rows_excluded": true,
  "generated_at": "2026-07-30T00:00:00Z"
}
```

## Endpoint Access Matrix

| Method | Endpoint | Purpose | Access |
| --- | --- | --- | --- |
| `POST` | `/auth/login` | Authenticate user. | Public |
| `POST` | `/auth/logout` | End current session/token. | Viewer, Analyst, Administrator |
| `GET` | `/auth/me` | Return current-user session. | Viewer, Analyst, Administrator |
| `POST` | `/auth/change-password` | Change current user's password. | Viewer, Analyst, Administrator |
| `POST` | `/datasets/validate` | Validate uploaded CSV without final import. | Analyst, Administrator |
| `POST` | `/datasets/import` | Validate and import uploaded CSV. | Analyst, Administrator |
| `GET` | `/datasets` | List datasets/import batches. | Viewer, Analyst, Administrator |
| `GET` | `/datasets/{dataset_id}` | Retrieve dataset/import-batch detail. | Viewer, Analyst, Administrator |
| `GET` | `/datasets/{dataset_id}/issues` | Retrieve import issues. | Analyst, Administrator |
| `GET` | `/footfall-records` | Search imported footfall records. | Viewer, Analyst, Administrator |
| `GET` | `/analytics/summary` | Summary metrics. | Viewer, Analyst, Administrator |
| `GET` | `/analytics/time-series` | Dated trend data. | Viewer, Analyst, Administrator |
| `GET` | `/analytics/day-of-week` | Category/day-of-week analytics. | Viewer, Analyst, Administrator |
| `GET` | `/analytics/event-comparison` | Descriptive event comparison. | Analyst, Administrator |
| `GET` | `/exports/csv` | Generate filtered CSV export. | Viewer, Analyst, Administrator |
| `POST` | `/reports` | Generate and save a report. | Analyst, Administrator |
| `GET` | `/reports` | List saved reports. | Viewer, Analyst, Administrator |
| `GET` | `/reports/{report_id}` | Retrieve report metadata/download link. | Viewer, Analyst, Administrator |
| `GET` | `/users` | List users. | Administrator |
| `POST` | `/users` | Create user. | Administrator |
| `PATCH` | `/users/{user_id}` | Update display name, role or status. | Administrator |
| `GET` | `/audit-logs` | Search audit logs. | Administrator |

All protected endpoints must reject unauthenticated callers with HTTP 401. Authenticated callers without the required role must receive HTTP 403. UI hiding is not sufficient.

## Authentication Endpoints

### `POST /auth/login`

Request:

```json
{
  "email": "admin@example.test",
  "password": "password"
}
```

Response `200`:

```json
{
  "user": {
    "id": "uuid",
    "email": "admin@example.test",
    "display_name": "Administrator",
    "role": "administrator"
  },
  "expires_at": "2026-07-30T12:00:00Z"
}
```

Audit: `auth.login.success` or `auth.login.failure`.

Implementation:

- Response sets an HTTP-only `bd25_session` cookie by default.
- Session lifetime defaults to 480 minutes through `AUTH_SESSION_MINUTES`.
- Failed login attempts use the same public error for invalid password, unknown account and inactive account: `Invalid email or password.`
- Passwords are hashed with Argon2 for all new or changed passwords.
- Login protection limits repeated failures by email/IP key according to `LOGIN_RATE_LIMIT_ATTEMPTS` and `LOGIN_RATE_LIMIT_WINDOW_SECONDS`.

### `POST /auth/logout`

Invalidates the current session/token where stateful sessions are used.

Audit: `auth.logout`.

### `GET /auth/me`

Returns the authenticated user and permissions used by the UI.

### `POST /auth/change-password`

Request:

```json
{
  "current_password": "existing password",
  "new_password": "new password with at least 12 characters"
}
```

Response `200`:

```json
{
  "message": "Password changed."
}
```

Rules:

- Requires an active authenticated session.
- Verifies the current password before updating.
- Stores the new password as an Argon2 hash.
- Revokes other active sessions for the same user while preserving the current session.
- Audits success and failed current-password checks without logging either password.

## Dataset Validation And Import

### `POST /datasets/validate`

Content type: `multipart/form-data` with field `file`.

Purpose: run validation rules without committing records as imported. The API may create a temporary dataset record with status `validated`.

Implemented behaviour:

- Requires Analyst or Administrator role through API dependency checks.
- Accepts files with `.csv` extension and CSV-like content type only.
- Enforces `CSV_UPLOAD_MAX_BYTES`, default `5000000`.
- Parses with Python's structured CSV parser and rejects malformed rows with too many values.
- Returns all file and row-level errors/warnings without inserting datasets or records.
- Audits `dataset.validation.completed`.

Response `200`:

```json
{
  "filename": "city_centre_footfall.csv",
  "checksum_sha256": "sha256",
  "total_rows": 826,
  "accepted_rows": 210,
  "warning_rows": 616,
  "rejected_rows": 0,
  "issue_count": 828,
  "error_count": 0,
  "warning_count": 828,
  "duplicate_import_exists": false,
  "existing_dataset_id": null,
  "can_import": true,
  "issues": [
    {
      "source_row_number": 820,
      "source_file_line_number": 821,
      "rule_id": "VAL-006",
      "severity": "warning",
      "field_name": "Date",
      "message": "Date contains a weekday category label and will be stored as a label, not a calendar date."
    }
  ]
}
```

Validation rule coverage: `VAL-001` to `VAL-018`.

### `POST /datasets/import`

Content type: `multipart/form-data` with field `file`.

Purpose: validate and persist accepted or warning records. Error-level rows are not inserted as analytics-ready `footfall_records`, but their raw row and issues should remain traceable through the dataset/import issue model where practical.

Response `201`: dataset summary with counts and issue summary.

Audit: `dataset.import.completed`, `dataset.import.failed` or `dataset.import.duplicate_blocked`.

Implemented behaviour:

- Requires Analyst or Administrator role through API dependency checks.
- Re-runs validation at import time rather than trusting a previous preview.
- Uses SHA-256 file checksum to detect accidental duplicate imports.
- Returns `409 DUPLICATE_DATASET` unless `confirm_duplicate=true` is provided.
- Inserts one `datasets` row, accepted/warning `footfall_records`, and all row-level `import_issues` in one transaction.
- Rejects file-level validation failures before creating a dataset.
- Preserves `source_row_number`, `source_file_line_number`, raw values, normalised values and validation status.

Supplied dataset verification, 2026-07-30:

- `total_rows`: 826
- `accepted_rows`: 210
- `warning_rows`: 616
- `rejected_rows`: 0
- `warning_count`: 828
- `error_count`: 0
- Key warning causes: blank event fields, repeated date labels, weekday date labels and interval-specific outliers.

## Dataset Listing And Issues

### `GET /datasets`

Query parameters: `status`, `uploaded_by`, `from`, `to`, `page`, `page_size`.

Returns dataset summaries with row counts and status.

### `GET /datasets/{dataset_id}`

Returns one dataset with counts, timestamps and deactivation status.

### `GET /datasets/{dataset_id}/issues`

Query parameters: `severity`, `rule_id`, `source_row_number`, `page`, `page_size`.

Returns row-level validation issues.

## Footfall Record Search

### `GET /footfall-records`

Query parameters:

- `dataset_id`
- `interval`
- `date_from`
- `date_to`
- `date_label`
- `event_took_place`
- `event_name`
- `validation_status`
- `source_row_number`
- `page`
- `page_size`

Rules:

- `date_from` and `date_to` filter `parsed_date` only.
- Category-label rows are returned only when `date_label` or category mode is requested.
- Responses include source data row number, physical file line number and dataset ID.

## Analytics Endpoints

### `GET /analytics/summary`

Required query parameter: `interval`, unless `interval_mode=separate` is provided.

Optional filters: `dataset_id`, `date_from`, `date_to`, `event_took_place`, `event_name`.

Response includes totals, averages, record count, selected interval and whether category rows were excluded.

### `GET /analytics/time-series`

Required query parameter: `interval`.

Rules:

- Uses only records with `date_value_type = calendar_date`.
- Sorts by `parsed_date`.
- Rejects mixed intervals with HTTP 400 and code `MIXED_INTERVAL_NOT_ALLOWED`.

### `GET /analytics/day-of-week`

Purpose: category/day-of-week analytics.

Rules:

- Uses `date_label` category rows and optionally the `dayOfWeek` interval.
- Does not mix category labels into dated time-series output.

### `GET /analytics/event-comparison`

Access: Analyst, Administrator.

Required query parameter: `interval`.

Rules:

- Returns descriptive comparison data only.
- Includes `non_causation_disclaimer`.
- Rejects mixed interval comparisons unless `interval_mode=separate`.

## Export And Reports

### `GET /exports/csv`

Generates a filtered CSV.

Required metadata:

- Filters.
- Selected interval or interval-separation mode.
- Dataset IDs.
- Generated timestamp.
- Source data row numbers and physical file line numbers.

Audit: `export.csv.generated`.

### `POST /reports`

Request:

```json
{
  "title": "November weekly event comparison",
  "report_type": "event_comparison",
  "filters": {
    "interval": "weekly",
    "event_name": "Tower of now"
  }
}
```

Response `201`: saved report metadata.

Reports that include event comparisons must include the non-causation disclaimer.

Audit: `report.generated`.

### `GET /reports`

Lists saved report metadata.

### `GET /reports/{report_id}`

Returns saved report metadata and, where available, download URL/reference.

## User Management

### `GET /users`

Administrator-only list with pagination and role/status filters.

### `POST /users`

Administrator-only create user endpoint.

Required fields: `email`, `display_name`, `role`, temporary password or invite mechanism.

Audit: `user.created`.

### `PATCH /users/{user_id}`

Administrator-only update endpoint.

Allowed changes: `display_name`, `role`, `status`.

Audit: `user.updated`, `user.disabled` or `user.role_changed`.

## Audit Logs

### `GET /audit-logs`

Administrator-only.

Query parameters: `actor_user_id`, `action`, `target_type`, `target_id`, `from`, `to`, `page`, `page_size`.

Returns append-only audit entries. Audit details must not include secrets.
