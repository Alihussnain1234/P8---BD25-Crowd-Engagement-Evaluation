# Interface Specification

Project: BD25 Crowd Insights  
Interface tier: React, TypeScript, Vite, Tailwind CSS  
Charting: Recharts or Plotly, final choice deferred to implementation

## Shared Interface Rules

- Navigation is role-aware but never treated as security enforcement.
- Every chart has an equivalent table or text summary.
- Interval selection is visible on every analytics screen.
- If multiple intervals are shown, they are separated into labelled groups.
- Event-comparison screens and reports show a non-causation disclaimer.
- Blank event names are displayed as `No event specified`, without changing stored data.
- Loading, empty and error states are explicit.
- Core flows are keyboard operable.

## Application Navigation

Viewer navigation:

- Dashboard
- Data Explorer
- Reports
- Help/About

Analyst navigation:

- Dashboard
- Data Explorer
- Dataset Import
- Event Analysis
- Reports
- Help/About

Administrator navigation:

- Dashboard
- Data Explorer
- Dataset Import
- Event Analysis
- Reports
- User Administration
- Audit Logs
- Help/About

## Login

Purpose: authenticate a user and route them to the correct application shell.

Low-fidelity wireframe:

```text
+--------------------------------------------------+
| BD25 Crowd Insights                              |
| Secure footfall analytics                        |
|                                                  |
| Email                                            |
| [______________________________________________] |
| Password                                         |
| [______________________________________________] |
|                                                  |
| [ Sign in ]                                      |
|                                                  |
| Error/status message area                        |
+--------------------------------------------------+
```

States:

- Empty form.
- Submitting.
- Invalid credentials.
- Session expired.

Accessibility:

- Labels bound to inputs.
- Error message announced to assistive technology.
- Submit available by keyboard.

## Dashboard

Purpose: show high-level footfall metrics for a selected interval and filter set.

Low-fidelity wireframe:

```text
+--------------------------------------------------------------------------------+
| Header: BD25 Crowd Insights                       User menu                     |
| Nav: Dashboard | Data Explorer | Reports | Help                                 |
+--------------------------------------------------------------------------------+
| Filters: Interval [daily v] Date from [ ] Date to [ ] Event [all v] [Apply]    |
+--------------------------------------------------------------------------------+
| Metric: Total Footfall | Metric: Avg Footfall | Total Visiting | Passing Thru   |
+--------------------------------------------------------------------------------+
| Time-series chart for selected interval                                         |
| [Accessible data table toggle]                                                  |
+--------------------------------------------------------------------------------+
| Data quality notices and source dataset metadata                                |
+--------------------------------------------------------------------------------+
```

Rules:

- A single interval is selected by default or explicitly required.
- Time-series charts exclude category-label rows.
- Summary cards include record count and dataset source metadata.

## Data Explorer

Purpose: inspect imported records with traceability.

Low-fidelity wireframe:

```text
+--------------------------------------------------------------------------------+
| Data Explorer                                                                  |
| Dataset [all v] Interval [weekly v] Date range [ ] Event [ ] Status [ ]        |
| Source row [____] [Search] [Export CSV]                                         |
+--------------------------------------------------------------------------------+
| Row | Dataset | Data row | File line | Interval | Date/Label | Total | Event |
| 42  | ...     | 41       | 42        | daily    | 2024-03-12 | ...   | ...   |
+--------------------------------------------------------------------------------+
| Pagination                                                                      |
+--------------------------------------------------------------------------------+
```

Rules:

- Source data row number and physical file line number are always visible.
- Raw and normalised values can be inspected for a row.
- Repeated dates are not treated as duplicates without context.

## Dataset Import And Validation

Purpose: upload, validate and import CSV data.

Low-fidelity wireframe:

```text
+--------------------------------------------------------------------------------+
| Dataset Import                                                                 |
| [Choose CSV file] city_centre_footfall.csv                                      |
| [Validate only] [Validate and import]                                           |
+--------------------------------------------------------------------------------+
| Validation Summary                                                             |
| Total rows | Accepted | Warnings | Errors | Dataset status                     |
+--------------------------------------------------------------------------------+
| Issues                                                                         |
| Severity [all v] Rule [all v] Row [____]                                       |
| Rule ID | Severity | Source row | Field | Message | May import                 |
+--------------------------------------------------------------------------------+
```

Rules:

- Viewer cannot access import actions.
- Analysts and Administrators can validate/import.
- Weekday labels in `Date` are warning issues and preserved as labels.
- Blank event names with blank status are not presented as corruption.

## Event Analysis

Purpose: compare event and non-event records descriptively.

Low-fidelity wireframe:

```text
+--------------------------------------------------------------------------------+
| Event Analysis                                                                 |
| Interval [weekly v] Event name [Tower of now v] Date range [ ] [Compare]       |
+--------------------------------------------------------------------------------+
| Notice: Event comparisons are descriptive and do not prove causation.           |
+--------------------------------------------------------------------------------+
| Comparison chart                                                               |
| Event group table | Non-event group table | Record counts                      |
+--------------------------------------------------------------------------------+
```

Rules:

- Analyst and Administrator access only.
- Requires interval selection.
- If intervals differ, results are separated or request is rejected.
- Disclaimer is visible in UI and exports.

## Reports

Purpose: generate and retrieve exports/reports.

Low-fidelity wireframe:

```text
+--------------------------------------------------------------------------------+
| Reports                                                                        |
| [Generate CSV Export] [Generate Summary Report]                                |
+--------------------------------------------------------------------------------+
| Saved reports                                                                  |
| Title | Type | Created by | Generated at | Dataset | Download/View             |
+--------------------------------------------------------------------------------+
```

Rules:

- CSV exports include filters, interval, source data rows and physical file line numbers.
- Summary/event reports include generated timestamp and disclaimer where relevant.
- Report generation is Analyst/Administrator; report listing is visible to authorised users.

## User Administration

Purpose: Administrator-only user and role management.

Low-fidelity wireframe:

```text
+--------------------------------------------------------------------------------+
| User Administration                                                            |
| [Create user] Role filter [all v] Status [active v]                            |
+--------------------------------------------------------------------------------+
| User | Email | Role | Status | Last login | Actions                            |
+--------------------------------------------------------------------------------+
```

Rules:

- Only Administrators can access.
- Role/status changes are audited.
- Users are disabled rather than hard deleted where audit references exist.

## Audit Logs

Purpose: Administrator-only accountability view.

Low-fidelity wireframe:

```text
+--------------------------------------------------------------------------------+
| Audit Logs                                                                     |
| Actor [ ] Action [ ] Date range [ ] Target [ ] [Search]                        |
+--------------------------------------------------------------------------------+
| Time | Actor | Action | Target | Outcome | Request ID                          |
+--------------------------------------------------------------------------------+
```

Rules:

- Administrator-only.
- No passwords, full tokens or secrets are displayed.
- Audit entries are append-only through application routes.

## Help/About

Purpose: explain dataset limitations and safe interpretation.

Low-fidelity wireframe:

```text
+--------------------------------------------------------------------------------+
| Help/About                                                                     |
| What this app analyses                                                         |
| Dataset limitations                                                            |
| Aggregate interval guidance                                                    |
| Event comparison disclaimer                                                    |
| Accessibility and local demo notes                                             |
+--------------------------------------------------------------------------------+
```

Required content:

- Daily, weekly, monthly and day-of-week aggregates are different.
- Event comparisons do not prove causation.
- The dataset covers Bradford city centre only.
- Source data and validation issues are preserved for traceability.
