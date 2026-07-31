# System Architecture

Project: BD25 Crowd Insights  
Status: Design phase only, no application features implemented  
Related inputs: SRS, data dictionary, data-quality report, import validation rules

## Architecture Summary

BD25 Crowd Insights uses a three-tier architecture:

1. React browser interface: TypeScript/Vite single-page application for login, dashboards, import review, analysis, reports, administration and help.
2. FastAPI application/API layer: authentication, role-based authorization, CSV validation/import, analytics, export generation and audit logging.
3. PostgreSQL persistence layer: relational storage for users, datasets, footfall records, import issues, audit logs and saved reports.

SQLite may be used only as a local demonstration fallback. The production design target is PostgreSQL.

## Tier Responsibilities

| Tier | Responsibilities | Must not do |
| --- | --- | --- |
| React browser interface | Render role-appropriate navigation, collect filters, display charts/tables, show validation issues, request exports. | Enforce security by itself, silently combine interval types, rewrite source data. |
| FastAPI application/API | Enforce authentication and authorization, validate uploads, parse normalised values, preserve raw row data, run analytics, generate exports, write audit logs. | Trust hidden UI controls for permissions, make causal event claims, mutate source CSV in place. |
| PostgreSQL persistence | Store durable users, datasets, source-row traceability, normalised records, validation issues, audit events and report metadata. | Store plain-text passwords, cascade-delete audit evidence during normal operation. |

## Main Components

| Component | Tier | Design purpose |
| --- | --- | --- |
| Auth UI | React | Login/logout, session-expiry messaging, current user display. |
| Dashboard UI | React | Overview metrics, interval filter, trend chart, accessible data tables. |
| Import UI | React | Dataset upload, validation summary, row-level issue review. |
| Explorer UI | React | Footfall record search by interval, date, event, validation status and source row. |
| Event Analysis UI | React | Descriptive event comparison with non-causation disclaimer. |
| Reports UI | React | CSV export and saved report generation/retrieval. |
| Admin UI | React | User and role management. |
| Audit UI | React | Searchable audit-log inspection. |
| Auth API | FastAPI | Credential verification, token/session lifecycle, current-user endpoint. |
| Dataset API | FastAPI | Validate CSV, import accepted rows, list datasets and issues. |
| Analytics API | FastAPI | Summary, time-series, day-of-week/category and event-comparison endpoints. |
| Export API | FastAPI | CSV export and report generation. |
| User API | FastAPI | Administrator-only user management. |
| Audit API | FastAPI | Administrator-only audit retrieval and internal audit writes. |
| Repository layer | FastAPI | SQLAlchemy database access and transactions. |
| PostgreSQL schema | PostgreSQL | Durable relational data model. |

## Deployment View

Local demonstration should support:

- Front end served by Vite during development.
- FastAPI served locally with Uvicorn.
- PostgreSQL through Docker Compose when Docker is available.
- SQLite fallback for simple demonstration if Docker/PostgreSQL are unavailable.

The clean local demonstration must be documented in README during implementation.

## Data Flow Principles

- Uploads create a dataset/import batch before row validation starts.
- Every source row is represented with original values, source filename, data row number and physical CSV line number.
- Normalised fields are derived without overwriting raw source values.
- Validation rules create import issues linked to the dataset and row where applicable.
- Analytics queries use accepted records and must include interval metadata.
- Event-analysis outputs include a disclaimer that results are descriptive, not causal.
- Exports include filters, interval mode, source dataset metadata and row traceability.
- Login, import, validation, export and administration write audit logs.

## Must Requirement Coverage

| Must requirement | Design coverage |
| --- | --- |
| FR-001 | `POST /api/v1/datasets/validate` and `POST /api/v1/datasets/import`; upload constraints in API/security design. |
| FR-002 | Header validation rules `VAL-001` and database dataset statuses. |
| FR-003 | `datasets` table stores import batch metadata. |
| FR-004 | `footfall_records.source_row_number`, `footfall_records.source_file_line_number`, `raw_values`, `import_issues.source_row_number`. |
| FR-005 | `footfall_records` raw and normalised source-column fields. |
| FR-006 | `aggregation_interval` enum/check constraint and `VAL-004`. |
| FR-007 | Separate `source_date_value`, `parsed_date`, `date_label`, `date_value_type`. |
| FR-008 | Decimal numeric columns and validation rules `VAL-008` to `VAL-010`. |
| FR-009 | Nullable event name fields and warning-only blank-event rules. |
| FR-010 | `VAL-011` warning issue linked to row. |
| FR-011 | Import issue endpoints and import validation interface. |
| FR-012 | `footfall_records` table linked to dataset. |
| FR-013 | Endpoint role table denies Viewer import. |
| FR-014 | Summary metrics endpoint and dashboard interface. |
| FR-015 | Analytics endpoints require or disclose `interval`. |
| FR-016 | Analytics service rejects or separates mixed intervals. |
| FR-017 | Time-series endpoint filters by `parsed_date` only. |
| FR-019 | Time-series endpoint and dashboard chart/table. |
| FR-020 | Day-of-week/category endpoint and category chart/table. |
| FR-022 | Event-analysis flow, API metadata and report/export disclaimer. |
| FR-023 | Analytics endpoint set defined in API specification. |
| FR-025 | CSV export endpoint includes filters and source metadata. |
| FR-027 | Auth endpoints and security design. |
| FR-028 | API role matrix and authorization dependency. |
| FR-029 | `audit_logs` table and audited endpoint list. |
| NFR-001 | Local deployment design with PostgreSQL and SQLite fallback. |
| NFR-002 | Server-side endpoint access levels and authorization checks. |
| NFR-003 | Upload handling in security design. |
| NFR-004 | Secret/logging controls in security design. |
| NFR-005 | Import validation bounded to 826-row supplied dataset, batch transaction design. |
| NFR-007 | Interface design uses bounded dashboard queries and loading states. |
| NFR-008 | Interface specification includes WCAG-oriented requirements. |
| NFR-009 | Interface specification includes keyboard flows. |
| NFR-010 | Interface specification includes chart data tables. |
| NFR-011 | Database design preserves row-level traceability. |
| NFR-012 | Audit logs are append-only through application routes. |
| NFR-016 | API error model avoids stack traces and uses stable error codes. |

All Must-level requirements from the current SRS are covered by this design pack.

## Diagrams

- [System architecture](diagrams/system-architecture.mmd)
- [Import flow](diagrams/import-flow.mmd)
- [Authentication flow](diagrams/authentication-flow.mmd)
- [Entity relationships](diagrams/entity-relationships.mmd)
- [Event-analysis flow](diagrams/event-analysis-flow.mmd)
