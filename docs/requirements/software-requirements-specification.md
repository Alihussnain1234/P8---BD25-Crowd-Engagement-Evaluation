# Software Requirements Specification

Project: BD25 Crowd Insights  
Document purpose: CW1 requirements specification support  
Version: 1.0  
Date: 2026-07-30  
Status: Draft, pending coursework brief and P8 confirmation

## 1. Project Background

BD25 Crowd Insights is an individual supplementary-assessment application for analysing Bradford city-centre footfall data. The available dataset is `data/raw/city_centre_footfall.csv`, containing 826 records for `Bradford - City Centre` with daily, weekly, monthly and day-of-week-style aggregate rows. The application will use a React, TypeScript and Vite front end, a FastAPI back end, SQLAlchemy and Pydantic for data modelling and validation, PostgreSQL for production storage, optional SQLite for local development, and automated tests across the stack.

The current source material does not include the CW1 brief, CW2 brief, P8 project description, NDA, emails or team allocation. This specification therefore treats the user instruction and inspected dataset as the available evidence and marks project-allocation confirmation as an open dependency.

## 2. Problem Statement

Bradford city-centre footfall information is held in a CSV file that mixes multiple aggregate intervals and includes event and non-event rows. Without a controlled application, users may combine incompatible aggregates, lose row-level traceability, overstate event impact as causation, or make decisions from unvalidated data. BD25 Crowd Insights must provide a secure, auditable and understandable way to import, validate, store, analyse, visualise and export this data.

## 3. Project Aim

The aim is to deliver a clean local demonstrator of a secure web application that turns Bradford city-centre footfall CSV data into validated, traceable and role-controlled analytics without silently mixing daily, weekly, monthly and day-of-week aggregates.

## 4. Measurable Objectives

- OBJ-001: Import the supplied CSV and retain all 826 source data rows with source filename, import batch and original row number.
- OBJ-002: Validate required columns, numeric fields, interval values and date/category labels, producing row-level validation messages for all rejected or warned records.
- OBJ-003: Store accepted records in a relational database with no silent loss of raw row traceability.
- OBJ-004: Provide dashboard filters for interval, date range where applicable, event status and event name.
- OBJ-005: Prevent incompatible aggregates from being combined unless the user explicitly selects a compatible comparison mode.
- OBJ-006: Provide at least four analysis views: overview totals, time trend, interval comparison and event comparison.
- OBJ-007: Export filtered results and report summaries with metadata describing filters, source import and generation time.
- OBJ-008: Enforce role-based permissions in API endpoints and verify them with automated tests.
- OBJ-009: Demonstrate the application locally using documented commands and sample data.
- OBJ-010: Produce a traceability matrix connecting requirements to planned CW2 tests.

## 5. Stakeholders

- Student developer: builds and demonstrates the individual supplementary-assessment solution.
- Module assessors: evaluate CW1 requirements, CW2 testing and final implementation.
- Viewers: inspect prepared dashboards and exported reports.
- Analysts: import, explore and interpret footfall data.
- Administrators: manage data imports, users and audit records.
- Bradford city-centre decision makers: potential beneficiaries of reliable footfall insight.
- Public and visitors: indirectly affected by decisions informed by the analysis.

## 6. User Roles

### Viewer

A Viewer can access approved dashboards, apply permitted filters, inspect charts and download authorised reports. A Viewer cannot upload data, change validation decisions, administer users or access audit-management controls.

### Analyst

An Analyst can do everything a Viewer can do and can import datasets, review validation outcomes, create analysis views and generate exports. An Analyst cannot manage users or delete import batches.

### Administrator

An Administrator can manage users and roles, configure retention and audit settings, view audit logs and disable or supersede import batches. Administrative permissions must be enforced by the API.

## 7. Project Scope

### In Scope

- Secure CSV import for Bradford city-centre footfall data.
- Data validation, row-level traceability and import-batch tracking.
- Storage in PostgreSQL, with SQLite allowed for simple local demonstration.
- API endpoints for health, authentication, import, validation results, analytics, exports and audit summaries.
- Dashboard visualisations using Recharts or Plotly.
- Role-based access control for Viewer, Analyst and Administrator.
- Export of filtered data and report summaries.
- Automated test planning and traceability for CW2.
- Local demonstration through documented setup commands.

### Out Of Scope

