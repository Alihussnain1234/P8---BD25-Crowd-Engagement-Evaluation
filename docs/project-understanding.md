# Project Understanding

## Context

- Student: `[STUDENT_NAME]`
- Student number: `[STUDENT_NUMBER]`
- Original team number: `[TEAM_NUMBER]`
- Assigned project: `[CONFIRMED_PROJECT]`
- Proposed application name: `BD25 Crowd Insights`
- Assessment mode: individual supplementary assessment
- Inspection date: 2026-07-30

## Confirmed From Available Material

The initial workspace inspection only found the user's instruction message. A later dataset-folder recheck found `data/raw/city_centre_footfall.csv`.

The workspace still does not contain coursework briefs, emails, NDA documents, team allocation files, source code or the P8 project description.

Based on the instruction message, the application should be an Enterprise Pro supplementary-assessment project focused on city-centre footfall insight. The likely domain is ingesting, validating, analysing and visualising city-centre pedestrian footfall data for operational or strategic decision-making.

## Intended Application Shape

The application should provide a full-stack analytics experience:

- A React/TypeScript front end for exploring footfall data.
- A FastAPI back end exposing validated data and analytics endpoints.
- A persistence layer that supports PostgreSQL in production and may support SQLite for simple local development.
- Charting for trends, comparisons and summaries using Recharts or Plotly.
- Automated tests across back end, front end and key end-to-end user flows.
- Docker Compose for repeatable local full-stack execution.

## Dataset Summary

The dataset found at `data/raw/city_centre_footfall.csv` appears to describe Bradford city-centre footfall.

Observed structure:

- Rows: 826 data rows, plus one header row.
- Area: `Bradford - City Centre`.
- Intervals: `daily`, `weekly`, `monthly` and `dayOfWeek`.
- Date range for parseable date values: 2019-01-01 to 2026-01-04.
- Event fields: 297 rows have event information and 529 rows have blank event fields.
- Event names found: `Tower of now` and `Ramadan Pavilion`.
- Seven rows use weekday names in the `Date` column while their `Interval` value is `monthly`.

This means the import design should not assume every row is a simple daily observation. It needs to preserve the interval type and support non-date category labels where present.

## Dataset And P8 Consistency

The supplied dataset and P8 description still cannot be compared because the P8 description file is not present in the workspace.

Current status: partially unblocked. The dataset is present, but P8 consistency remains blocked pending the P8 description.

## Contradictions Found

No contradictions could be confirmed from local files because no coursework source material was present. The following contradiction checks remain pending:

- CW1 versus CW2 requirements.
- P8 project description versus assigned project confirmation.
- P8 project description versus `city_centre_footfall.csv`.
- Coursework brief deadlines versus email deadlines.
- NDA or assessment restrictions versus planned implementation scope.
- Team allocation details versus individual supplementary-assessment requirements.

## Missing Information Blocking Safe Implementation

- Actual student name, student number, original team number and confirmed assigned project.
- CW1 brief.
- CW2 brief.
- P8 project description.
- Assessment emails and deadline confirmations.
- NDA or confidentiality constraints.
- Team allocation evidence.
- P8 description needed to confirm that `city_centre_footfall.csv` is the correct dataset for the assigned project.
- Any marking rubric or required deliverables checklist.

Until these are supplied, implementation should be limited to neutral scaffolding and planning.
