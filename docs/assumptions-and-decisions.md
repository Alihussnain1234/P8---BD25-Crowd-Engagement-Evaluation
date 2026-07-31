# Assumptions And Decisions

## Decisions Made

- Created a durable project directory named `bd25-crowd-insights` because no appropriate existing repository or project directory was found.
- Kept this phase to documentation and project structure only, as requested.
- Recorded missing coursework materials as blockers rather than inventing requirements.
- Chose a conventional full-stack structure with separate `frontend`, `backend`, `data`, `docs` and `e2e` areas.
- Treated PostgreSQL as the production database target and SQLite as optional for lightweight local development.
- Planned for Recharts or Plotly, with the final choice deferred until the dataset and charting requirements are known.

## Working Assumptions

- `BD25 Crowd Insights` should analyse city-centre footfall data.
- The CSV contains Bradford city-centre footfall records with daily, weekly, monthly and day-of-week-style intervals.
- The P8 project description defines the authoritative project scope once supplied.
- The supplementary assessment must be completed individually, even if original team material exists.
- Enterprise Pro likely implies a polished, maintainable, tested application rather than a prototype-only script.

## Deferred Decisions

- Exact data schema and ingestion rules, especially how to represent rows where the `Date` value is a weekday label rather than a parseable date.
- Whether to use Recharts or Plotly.
- PostgreSQL schema and migration tooling.
- Authentication and user roles.
- Deployment target.
- Accessibility and browser-support targets.
- Whether optional machine-learning work is appropriate.

## Risk Notes

- Implementing features before seeing CW1, CW2 and P8 risks building the wrong product.
- Missing `git`, `docker` and `psql` locally may slow repository management and full-stack verification.
- If deadlines in briefs and emails conflict, the most recent official university communication should normally be treated as authoritative, but the actual evidence is needed.
