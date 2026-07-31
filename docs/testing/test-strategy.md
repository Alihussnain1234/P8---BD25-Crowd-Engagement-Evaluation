# Test Strategy

Project: BD25 Crowd Insights  
Date: 2026-07-30  
Purpose: define the automated and inspection-based testing approach for CW2 evidence.

## Scope

The strategy covers the implemented FastAPI back end, React front end, data import services, analytics services, secure exports, visual regression smoke tests, accessibility checks and code inspection against the requirements.

The current repository does not yet contain a completed front-end CSV import workflow or a completed administration page. Those journeys are therefore recorded as blocked for E2E/manual acceptance testing rather than reported as passed.

## Test Levels

| Level | Tooling | Scope | Evidence file |
| --- | --- | --- | --- |
| Back-end unit/integration | Pytest, FastAPI TestClient, SQLAlchemy SQLite test database | Models, constraints, migrations, authentication, role checks, CSV validation/import, analytics, records/export and repositories. | `docs/testing/unit-test-register.md` and `docs/testing/test-results.md` |
| Front-end component/integration | Vitest, React Testing Library, jsdom | Auth shell, protected routes, dashboard, data explorer, event analysis and reports. | `docs/testing/unit-test-register.md` and `docs/testing/test-results.md` |
| E2E/visual/accessibility | Playwright, `@axe-core/playwright` | Responsive dashboard, report print layout, login accessibility, dashboard accessibility and keyboard filter operation. | `docs/testing/acceptance-tests.md` and screenshots under `test-results/` |
| Static quality | Ruff, ESLint, Prettier, TypeScript build | Formatting, linting, type checking and production build readiness. | `docs/testing/test-results.md` |
| Dependency/environment | `npm audit`, `npm ls`, `npm ci --dry-run`, `python -m pip check`, Docker probe | Dependency health and repeatable setup checks. | `docs/testing/defect-log.md` and `docs/testing/test-results.md` |
| Code inspection | Manual source review | CW2 expectations, requirement coverage, security and maintainability risks. | `docs/testing/code-inspection-report.md` |

## Test Data

- Supplied coursework dataset: `data/raw/city_centre_footfall.csv`.
- Controlled API fixtures in Pytest for deterministic analytics and import validation.
- Mocked browser API responses in Playwright for visual, responsive and accessibility checks.

## Entry Criteria

- Repository source can be inspected locally.
- Required package installations already exist or `npm ci --dry-run` can resolve the lock file.
- Local Vite development server can run or be reused by Playwright.
- Back-end tests can use SQLite in-memory databases and Alembic temporary SQLite files.

## Exit Criteria

- All implemented Must-level requirements map to at least one test or inspection item.
- Failed, partial or blocked requirements are documented without inventing pass evidence.
- Significant defects found during testing are fixed where practical in the phase.
- Regression tests are rerun after fixes.

## Limitations

- Full-stack E2E workflows for administrator user creation and browser-based CSV import are blocked because the corresponding front-end pages are placeholders.
- Docker Compose validation is blocked on this workstation because `docker` is not available on PATH.
- `git status` could not be inspected because `git` is not available on PATH.
- `npm audit` reports unresolved high-severity React Router vulnerabilities in the latest available `react-router-dom` package in this registry snapshot.
- `python -m pip check` reports conflicts in the global Python environment unrelated to the project package set; a dedicated virtual environment is recommended for final submission evidence.
