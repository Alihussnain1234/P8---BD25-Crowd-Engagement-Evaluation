# Defect Log

Date: 2026-07-30

| Defect ID | Severity | Area | Description | Evidence | Status | Resolution or next action |
| --- | --- | --- | --- | --- | --- | --- |
| DEF-001 | High | E2E setup | `npm run test:e2e` failed because Playwright scanned `src/App.test.tsx` without Vite `import.meta.env`. | Initial Playwright run failed with `Cannot read properties of undefined (reading 'VITE_API_BASE_URL')`. | Fixed | Added `frontend/playwright.config.ts`; regression E2E run passed 6 tests. |
| DEF-002 | High | Dependency security | `npm audit` reports two high-severity vulnerabilities through `react-router@7.18.2`. | `npm audit --audit-level=moderate` reports GHSA-qwww-vcr4-c8h2. | Open | Monitor for patched `react-router-dom` release or migrate routing once a safe compatible version is available. |
| DEF-003 | High | Administration | User create, role change, activation/deactivation, admin password reset and final-admin protection are not implemented. | Source inspection shows only `GET /users`; administration page is placeholder. | Open | Complete the administration workflow before final CW2 acceptance. |
| DEF-004 | High | Audit UI | Audit-log page with filters and pagination is not implemented. | Source inspection shows only basic `GET /audit-logs`; UI is placeholder. | Open | Complete the audit-log page and filtered API. |
| DEF-005 | High | Import UI | Browser upload/validation/import workflow is not implemented. | `App.tsx` renders placeholder Import Data page. | Open | Build import page before full E2E demonstration. |
| DEF-006 | Medium | Environment | `python -m pip check` fails due global package conflicts unrelated to the project. | Missing Jupyter dependencies, Streamlit missing PyArrow, `sse-starlette`/Starlette mismatch. | Open/environment | Use a fresh virtual environment for final evidence. |
| DEF-007 | Medium | Environment | Docker Compose cannot be inspected because Docker is unavailable on PATH. | `docker compose config` failed with command not found. | Open/environment | Install Docker Desktop or run Compose validation on another machine. |
| DEF-008 | Low | Front-end tests | Vitest prints jsdom navigation warning during CSV download simulation. | Vitest exits 0 but logs `Not implemented: navigation (except hash changes)`. | Open | Stub navigation/download side effects more completely in export tests. |
| DEF-009 | Low | Front-end build | Vite reports a large chunk warning. | `npm run build` passes with chunk larger than 500 kB. | Open | Consider route-level code splitting after feature completion. |
