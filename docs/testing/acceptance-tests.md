# Acceptance Tests

Date: 2026-07-30

## Automated E2E Evidence

Command: `npm run test:e2e -- --reporter=line` from `frontend/`  
Result after fixing Playwright configuration: `6 passed (20.0s)`.

| ID | Scenario | Status | Evidence |
| --- | --- | --- | --- |
| AT-001 | Dashboard fits desktop viewport without horizontal overflow or collapsed chart containers. | Passed | `frontend/e2e/dashboard-visual.spec.ts`; screenshot `test-results/dashboard-desktop.png`. |
| AT-002 | Dashboard fits tablet viewport without horizontal overflow or collapsed chart containers. | Passed | `frontend/e2e/dashboard-visual.spec.ts`; screenshot `test-results/dashboard-tablet.png`. |
| AT-003 | Dashboard fits mobile viewport without horizontal overflow or collapsed chart containers. | Passed | `frontend/e2e/dashboard-visual.spec.ts`; screenshot `test-results/dashboard-mobile.png`. |
| AT-004 | Printable report preview avoids clipping and poor print visibility. | Passed | `frontend/e2e/reports-visual.spec.ts`; screenshots `test-results/reports-preview-desktop.png` and `test-results/reports-print-desktop.png`. |
| AT-005 | Login page has no automated WCAG 2 A/AA or WCAG 2.1 A/AA violations in axe scan. | Passed | `frontend/e2e/accessibility-keyboard.spec.ts`. |
| AT-006 | Dashboard has no automated axe violations in the scanned state and interval filter can be operated by keyboard. | Passed | `frontend/e2e/accessibility-keyboard.spec.ts`. |

## Requested Full Workflow Status

| Requested workflow | Status | Evidence or blocker |
| --- | --- | --- |
| Administrator login. | Partially covered | Auth API and role shell are covered by Pytest/Vitest; no full browser-backed admin journey exists. |
| Create an analyst. | Blocked | API has only `GET /users`; front-end administration page is placeholder text. |
| Analyst login. | Covered | `frontend/src/App.test.tsx` verifies login form success; back-end auth tests verify valid login. |
| Validate and import supplied CSV. | API covered, browser blocked | `backend/tests/test_csv_import.py::test_supplied_csv_imports_successfully_with_warnings` imports 826 supplied rows; front-end import page is placeholder. |
| Review warnings. | API/data explorer covered, import UI blocked | Backend import issues and Data Explorer warning details are tested; no import-review page yet. |
| Open dashboard. | Covered | Vitest dashboard tests and Playwright responsive tests. |
| Filter to an event. | Covered | Dashboard/event-analysis component tests verify event filters; E2E full real API workflow not present. |
| Explore filtered data. | Covered | Data Explorer component tests verify search, sorting, pagination and combined filters. |
| Generate an export/report. | Covered for implemented flows | CSV export API and Reports page tests pass; print workflow visual test passes. |
| Viewer login. | Covered | Auth tests and role-aware navigation tests cover viewer access. |
| Viewer views dashboard. | Covered | Viewer dashboard and navigation behavior covered in frontend tests. |
| Viewer blocked from import and administration. | Covered | Back-end viewer import denial and front-end administration route restriction tests pass. |

## Manual Acceptance Notes

The implemented UI can be opened locally at `http://127.0.0.1:5173/` while the Vite server is running. Full acceptance of browser-based import and administrator workflows must wait until those pages are implemented.
