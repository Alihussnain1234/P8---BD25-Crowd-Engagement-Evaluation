# Unit And Integration Test Register

Date: 2026-07-30

## Back End

Command: `python -m pytest` from `backend/`  
Latest result: `59 passed in 13.41s`.

| Area | Test file | Coverage summary | Status |
| --- | --- | --- | --- |
| Health and error-safe API boot | `backend/tests/test_health.py` | Health endpoint returns API/database OK. | Passed |
| Models and relationships | `backend/tests/test_models.py` | Core model creation, relationships, timezone-aware timestamps, calendar/category dates. | Passed |
| Constraints and enum validation | `backend/tests/test_constraints.py` | Duplicate rows, negative metrics, unique emails, invalid enums. | Passed |
| Alembic migrations | `backend/tests/test_migrations.py` | Clean SQLite upgrade creates core tables and indexes. | Passed |
| Repositories | `backend/tests/test_repositories.py` | User, dataset, record, issue, report and audit repositories. | Passed |
| Pydantic schemas | `backend/tests/test_schemas.py` | Email normalisation and record date-shape validation. | Passed |
| Authentication | `backend/tests/test_auth.py` | Valid, invalid, unknown, inactive, expired, missing auth, password change and logout. | Passed |
| Role permissions | `backend/tests/test_auth.py`, `backend/tests/test_records.py` | Viewer/Analyst/Admin allowed and forbidden API behavior. | Passed |
| CSV validation/import | `backend/tests/test_csv_import.py` | Supplied CSV, minimal CSV, headers, numbers, negatives, dates, intervals, duplicates, mismatches, empty/oversized files, duplicate import confirmation. | Passed |
| Analytics and event comparison | `backend/tests/test_analytics.py` | Summary, time series, visiting/passing, day-of-week, event-name and event-vs-non-event formulas, zero baseline, extremes, data-quality summary. | Passed |
| Search and exports | `backend/tests/test_records.py` | Pagination, sorting, filters, category labels, safe CSV export, filename, audit, viewer export denial. | Passed |
| User management | `backend/tests/test_repositories.py`, `backend/tests/test_auth.py` | User creation/deactivation repository and admin-only list endpoint. Create/update/reset admin workflows are not implemented. | Partial |
| Audit logging | `backend/tests/test_auth.py`, `backend/tests/test_csv_import.py`, `backend/tests/test_records.py`, `backend/tests/test_repositories.py` | Login success/failure, import completion, export action and repository audit creation. Administrative mutation audits are blocked by missing endpoints. | Partial |

## Front End

Command: `npm test -- --run` from `frontend/`  
Latest result: `37 passed in 14.87s`.  
Note: jsdom prints `Not implemented: navigation (except hash changes)` during simulated CSV download; Vitest still exits successfully.

| Area | Test file | Coverage summary | Status |
| --- | --- | --- | --- |
| Authentication shell | `frontend/src/App.test.tsx` | Login form, validation messages, successful/failed auth, logout and session expiry. | Passed |
| Protected routes and role navigation | `frontend/src/App.test.tsx` | Unauthenticated redirects, viewer nav, administrator nav, analyst blocked from admin route. | Passed |
| Dashboard | `frontend/src/App.test.tsx` | Loading, summary cards, filters, interval separation, empty data, API error, responsive chart containers, viewer comparison restrictions. | Passed |
| Data Explorer | `frontend/src/App.test.tsx` | Paginated table, URL filters, server-side sorting/pagination params, combined filters, CSV export, category labels. | Passed |
| Event Analysis | `frontend/src/App.test.tsx`; `frontend/src/events/calculations.ts` | Baseline comparison, non-causal wording, missing event, zero baseline, request filters, calculation helper. | Passed |
| Reports | `frontend/src/App.test.tsx` | Preview structure, filter consistency, CSV filename, print workflow, empty result, role restriction. | Passed |
| Import workflow | `frontend/src/App.tsx` placeholder only | No upload/review UI tests possible yet. | Blocked |
| Administration | `frontend/src/App.tsx` placeholder only | Navigation/route restriction tested; user-management UI is not implemented. | Blocked |

## E2E And Accessibility

Command: `npm run test:e2e -- --reporter=line` from `frontend/`  
Latest result: `6 passed in 20.0s`.

| Area | Test file | Coverage summary | Status |
| --- | --- | --- | --- |
| Dashboard responsive visual inspection | `frontend/e2e/dashboard-visual.spec.ts` | Desktop/tablet/mobile overflow and chart sizing plus screenshots. | Passed |
| Report print visual inspection | `frontend/e2e/reports-visual.spec.ts` | Preview and print stylesheet clipping checks. | Passed |
| Accessibility and keyboard | `frontend/e2e/accessibility-keyboard.spec.ts` | Axe scans for login/dashboard and keyboard interval filter application. | Passed |
