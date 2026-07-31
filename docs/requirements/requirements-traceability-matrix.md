# Requirements Traceability Matrix

Version: 1.0  
Date: 2026-07-30  
Purpose: Prepare requirement-to-test traceability for CW2.

## Functional Requirement Traceability

| Requirement | Priority | User Stories | Use Cases | Planned Test IDs | Risk Links |
| --- | --- | --- | --- | --- | --- |
| FR-001 | Must | US-002 | UC-002 | T-BE-001 | RR-004, RR-007 |
| FR-002 | Must | US-002 | UC-002 | T-BE-002 | RR-006, RR-007 |
| FR-003 | Must | US-002 | UC-002 | T-BE-003 | RR-004 |
| FR-004 | Must | US-003 | UC-002, UC-003 | T-BE-004 | RR-004 |
| FR-005 | Must | US-002, US-003 | UC-002 | T-BE-005 | RR-006 |
| FR-006 | Must | US-003, US-004 | UC-002, UC-004 | T-BE-006 | RR-002 |
| FR-007 | Must | US-003, US-007 | UC-002, UC-005 | T-BE-007, T-FE-007 | RR-002, RR-006 |
| FR-008 | Must | US-003 | UC-002 | T-BE-008 | RR-006 |
| FR-009 | Must | US-003 | UC-002, UC-003 | T-BE-009 | RR-006 |
| FR-010 | Must | US-003 | UC-002, UC-003 | T-BE-010 | RR-006 |
| FR-011 | Must | US-002, US-003 | UC-003 | T-BE-011, T-FE-001 | RR-004, RR-006 |
| FR-012 | Must | US-002 | UC-002 | T-BE-012 | RR-004 |
| FR-013 | Must | US-002 | UC-003 | T-BE-013 | RR-005 |
| FR-014 | Must | US-004 | UC-004 | T-BE-014, T-FE-002 | RR-002 |
| FR-015 | Must | US-004 | UC-004 | T-BE-015, T-E2E-001 | RR-002 |
| FR-016 | Must | US-004, US-007 | UC-004, UC-006 | T-BE-016, T-E2E-002 | RR-002 |
| FR-017 | Must | US-005 | UC-005 | T-BE-017, T-FE-003 | RR-002 |
| FR-018 | Should | US-006 | UC-006 | T-BE-018, T-FE-004 | RR-003 |
| FR-019 | Must | US-005 | UC-005 | T-BE-019, T-FE-005 | RR-002 |
| FR-020 | Must | US-007 | UC-005 | T-BE-020, T-FE-007 | RR-002 |
| FR-021 | Should | US-006 | UC-006 | T-BE-021, T-FE-006 | RR-003 |
| FR-022 | Must | US-006 | UC-006 | T-FE-006, T-E2E-003 | RR-003 |
| FR-023 | Must | US-004, US-005, US-006, US-007 | UC-004, UC-005, UC-006 | T-BE-023 | RR-002 |
| FR-024 | Should | US-003 | UC-003 | T-FE-001 | RR-006 |
| FR-025 | Must | US-008 | UC-007 | T-BE-025, T-E2E-004 | RR-004, RR-008 |
| FR-026 | Should | US-009 | UC-007 | T-BE-026, T-E2E-005 | RR-003, RR-008 |
| FR-027 | Must | US-001 | UC-001 | T-BE-027, T-E2E-006 | RR-005 |
| FR-028 | Must | US-001 | UC-001, UC-008 | T-BE-028 | RR-005 |
| FR-029 | Must | US-010 | UC-001, UC-002, UC-007, UC-008 | T-BE-029 | RR-004, RR-009 |
| FR-030 | Should | US-011 | UC-008 | T-BE-030 | RR-004 |
| FR-031 | Should | US-004 | UC-004 | T-FE-008 | RR-010 |
| FR-032 | Could | US-004 | UC-004 | T-FE-009 | RR-010 |
| FR-033 | Could | US-006 | UC-006 | T-BE-033 | RR-011 |

## Non-Functional Requirement Traceability