- Live sensor integration or real-time monitoring.
- Personal tracking, facial recognition or device fingerprinting.
- Treating event correlations as proof that an event caused a footfall change.
- Production cloud deployment unless later required by the brief.
- Integration with payment, ticketing, transport or external event systems.
- Building optional machine-learning features before the MVP is complete.

## 8. Assumptions

- ASM-001: The supplied CSV is the primary dataset for the application unless the P8 description later contradicts this.
- ASM-002: Blank `Event Name` values represent non-event or unspecified-event rows and are not automatically corrupted data.
- ASM-003: The `Date` column can contain a calendar date or, for some aggregate records, a category label such as a weekday name.
- ASM-004: The application is assessed as a local demonstrator, not a hosted production service.
- ASM-005: The dataset does not contain personal data, but security and audit controls are still required for professional practice.

## 9. Constraints

- CON-001: Daily, weekly, monthly and day-of-week aggregates must never be combined silently.
- CON-002: Uploaded raw data must remain traceable to its source row.
- CON-003: Security permissions must be enforced by the API, not only by hiding interface elements.
- CON-004: Event comparisons must be labelled as descriptive comparisons, not proof of causation.
- CON-005: The application must support a clean local demonstration without requiring production infrastructure.
- CON-006: Current environment lacks `git`, `docker` and `psql` on PATH, so implementation verification may need those installed or documented alternatives.

## 10. Functional Requirements

| ID | Priority | Requirement | Acceptance Threshold |
| --- | --- | --- | --- |
| FR-001 | Must | The system shall allow an Analyst or Administrator to upload a CSV dataset for import. | Upload endpoint accepts `.csv` files up to 20 MB and rejects other extensions with HTTP 400. |
| FR-002 | Must | The system shall validate that uploaded CSV files contain the required 11 columns from the inspected dataset. | Missing or renamed required columns produce a failed import with the missing column names listed. |
| FR-003 | Must | The system shall create an import batch for each upload. | Each batch stores unique batch ID, filename, upload time, uploader ID, row count and status. |
| FR-004 | Must | The system shall preserve the original source row number for every uploaded data row. | Every accepted, warned or rejected row has a 1-based CSV row number after the header. |
| FR-005 | Must | The system shall parse and store `area`, `Interval`, `Date`, footfall metrics, event name and event marker fields. | All 11 source columns are represented in stored raw-row or normalised-record data. |
| FR-006 | Must | The system shall validate `Interval` values against `daily`, `weekly`, `monthly` and `dayOfWeek`. | Values outside the allowed set are rejected with row-level errors. |
| FR-007 | Must | The system shall support calendar-date rows and non-calendar category labels in the source `Date` column. | Calendar dates are stored as dates; weekday labels are stored as category labels without failed import solely for not being dates. |
| FR-008 | Must | The system shall validate numeric footfall fields as non-negative decimal values. | Blank, non-numeric or negative values in numeric metric fields are rejected with row-level errors. |
| FR-009 | Must | The system shall not treat blank event names as corrupted data by default. | Blank event names are accepted when `Event took place` is blank. |
| FR-010 | Must | The system shall flag rows where `Event took place` is `YES` but `Event Name` is blank. | Such rows are accepted with a warning unless later brief rules require rejection. |
| FR-011 | Must | The system shall present import validation results to Analysts and Administrators. | Results include total rows, accepted rows, rejected rows, warning rows and downloadable row-level messages. |
| FR-012 | Must | The system shall store accepted records in a database after validation. | A successful import creates queryable records linked to their import batch and source row. |
| FR-013 | Must | The system shall prevent unauthorised users from importing data. | Viewer import attempts return HTTP 403 in API tests. |
| FR-014 | Must | The system shall provide an overview dashboard for authorised users. | Dashboard displays total footfall, average footfall, total visiting and total passing-through for selected filters. |
| FR-015 | Must | The system shall provide interval filtering before showing aggregate analytics. | Analytics requests must include or default to one interval type and disclose that interval in the response. |
| FR-016 | Must | The system shall never silently combine daily, weekly, monthly and day-of-week aggregates. | Requests that mix intervals return separate series or an explicit validation error. |
| FR-017 | Must | The system shall provide date-range filtering for records with parseable calendar dates. | Date filters include records whose parsed date falls within the inclusive range and exclude category-label rows unless explicitly requested. |
| FR-018 | Should | The system shall provide event-name and event-status filters. | Users can filter event rows, non-event rows and named events. |
| FR-019 | Must | The system shall provide a time-trend visualisation for parseable date records. | Chart data is sorted by date and contains no category-label rows. |
| FR-020 | Must | The system shall provide a day-of-week or category comparison view for category-label aggregate records. | Category rows are charted separately from dated time-series rows. |
| FR-021 | Should | The system shall provide event comparison views. | Event views compare selected event and non-event records with visible filters and confidence wording. |
| FR-022 | Must | The system shall label event comparisons as descriptive, not causal. | UI and export text include a warning that comparisons do not prove causation. |
| FR-023 | Must | The system shall expose API endpoints for dashboard summary, trend data, interval comparison and event comparison. | Each endpoint returns JSON with filters, interval, metrics and source batch metadata. |
| FR-024 | Should | The system shall provide a data-quality page. | Page lists validation warning counts by type and affected source rows. |
| FR-025 | Must | The system shall export filtered data as CSV. | Exported CSV includes visible filter metadata or a companion metadata header/section. |
| FR-026 | Should | The system shall export report summaries as PDF or printable HTML. | Export includes title, generation timestamp, filters, charts or chart data, and causation disclaimer where relevant. |
| FR-027 | Must | The system shall authenticate users before allowing access to protected API endpoints. | Unauthenticated protected requests return HTTP 401. |
| FR-028 | Must | The system shall enforce Viewer, Analyst and Administrator permissions in API authorization logic. | Role-permission matrix tests cover allowed and denied actions for each role. |
| FR-029 | Must | The system shall record audit events for login, import, validation, export and administrative actions. | Audit rows include actor, action, timestamp, target entity and outcome. |
| FR-030 | Should | The system shall allow Administrators to deactivate an import batch without deleting row-level audit history. | Deactivated batches are excluded from default analytics but remain auditable. |
| FR-031 | Should | The system shall provide clear empty, loading and error states in the front end. | Core dashboard states are covered by component tests. |
| FR-032 | Could | The system shall provide saved filter presets for Analysts. | Presets store owner, filter values and creation time. |
| FR-033 | Could | The system shall provide baseline forecasting after MVP completion. | Forecasting is clearly labelled experimental and includes error metrics. |

