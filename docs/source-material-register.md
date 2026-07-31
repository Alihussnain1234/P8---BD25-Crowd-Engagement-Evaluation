# Source Material Register

## Workspace Inspection

Root inspected: `C:\Users\XPS\Downloads\Ali`

Inspection commands used:

- `Get-ChildItem -Force`
- `Get-ChildItem -Force -Recurse`
- `Get-ChildItem -Recurse -Force -Filter AGENTS.md`
- `rg --files -uu` when available
- `git status --short --branch`

## Source Files Found

No source files or coursework files were found in the workspace before project initialisation.

After project initialisation, the following dataset was added and inspected:

- `bd25-crowd-insights/data/raw/city_centre_footfall.csv`

## AGENTS.md

No `AGENTS.md` file was found.

## Git Status

`git` is not available on PATH in this environment, so repository status could not be checked with `git status`. No `.git` directory was visible during the workspace file inspection.

## Runtime And Tooling Availability

Available:

- Node.js: `v22.18.0`
- npm: `10.9.3`
- Python: `3.12.10`
- pip: `26.0.1`

Not available on PATH:

- `git`
- `docker`
- `psql`

Not yet checked because no project dependency manifests exist:

- React
- TypeScript
- Vite
- Tailwind CSS
- FastAPI
- SQLAlchemy
- Pydantic
- Pytest
- Vitest
- React Testing Library
- Playwright
- Recharts
- Plotly

## Dataset Inspection

Dataset path: `bd25-crowd-insights/data/raw/city_centre_footfall.csv`

File metadata:

- Name: `city_centre_footfall.csv`
- Size: 95,599 bytes
- Last modified: 2026-07-29 01:13:41
- Data rows: 826
- Header columns: `Event Name`, `area`, `Interval`, `Date`, `Total Footfall`, `Average Footfall`, `Total Visiting`, `Average Visiting`, `Total Passing through`, `Average Passing through`, `Event took place`

Observed values:

- Area values: `Bradford - City Centre`
- Interval values: `daily` (370 rows), `weekly` (365 rows), `monthly` (84 rows), `dayOfWeek` (7 rows)
- Event marker values: blank (529 rows), `YES` (297 rows)
- Non-blank event names: `Tower of now` (247 rows), `Ramadan Pavilion` (50 rows)
- Parseable date range: 2019-01-01 to 2026-01-04
- Date parsing issue: seven rows contain weekday names in the `Date` column: `Friday`, `Monday`, `Saturday`, `Sunday`, `Thursday`, `Tuesday`, `Wednesday`
- Exact duplicate rows found: 0

Implementation implication: ingestion should model `Interval` explicitly and should not require every `Date` value to parse as a calendar date.

## Expected Materials Not Found

- CW1 coursework brief
- CW2 coursework brief
- P8 project description
- Assessment emails
- NDA
- Team allocation information
- Existing source code
- Existing repository or project directory

## Consistency Review Status

| Check | Status | Notes |
| --- | --- | --- |
| CW1 versus CW2 | Blocked | Briefs not present. |
| Confirmed project versus P8 | Blocked | Confirmation and P8 description not present. |
| P8 versus dataset | Blocked | Dataset is present, but P8 description is not present. |
| Deadline contradictions | Blocked | No briefs or emails present. |
| NDA constraints | Blocked | NDA not present. |
| Existing source preservation | No existing source found | Workspace was empty before initialisation. |