| Requirement | Priority | Related FRs | Planned Test IDs | Risk Links |
| --- | --- | --- | --- | --- |
| NFR-001 | Must | FR-001, FR-014, FR-025 | T-E2E-000 | RR-012 |
| NFR-002 | Must | FR-013, FR-027, FR-028 | T-BE-028 | RR-005 |
| NFR-003 | Must | FR-001 | T-BE-031 | RR-007 |
| NFR-004 | Must | FR-027, FR-029 | T-SEC-001 | RR-005 |
| NFR-005 | Must | FR-001 to FR-012 | T-PERF-001 | RR-012 |
| NFR-006 | Should | FR-014 to FR-023 | T-PERF-002 | RR-012 |
| NFR-007 | Must | FR-014, FR-031 | T-E2E-007 | RR-012 |
| NFR-008 | Must | FR-031 | T-A11Y-001 | RR-010 |
| NFR-009 | Must | FR-031 | T-A11Y-002 | RR-010 |
| NFR-010 | Must | FR-019, FR-020, FR-021 | T-A11Y-003 | RR-010 |
| NFR-011 | Must | FR-004, FR-012 | T-BE-004 | RR-004 |
| NFR-012 | Must | FR-029, FR-030 | T-BE-029 | RR-009 |
| NFR-013 | Should | FR-001 to FR-030 | T-COV-001 | RR-013 |
| NFR-014 | Should | FR-014, FR-031 | T-COV-002 | RR-013 |
| NFR-015 | Should | FR-001, FR-014, FR-025 | T-E2E-001 to T-E2E-006 | RR-013 |
| NFR-016 | Must | FR-001, FR-011, FR-023 | T-BE-032 | RR-005 |
| NFR-017 | Should | FR-023 | T-CONTRACT-001 | RR-013 |
| NFR-018 | Could | FR-012 | T-BE-034 | RR-012 |

## Planned CW2 Test Catalogue