## 11. Non-Functional Requirements

| ID | Priority | Requirement | Acceptance Threshold |
| --- | --- | --- | --- |
| NFR-001 | Must | Local setup shall be reproducible from documented commands. | A clean machine with Node.js, Python and either Docker or SQLite fallback can run the demonstration following README steps. |
| NFR-002 | Must | API permissions shall be enforced server-side. | Automated API tests prove forbidden role actions return HTTP 401 or 403. |
| NFR-003 | Must | The system shall protect uploaded files from arbitrary path writes. | Upload handling stores files in configured storage and strips client-supplied paths. |
| NFR-004 | Must | The system shall not log secrets or full authentication tokens. | Test or code review confirms logs contain no password or bearer-token values. |
| NFR-005 | Must | Import validation for the supplied 826-row dataset shall complete within 5 seconds on a typical local development machine. | Pytest performance test or timed script records under 5 seconds. |
| NFR-006 | Should | Dashboard summary API requests over the supplied dataset shall respond within 1 second locally. | API test records p95 under 1 second for representative filters. |
| NFR-007 | Must | Front-end dashboard initial render shall complete within 3 seconds after API response on a local demonstration machine. | Playwright test measures visible dashboard content within 3 seconds after network response. |
| NFR-008 | Must | The user interface shall meet WCAG 2.2 AA-oriented checks for core flows. | Automated accessibility scan has no critical violations for login, dashboard, import and export views. |
| NFR-009 | Must | Interactive controls shall be keyboard operable. | Playwright tests complete login, filter and export flows without mouse actions. |
| NFR-010 | Must | Charts shall provide accessible text alternatives or data tables. | Each chart view exposes equivalent tabular values or ARIA-labelled summary text. |
| NFR-011 | Must | The database schema shall support row-level traceability. | Accepted records include foreign keys to import batch and source row number. |
| NFR-012 | Must | The system shall maintain audit records for accountability. | Audit records are append-only through normal application routes. |
| NFR-013 | Should | Automated tests shall cover core back-end validation and authorization. | Pytest coverage includes import validation, role authorization and analytics interval handling. |
| NFR-014 | Should | Automated tests shall cover core front-end states. | Vitest/RTL coverage includes dashboard rendering, validation summary and role-based UI states. |
| NFR-015 | Should | End-to-end tests shall cover the critical local demonstration journey. | Playwright covers login, import sample data, view dashboard, filter and export. |
| NFR-016 | Must | Error messages shall be understandable without exposing stack traces. | API errors return stable codes and user-safe messages; stack traces are absent from production-mode responses. |
| NFR-017 | Should | The application shall use maintainable typed interfaces between front end and back end. | API response schemas are defined with Pydantic and consumed through TypeScript types or documented contracts. |
| NFR-018 | Could | The app shall support PostgreSQL in production and SQLite for simple local development. | Configuration selects database by environment variable and tests run against SQLite. |

