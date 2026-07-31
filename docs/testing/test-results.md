# Test Results

Date: 2026-07-30  
Machine context: Windows PowerShell in `c:\Users\XPS\Downloads\Ali\bd25-crowd-insights`

## Summary

| Check | Command | Result |
| --- | --- | --- |
| Back-end test suite | `python -m pytest` from `backend/` | Passed: 59 tests in 13.41s. |
| Supplied CSV import timing | `python -m pytest tests/test_csv_import.py::test_supplied_csv_imports_successfully_with_warnings --durations=5` | Passed: supplied 826-row CSV import test call took 1.00s; total run 1.09s. |
| Clean migration test | `python -m pytest tests/test_migrations.py::test_alembic_upgrade_creates_core_tables -q` | Passed. |
| Back-end lint | `python -m ruff check .` from `backend/` | Passed. |
| Back-end format | `python -m ruff format --check .` from `backend/` | Passed: 67 files already formatted. |
| Python dependency consistency | `python -m pip check` | Failed due global environment conflicts; see defect log DEF-006. |
| Front-end unit/integration tests | `npm test -- --run` from `frontend/` | Passed: 37 tests in 14.87s; jsdom emitted known navigation warning. |
| Front-end lint | `npm run lint` from `frontend/` | Passed. |
| Front-end format | `npm run format:check` from `frontend/` | Passed. |
| Front-end production build/type check | `npm run build` from `frontend/` | Passed; Vite emitted large chunk warning. |
| Playwright E2E/visual/accessibility | `npm run test:e2e -- --reporter=line` from `frontend/` | Passed: 6 tests in 20.0s. |
| Front-end dependency audit | `npm audit --audit-level=moderate` from `frontend/` | Failed: two high React Router vulnerabilities. |
| Front-end clean install dry run | `npm ci --dry-run` from `frontend/` | Passed dry run; reported 32 optional/platform packages would be added. |
| Dependency listing | `npm ls --depth=0` from `frontend/` | Passed; includes `@axe-core/playwright@4.12.1`, React 18.3.1, React Router DOM 7.18.2. |
| Docker Compose config | `docker compose config` from root | Blocked: Docker command not found. |
| Dataset profile script | `python scripts\profile_dataset.py` from root | Passed; reported 826 records, all expected columns present. |

## Dataset Performance Evidence

The supplied dataset import test validates and imports `data/raw/city_centre_footfall.csv` through the FastAPI upload workflow using the test database. The measured test call took 1.00 second, below the NFR-005 threshold of 5 seconds for import validation over the supplied dataset.

The profile script independently confirmed:

- 826 records.
- Aggregation intervals: daily 370, weekly 365, monthly 84, dayOfWeek 7.
- Expected columns present.
- No exact duplicate rows.
- No non-numeric metric values.
- No negative metric values.
- Total and average component reconciliations had zero failures.
- 529 blank event names/status values, which are expected data characteristics rather than automatic corruptions.
- 7 weekday labels in the Date field.

## Regression After Fixes

After adding `frontend/playwright.config.ts` and `frontend/e2e/accessibility-keyboard.spec.ts`, the following regression checks passed:

- `npm run test:e2e -- --reporter=line`: 6 passed.
- `npm run lint`: passed.
- `npm run format:check`: passed.
- `npm run build`: passed.
- `python -m pytest`: 59 passed.

## Blocked Evidence

- Full browser E2E for administrator creating an analyst is blocked by missing user-management API mutations and UI.
- Full browser E2E for validating/importing the supplied CSV is blocked by missing import UI.
- Docker-backed clean database run is blocked because Docker is unavailable on PATH.
- Clean Python install was not performed in a new virtual environment during this run; global `pip check` is unhealthy.