| Test ID | Level | Purpose |
| --- | --- | --- |
| T-E2E-000 | E2E/manual | Verify clean local demonstration setup from README. |
| T-BE-001 | API | Accept valid CSV upload from Analyst/Admin and reject invalid extension. |
| T-BE-002 | API | Reject CSV missing required columns and list missing names. |
| T-BE-003 | API/database | Create import batch with filename, uploader, timestamp, row count and status. |
| T-BE-004 | API/database | Preserve source row number for every processed row. |
| T-BE-005 | API/database | Store all source columns in raw or normalised structures. |
| T-BE-006 | API | Reject unsupported interval values. |
| T-BE-007 | API | Store calendar dates and weekday category labels correctly. |
| T-BE-008 | API | Reject blank, non-numeric and negative metric values. |
| T-BE-009 | API | Accept blank event name when event marker is blank. |
| T-BE-010 | API | Warn when event marker is YES and event name is blank. |
| T-BE-011 | API | Return validation summary and row-level messages. |
| T-BE-012 | Database | Store accepted records linked to batch and source row. |
| T-BE-013 | API/security | Reject Viewer import attempt with HTTP 403. |
| T-BE-014 | API | Return overview metrics for selected interval. |
| T-BE-015 | API | Require or disclose interval selection for analytics. |
| T-BE-016 | API | Refuse or separate mixed aggregate intervals. |
| T-BE-017 | API | Apply inclusive date-range filtering to parseable dates only. |
| T-BE-018 | API | Filter by event name and event status. |
| T-BE-019 | API | Return sorted time-series data for dated records. |
| T-BE-020 | API | Return category comparison data separately from dated trends. |
| T-BE-021 | API | Return event comparison data with interval and filter metadata. |
| T-BE-023 | API contract | Expose dashboard summary, trend, interval and event endpoints. |
| T-BE-025 | API/export | Generate CSV export with filters and source metadata. |
| T-BE-026 | API/export | Generate report summary with required metadata and disclaimer. |
| T-BE-027 | API/security | Reject unauthenticated protected requests with HTTP 401. |
| T-BE-028 | API/security | Verify role-permission matrix for all roles. |
| T-BE-029 | API/database | Record append-only audit events for required actions. |
| T-BE-030 | API/database | Deactivate import batch while keeping audit and row history. |
| T-BE-031 | Security | Strip client paths and restrict upload storage. |
| T-BE-032 | API | Return user-safe errors without stack traces. |
| T-BE-033 | API/model | If implemented, forecasting returns experimental label and error metrics. |
| T-BE-034 | Database | Verify database selection by environment variable. |
| T-FE-001 | Component | Show validation summary and data-quality warning states. |
| T-FE-002 | Component | Render overview dashboard metrics. |
| T-FE-003 | Component | Render date-range filter behaviour. |
| T-FE-004 | Component | Render event filters. |
| T-FE-005 | Component | Render dated trend chart/table. |
| T-FE-006 | Component/E2E | Show non-causation disclaimer in event comparisons and reports. |
| T-FE-007 | Component | Render category/day-of-week comparison separately. |
| T-FE-008 | Component | Show loading, empty and error states. |
| T-FE-009 | Component | If implemented, save and recall filter presets. |
| T-E2E-001 | E2E | Login and view dashboard with explicit interval filter. |
| T-E2E-002 | E2E | Attempt mixed interval analytics and verify refusal or separation. |
| T-E2E-003 | E2E | Verify event comparison disclaimer is visible. |
| T-E2E-004 | E2E | Export filtered CSV and inspect metadata. |
| T-E2E-005 | E2E | Export report summary and inspect metadata. |
| T-E2E-006 | E2E | Verify unauthenticated user cannot access protected dashboard. |
| T-E2E-007 | E2E/performance | Verify dashboard visible within stated local threshold. |
| T-A11Y-001 | Accessibility | Automated scan of core pages has no critical violations. |
| T-A11Y-002 | Accessibility | Complete core flow by keyboard only. |
| T-A11Y-003 | Accessibility | Verify charts expose table or text alternatives. |
| T-PERF-001 | Performance | Import validation of supplied dataset completes under 5 seconds locally. |
| T-PERF-002 | Performance | Dashboard summary API p95 response under 1 second locally. |
| T-SEC-001 | Security | Confirm logs do not contain passwords or full tokens. |
| T-COV-001 | Coverage | Back-end tests cover validation, authorization and analytics interval handling. |
| T-COV-002 | Coverage | Front-end tests cover core states and role-aware UI states. |
| T-CONTRACT-001 | Contract | Pydantic API schemas align with TypeScript client contracts. |

## Consistency Notes

- Functional requirement IDs are defined in the SRS as FR-001 through FR-033.
- Non-functional requirement IDs are defined in the SRS as NFR-001 through NFR-018.
- User story IDs are defined in the SRS summary and detailed in `user-stories.md` as US-001 through US-012.
- Risk IDs are defined in `risk-register.md` as RR-001 through RR-013.

## Actual Evidence Update

Date: 2026-07-30  
Evidence rule: `Passed` means the named automated test or inspection was actually run in this phase. `Partial` means a requirement is partly covered but blocked by an unimplemented feature or environment constraint. No blocked item is counted as passed.

### Must-Level Functional Requirements

