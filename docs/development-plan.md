# Development Plan

## Phase 0: Source Material Completion

Required before implementation:

- Add CW1, CW2, P8 description, assessment emails, NDA and team allocation information to the workspace.
- Re-run source inspection and update the source-material register.
- Confirm project allocation, deadlines, marking criteria and P8/dataset consistency.

## Required MVP

- Project setup for React, TypeScript, Vite, Tailwind CSS and FastAPI.
- Back-end API with health check, dataset ingestion, validation and structured error reporting.
- SQLAlchemy models and database configuration for PostgreSQL, with optional SQLite local support.
- Pydantic schemas for validated API inputs and responses.
- Data import workflow for `data/raw/city_centre_footfall.csv`.
- Core dashboard showing high-level footfall totals, trends and time-based comparisons.
- Filterable views by date/time and any verified dataset dimensions such as location, counter, zone or category.
- Charting with Recharts or Plotly for trends and comparisons.
- Basic responsive layout and accessible UI states.
- Pytest coverage for ingestion, validation and API endpoints.
- Vitest and React Testing Library coverage for core UI components and data states.
- Playwright coverage for the critical dashboard loading and filtering flow.
- Docker Compose for local full-stack execution once Docker availability is resolved.
- README setup instructions and environment variable documentation.

## Important Enhancements

- Saved filter presets or bookmarked dashboard states.
- Data quality panel showing missing values, outliers and import warnings.
- More advanced comparison views, such as weekday versus weekend and year-on-year or period-on-period comparisons if supported by the dataset.
- CSV re-import and replacement workflow with audit information.
- Export of filtered data and charts.
- Role-aware admin controls if required by the brief.
- API pagination, caching and query performance improvements.
- CI workflow for tests and linting if GitHub or another hosted repository is used.

## Optional Machine-Learning Work

- Footfall forecasting using simple baseline models before more complex approaches.
- Anomaly detection for unusual crowd patterns.
- Cluster analysis for comparable periods or locations.
- Model evaluation dashboard with transparent error metrics.
- Clear explanation of limitations and avoidance of unsupported claims.

Machine-learning work should only be attempted after the MVP is complete and only if the brief, rubric and dataset support it.

## Explicitly Out Of Scope

- Real-time crowd monitoring unless live data is explicitly supplied.
- Facial recognition, device tracking or personal surveillance.
- Predictive policing or individual behaviour prediction.
- Scraping third-party data without permission.
- Production deployment before assessment requirements and infrastructure are confirmed.
- Replacing missing coursework requirements with invented ones.
- Full implementation during the initial source-inspection phase.

## Recommended Next Phase

Phase 1 should be a source-material reconciliation pass. Once the missing briefs and P8 description are available, update the documentation, confirm the exact MVP scope and only then scaffold the executable React/FastAPI applications.