## 12. User Stories With Acceptance Criteria

Detailed user stories are maintained in `docs/requirements/user-stories.md`. Summary:

| ID | Role | Story | Priority | Related FRs |
| --- | --- | --- | --- | --- |
| US-001 | Administrator | Sign in securely and reach the admin area. | Must | FR-027, FR-028 |
| US-002 | Analyst | Upload the Bradford footfall CSV and receive validation results. | Must | FR-001, FR-002, FR-003, FR-011 |
| US-003 | Analyst | Investigate row-level validation warnings and errors. | Must | FR-004, FR-007, FR-008, FR-010, FR-011 |
| US-004 | Viewer | View an overview dashboard for a selected interval. | Must | FR-014, FR-015, FR-016 |
| US-005 | Viewer | Filter trend data by date range. | Must | FR-017, FR-019 |
| US-006 | Analyst | Compare event and non-event records without causal wording. | Should | FR-018, FR-021, FR-022 |
| US-007 | Viewer | Inspect day-of-week/category aggregates separately from dated trends. | Must | FR-007, FR-016, FR-020 |
| US-008 | Analyst | Export filtered data with source and filter metadata. | Must | FR-025 |
| US-009 | Analyst | Export a report summary for a CW demonstration. | Should | FR-026 |
| US-010 | Administrator | Review audit history for imports and exports. | Must | FR-029 |
| US-011 | Administrator | Deactivate a flawed import batch without destroying evidence. | Should | FR-030 |
| US-012 | Viewer | Use the core dashboard with keyboard and accessible chart alternatives. | Must | NFR-008, NFR-009, NFR-010 |

## 13. Use-Case Descriptions

### UC-001: Authenticate User

- Primary actor: Viewer, Analyst or Administrator.
- Preconditions: User account exists.
- Main flow: User submits credentials; API validates credentials; system returns authenticated session/token; UI routes the user according to role.
- Alternative flow: Invalid credentials return a safe error message.
- Postconditions: Audit event records success or failure.
- Related requirements: FR-027, FR-028, FR-029, NFR-004, NFR-016.

### UC-002: Import Footfall CSV

- Primary actor: Analyst or Administrator.
- Preconditions: User is authenticated and has import permission.
- Main flow: User uploads CSV; API creates import batch; system validates header and rows; accepted records are stored; validation summary is shown.
- Alternative flow: Invalid file type or missing columns returns a failed import result.
- Postconditions: Import batch and row-level outcomes are auditable.
- Related requirements: FR-001 to FR-012, FR-029, NFR-003, NFR-005, NFR-011.

### UC-003: Review Validation Results

- Primary actor: Analyst.
- Preconditions: Import batch exists.
- Main flow: User opens validation results; system shows counts, row numbers, warnings and errors; user filters messages by severity.
- Alternative flow: User lacks permission and API returns HTTP 403.
- Postconditions: User can decide whether data is suitable for analysis.
- Related requirements: FR-004, FR-007, FR-008, FR-010, FR-011, FR-013.

### UC-004: View Overview Dashboard

- Primary actor: Viewer.
- Preconditions: User is authenticated and accepted records exist.
- Main flow: User selects interval and filters; API returns summary metrics; UI displays totals and averages with source metadata.
- Alternative flow: No matching records shows an empty state.
- Postconditions: User sees a non-mixed aggregate summary.
- Related requirements: FR-014, FR-015, FR-016, FR-031, NFR-006.

### UC-005: Analyse Time Trend

- Primary actor: Viewer or Analyst.
- Preconditions: Records with parseable dates exist.
- Main flow: User selects interval and date range; system returns sorted dated records; UI shows chart and table.
- Alternative flow: Category-label rows are excluded unless a category view is selected.
- Postconditions: User can inspect trend values without mixed interval data.
- Related requirements: FR-017, FR-019, NFR-010.

### UC-006: Compare Event Records