| Requirement | Actual evidence | Status |
| --- | --- | --- |
| FR-001 | `backend/tests/test_csv_import.py::test_valid_minimal_csv_preview_and_import`; file type handling in CSV import tests. | Passed |
| FR-002 | `backend/tests/test_csv_import.py::test_missing_headers_are_reported_as_file_error`. | Passed |
| FR-003 | `backend/tests/test_csv_import.py::test_valid_minimal_csv_preview_and_import`; `test_supplied_csv_imports_successfully_with_warnings`. | Passed |
| FR-004 | `backend/tests/test_csv_import.py`, `backend/tests/test_records.py`, `backend/tests/test_models.py`. | Passed |
| FR-005 | `backend/tests/test_csv_import.py`; raw and normalised record checks in model/record tests. | Passed |
| FR-006 | `backend/tests/test_csv_import.py::test_unknown_interval_rejects_row`; analytics interval tests. | Passed |
| FR-007 | `backend/tests/test_csv_import.py::test_weekday_labels_import_transparently`; `backend/tests/test_models.py`; Data Explorer category-label test. | Passed |
| FR-008 | `backend/tests/test_csv_import.py::test_invalid_numeric_field_rejects_row`; `test_negative_values_reject_row`; constraints test. | Passed |
| FR-009 | CSV import blank-event validation tests and data profile evidence. | Passed |
| FR-010 | `backend/tests/test_csv_import.py` warning-path tests for event/data issues. | Passed |
| FR-011 | API validation summary tests pass; browser import/review UI remains placeholder. | Partial |
| FR-012 | `backend/tests/test_csv_import.py::test_valid_minimal_csv_preview_and_import`; supplied CSV import test. | Passed |
| FR-013 | `backend/tests/test_auth.py::test_viewer_is_forbidden_from_analyst_action`. | Passed |
| FR-014 | `backend/tests/test_analytics.py::test_summary_defaults_to_daily_and_does_not_mix_monthly`; dashboard summary-card tests. | Passed |
| FR-015 | Dashboard interval tests and analytics metadata tests. | Passed |
| FR-016 | `backend/tests/test_analytics.py`; dashboard interval-separation tests; Playwright dashboard tests. | Passed |
| FR-017 | `backend/tests/test_analytics.py::test_time_series_supports_date_filter_sorting_and_pagination`; Data Explorer date/filter tests. | Passed |
| FR-019 | `backend/tests/test_analytics.py::test_time_series_supports_date_filter_sorting_and_pagination`; dashboard chart tests. | Passed |
| FR-020 | `backend/tests/test_analytics.py::test_day_of_week_uses_one_interval_and_labels`; dashboard/data explorer category-label tests. | Passed |
| FR-022 | Event analysis UI tests and reports tests verify non-causal wording. | Passed |
| FR-023 | `backend/tests/test_analytics.py`; `frontend/src/App.test.tsx` analytics API integration tests. | Passed |
| FR-025 | `backend/tests/test_records.py` export tests; Data Explorer and Reports export tests. | Passed |
| FR-027 | `backend/tests/test_auth.py`; auth shell tests. | Passed |
| FR-028 | `backend/tests/test_auth.py`; route-protection tests. | Passed |
| FR-029 | Login/import/export audits pass; administrative-action audit is blocked by missing admin mutation endpoints. | Partial |

### Must-Level Non-Functional Requirements

| Requirement | Actual evidence | Status |
| --- | --- | --- |
| NFR-001 | `npm ci --dry-run` passed; README setup exists; Docker unavailable and clean Python venv not created in this phase. | Partial |
| NFR-002 | `backend/tests/test_auth.py` and role-protected route tests. | Passed |
| NFR-003 | CSV upload/file handling tests and code inspection of `backend/app/api/routes/datasets.py`. | Passed |
| NFR-004 | Auth/audit tests confirm submitted passwords are not logged; code inspection found no password/token response exposure in implemented flows. | Passed |
| NFR-005 | Supplied CSV import test completed in 1.00s call time. | Passed |
| NFR-007 | Playwright dashboard tests passed; dashboard content visible in responsive runs. | Passed |
| NFR-008 | Axe checks passed for login and dashboard; import/admin flows blocked. | Partial |
| NFR-009 | Playwright keyboard dashboard interval-filter test passed; full keyboard import/export journey blocked. | Partial |
| NFR-010 | Chart frames expose ARIA-labelled descriptions and chart tests pass; full equivalent data-table coverage remains partial. | Partial |
| NFR-011 | Model, import and record-search tests verify dataset and source-row traceability. | Passed |
| NFR-012 | Audit repository and login/import/export audit tests pass; admin-action audit blocked. | Partial |
| NFR-016 | API error handlers inspected; auth/validation tests verify generic user-safe errors. | Passed |
