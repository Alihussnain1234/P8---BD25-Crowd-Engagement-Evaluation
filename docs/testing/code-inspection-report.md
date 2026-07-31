# Code Inspection Report

Date: 2026-07-30

## Inspection Scope

Inspected:

- Back-end routes, services, models, repositories and tests under `backend/app` and `backend/tests`.
- Front-end application shell, dashboard, data explorer, event analysis, reports, API client and tests under `frontend/src`.
- Playwright E2E specs under `frontend/e2e`.
- Requirements traceability matrix and SRS under `docs/requirements`.
- Dataset profile script and supplied CSV location.

No repository-level `AGENTS.md` was found outside ignored dependency folders. `git status` could not be checked because `git` is not available on PATH.

## CW2 Expectation Review

| Expectation | Inspection result | Evidence |
| --- | --- | --- |
| Back-end models and migrations are testable from a clean database. | Met for SQLite test database. | `backend/tests/test_migrations.py`; targeted migration test passed. |
| Authentication and API-side role enforcement are tested. | Met for implemented endpoints. | `backend/tests/test_auth.py`; `frontend/src/App.test.tsx`. |
| CSV validation and import preserve row traceability. | Met at API/service/database level. | `backend/tests/test_csv_import.py`; supplied CSV import test passed. |
| Analytics avoid silent interval mixing and causal event claims. | Met in service tests and UI wording tests. | `backend/tests/test_analytics.py`; event analysis tests. |
| Export prevents CSV formula injection and audits action. | Met for CSV export API and implemented report UI. | `backend/tests/test_records.py`; report tests. |
| Administration user-management workflows. | Not yet met. | API only lists users; UI is placeholder. |
| Audit-log review page. | Not yet met. | API only returns latest logs as a list; UI is placeholder. |
| Import workflow in browser. | Not yet met. | API is implemented; front-end import page is placeholder. |
| Full non-mocked E2E demonstration. | Not yet met. | Existing Playwright specs mock API responses and focus on visual/accessibility behavior. |
| Accessibility checks. | Partially met. | Axe scans pass for login/dashboard; import/admin flows blocked. |
| Dependency security. | Not met. | `npm audit` reports unresolved high-severity React Router advisory; Python global environment has unrelated `pip check` conflicts. |

## Significant Findings

| Finding | Severity | Status | Notes |
| --- | --- | --- | --- |
| Playwright had no config, so `npm run test:e2e` scanned Vitest files and failed on Vite-only `import.meta.env`. | High | Fixed | Added `frontend/playwright.config.ts`, limiting tests to `frontend/e2e` and defining a reusable Vite web server. |
| Full administrator workflows are missing. | High | Open | Administration functionality is still required before CW2 can show user creation, role change, password reset or audit-log page acceptance. |
| Browser CSV import workflow is missing. | High | Open | Back-end import is strong, but the UI cannot validate/import the supplied CSV from the browser. |
| `npm audit` reports React Router vulnerabilities. | High | Open | Latest available `react-router-dom` is `7.18.2`; audit reports vulnerable `react-router` range `7.12.0 - 8.2.0`. |
| Docker command unavailable. | Medium | Open/environment | Docker Compose configuration could not be validated on this machine. |
| Global Python package set is inconsistent. | Medium | Open/environment | `python -m pip check` reports unrelated Jupyter/Streamlit package conflicts and invalid distributions. |
| Front-end bundle exceeds Vite 500 kB chunk warning. | Low | Open | Build passes; future code splitting would improve production polish. |
| Vitest prints jsdom navigation warning during CSV download simulation. | Low | Open | Tests pass, but mocking anchor navigation more tightly would remove noisy output. |

## Positive Observations

- Back-end tests are broad and include the supplied 826-row dataset.
- Analytics tests independently calculate event comparison behavior and zero-baseline handling.
- Data Explorer and Reports tests check filter consistency and export safety.
- Playwright now records visual and accessibility evidence reproducibly.
- The front-end uses typed API contracts, role-aware route protection and consistent loading/error states.

## Recommended Next Code Phase

Implement the remaining administrator functionality and the missing browser import workflow, then add non-mocked full-stack E2E tests against a clean SQLite or Docker-backed database.