- Primary actor: Analyst.
- Preconditions: Event and non-event records exist.
- Main flow: User selects event filter and interval; system returns descriptive comparison; UI shows disclaimer that comparison is not causal proof.
- Alternative flow: If comparison filters mix incompatible intervals, system refuses or separates the result.
- Postconditions: User receives cautious event analysis.
- Related requirements: FR-018, FR-021, FR-022.

### UC-007: Export Filtered Data

- Primary actor: Viewer or Analyst, depending on permission.
- Preconditions: User is authenticated and has export permission.
- Main flow: User applies filters; requests export; system generates CSV or report summary with metadata; audit event is recorded.
- Alternative flow: No matching records produces an empty export with metadata or a clear no-data message.
- Postconditions: Export is traceable to filters and source batch.
- Related requirements: FR-025, FR-026, FR-029.

### UC-008: Administer Users And Imports

- Primary actor: Administrator.
- Preconditions: User is authenticated as Administrator.
- Main flow: Administrator reviews users, roles, audit events and import batches; may deactivate an import batch.
- Alternative flow: Viewer or Analyst attempts are rejected by the API.
- Postconditions: Administrative action is audited and does not destroy source traceability.
- Related requirements: FR-028, FR-029, FR-030, NFR-012.

## 14. Data Requirements

- DR-001: The system shall retain the raw uploaded filename and import timestamp for each dataset import.
- DR-002: The system shall retain the original source row number for every row processed.
- DR-003: Required CSV columns are `Event Name`, `area`, `Interval`, `Date`, `Total Footfall`, `Average Footfall`, `Total Visiting`, `Average Visiting`, `Total Passing through`, `Average Passing through`, `Event took place`.
- DR-004: Numeric metrics shall be stored using decimal-capable database types, not integer-only fields.
- DR-005: `Interval` shall be stored as a controlled value and used in all analytics grouping logic.
- DR-006: Calendar dates shall be stored separately from category labels derived from the source `Date` column.
- DR-007: Blank event names shall remain blank or null and shall not be replaced with invented names.
- DR-008: Event markers shall preserve the source value and may additionally be normalised to a boolean event flag.
- DR-009: Exports shall include enough metadata to reproduce the query: filters, interval, import batch, generation time and user.
- DR-010: Deactivated import batches shall remain stored for audit unless a later retention policy requires removal.

## 15. Security And Privacy Requirements

- SPR-001: All protected API endpoints shall require authentication.
- SPR-002: Authorization shall be checked in the API for every import, export, audit and administrative action.
- SPR-003: Passwords, if implemented locally, shall be hashed with a current password-hashing algorithm and never stored in plain text.
- SPR-004: Uploaded files shall be type-checked, size-limited and stored using server-generated names.
- SPR-005: Error responses shall not expose stack traces, database connection strings or filesystem paths.
- SPR-006: The application shall minimise personal data collection to user accounts needed for authentication and audit.
- SPR-007: Audit logs shall identify user actions but shall not record passwords or secret tokens.

Related requirements: FR-001, FR-013, FR-027, FR-028, FR-029, NFR-002 to NFR-004, NFR-016.

## 16. Accessibility Requirements

- AR-001: Core pages shall use semantic headings and landmark regions.
- AR-002: All form controls shall have programmatically associated labels.
- AR-003: Keyboard users shall be able to complete login, filtering, import review and export.
- AR-004: Charts shall have table or text equivalents.
- AR-005: Colour shall not be the only way validation severity or trend status is communicated.
- AR-006: Visible focus states shall be present for interactive controls.

Related requirements: NFR-008, NFR-009, NFR-010.

## 17. Performance Requirements

- PR-001: Import validation of the supplied 826-row dataset shall complete within 5 seconds locally.
- PR-002: Dashboard summary API requests over the supplied dataset shall respond within 1 second locally for representative filters.
- PR-003: Export generation for the supplied dataset shall complete within 5 seconds locally.
- PR-004: Initial dashboard content shall be visible within 3 seconds after successful API response.
- PR-005: Analytics endpoints shall support pagination or bounded result sizes where responses exceed 1,000 rows.

Related requirements: NFR-005, NFR-006, NFR-007.

## 18. Audit And Accountability Requirements

- AAR-001: The system shall audit authentication success and failure events.
- AAR-002: The system shall audit each upload attempt and final import status.
- AAR-003: The system shall audit validation-result downloads and report exports.
- AAR-004: The system shall audit role changes and import-batch deactivation.
- AAR-005: Audit entries shall contain timestamp, actor, action, target identifier, outcome and request correlation ID where practical.
- AAR-006: Normal application use shall not allow users to edit or delete audit records.

Related requirements: FR-003, FR-004, FR-029, FR-030, NFR-012.

## 19. Reporting And Export Requirements

- RER-001: CSV exports shall include filtered records and query metadata.
- RER-002: Report summaries shall include title, generation time, selected filters, interval type, source batch and key metrics.
- RER-003: Event comparison exports shall include the non-causation disclaimer.
- RER-004: Exports shall preserve source row traceability by including source row number or a traceable record identifier.
- RER-005: Export actions shall be audited.

Related requirements: FR-025, FR-026, FR-029.

## 20. Traceability Preparation For CW2 Testing

The traceability matrix in `docs/requirements/requirements-traceability-matrix.md` links functional and non-functional requirements to user stories, use cases, risks and planned tests. CW2 testing should create automated or manual test cases using the planned test IDs from that matrix.

Minimum CW2 test groups:

- Back-end validation tests for FR-001 to FR-012.
- Authorization tests for FR-013, FR-027 and FR-028.
- Analytics interval-separation tests for FR-015, FR-016, FR-019 and FR-020.
- Event-comparison wording tests for FR-021 and FR-022.
- Export metadata tests for FR-025 and FR-026.
- Accessibility and keyboard tests for NFR-008 to NFR-010.
- Performance checks for NFR-005 to NFR-007.

## 21. Prioritisation

### Must

FR-001 to FR-017, FR-019, FR-020, FR-022, FR-023, FR-025, FR-027 to FR-029, NFR-001 to NFR-005, NFR-007 to NFR-012, NFR-016.

### Should

FR-018, FR-021, FR-024, FR-026, FR-030, FR-031, NFR-006, NFR-013 to NFR-015, NFR-017.

### Could

FR-032, FR-033, NFR-018.

### Won't

- Live sensor ingestion for real-time monitoring.
- Personal surveillance, facial recognition or device tracking.
- Causal claims that events caused footfall changes.
- Production cloud deployment during the CW1 requirements phase.
- Optional machine-learning work before the MVP is implemented and tested.

## 22. Risks And Mitigations

The risk register is maintained in `docs/requirements/risk-register.md`. Highest-priority risks are:

- RR-001: Missing P8/CW brief causes scope mismatch.
- RR-002: Mixed aggregate intervals cause misleading analytics.
- RR-003: Event comparisons are misread as causal claims.
- RR-004: Row traceability is lost during import.
- RR-005: API authorization is incomplete.

## 23. Legal, Social, Ethical And Professional Considerations

- LSEP-001: Avoid personal surveillance. The project shall analyse aggregate footfall data only.
- LSEP-002: Avoid misleading claims. Event comparisons shall be framed as descriptive and exploratory.
- LSEP-003: Maintain professional accountability. Imports, exports and administrative actions shall be auditable.
- LSEP-004: Protect assessment integrity. The system shall be developed individually for the supplementary assessment and documented transparently.
- LSEP-005: Respect confidentiality. Any NDA or coursework restrictions supplied later shall be incorporated before implementation or submission.
- LSEP-006: Support inclusive access. Core workflows shall be keyboard-accessible and understandable without relying only on colour.

## 24. Environmental And Economic Considerations

- EEC-001: Local demonstration shall avoid unnecessary always-on services where SQLite is sufficient for development.
- EEC-002: Docker Compose shall be used for repeatability when available, but the project should document lower-resource local alternatives.
- EEC-003: Efficient data queries shall avoid repeatedly reprocessing the full CSV for every dashboard request.
- EEC-004: The application shall prioritise open-source tools from the intended stack to reduce licensing cost.
- EEC-005: Optional machine-learning features shall only be added if they produce assessment value that justifies the added compute and complexity.

## 25. Known Limitations

- The P8 description and coursework briefs are not present, so final scope may need adjustment.
- The dataset contains only one observed area, `Bradford - City Centre`, so multi-area analytics are not currently justified.
- The dataset mixes daily, weekly, monthly and day-of-week/category rows, requiring careful filtering and display.
- Seven rows contain weekday names in the `Date` column while marked `monthly`; the application must preserve them as category labels until source meaning is confirmed.
- No production hosting target is confirmed.
- Local environment currently lacks `git`, `docker` and `psql` on PATH.

