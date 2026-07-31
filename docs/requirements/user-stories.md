# User Stories

Version: 1.0  
Date: 2026-07-30  
Scope: BD25 Crowd Insights CW1 requirements support

## US-001: Administrator Sign-In

As an Administrator, I want to sign in securely so that I can access administrative features.

Priority: Must  
Related requirements: FR-027, FR-028, FR-029, NFR-002, NFR-004  
Related use case: UC-001

Acceptance criteria:

- Given valid Administrator credentials, when I sign in, then the API authenticates me and the UI shows administrative navigation.
- Given invalid credentials, when I sign in, then the system shows a safe error message without revealing whether the username exists.
- Given no authentication, when I request a protected API endpoint, then the API returns HTTP 401.
- Given a successful or failed sign-in, when the attempt completes, then an audit event is recorded.

## US-002: Upload Footfall CSV

As an Analyst, I want to upload the Bradford footfall CSV so that the application can validate and import it.

Priority: Must  
Related requirements: FR-001, FR-002, FR-003, FR-011, NFR-003, NFR-005  
Related use case: UC-002

Acceptance criteria:

- Given I am an Analyst, when I upload `city_centre_footfall.csv`, then an import batch is created.
- Given the CSV contains the required 11 columns, when validation runs, then validation proceeds to row checks.
- Given the CSV is missing a required column, when validation runs, then the import fails and lists the missing column.
- Given I upload a non-CSV file, when the API receives it, then the API returns HTTP 400.
- Given the supplied 826-row dataset, when import validation runs locally, then it completes within 5 seconds.

## US-003: Review Row-Level Validation

As an Analyst, I want to inspect row-level validation results so that I can trust which records were accepted, warned or rejected.

Priority: Must  
Related requirements: FR-004, FR-005, FR-007, FR-008, FR-009, FR-010, FR-011, FR-024, NFR-011  
Related use case: UC-003

Acceptance criteria:

- Given a completed import, when I open validation results, then I see accepted, warned and rejected row counts.
- Given any processed row, when I inspect validation details, then I can see the original source row number.
- Given a blank event name with blank event marker, when validation runs, then the row is not rejected solely for the blank event name.
- Given `Event took place` is `YES` and `Event Name` is blank, when validation runs, then the system records a warning.
- Given a weekday label appears in the source `Date` column, when validation runs, then it is preserved as a category label rather than rejected solely for not being a date.

## US-004: View Overview Dashboard

As a Viewer, I want to view summary metrics for a selected interval so that I can understand high-level footfall patterns.

Priority: Must  
Related requirements: FR-014, FR-015, FR-016, FR-023, FR-031, NFR-006, NFR-007  
Related use case: UC-004

Acceptance criteria:

- Given accepted records exist, when I open the dashboard, then I see total footfall, average footfall, total visiting and total passing-through.
- Given no interval is selected, when the dashboard loads, then it either applies a visible default interval or asks me to choose one.
- Given multiple interval types exist, when summary data is shown, then the visible result discloses the interval used.
- Given incompatible intervals would be mixed, when analytics are requested, then the system refuses or separates the data.
- Given no records match the filters, then a clear empty state is shown.

## US-005: Filter Dated Trends

As a Viewer, I want to filter trend data by date range so that I can focus on a relevant period.

Priority: Must  
Related requirements: FR-017, FR-019, FR-023  
Related use case: UC-005

Acceptance criteria:

- Given dated records exist, when I apply a start and end date, then only records within the inclusive range are returned.
- Given the dataset contains weekday category labels, when a date-range trend is requested, then category-label rows are excluded unless I explicitly choose a category view.
- Given trend data is returned, then it is sorted by date.
- Given the date range is invalid, then the system shows a validation error.

## US-006: Compare Event Records

As an Analyst, I want to compare event and non-event records so that I can describe possible differences without claiming causation.

Priority: Should  
Related requirements: FR-018, FR-021, FR-022, FR-023  
Related use case: UC-006

Acceptance criteria:

- Given event records exist, when I filter by event status, then the system returns only matching rows.
- Given named events exist, when I filter by `Tower of now` or `Ramadan Pavilion`, then the result reflects the chosen event.
- Given an event comparison is displayed, then the UI states that the comparison does not prove causation.
- Given an event comparison is exported, then the export includes the same non-causation disclaimer.
- Given the comparison would mix incompatible intervals, then the system refuses or separates the result.

## US-007: Inspect Day-Of-Week Or Category Aggregates

As a Viewer, I want to inspect category aggregate rows separately so that I do not confuse them with dated time-series data.

Priority: Must  
Related requirements: FR-007, FR-016, FR-020, NFR-010  
Related use case: UC-005

Acceptance criteria:

- Given category-label rows exist, when I open the category comparison view, then they are shown separately from dated trend charts.
- Given a category chart is displayed, then it includes a table or text equivalent.
- Given the source label is `Friday`, `Monday`, `Saturday`, `Sunday`, `Thursday`, `Tuesday` or `Wednesday`, then the label is preserved.
- Given I switch back to dated trend mode, then category-label rows are excluded from that trend.

## US-008: Export Filtered CSV

As an Analyst, I want to export filtered data so that I can submit or inspect evidence outside the dashboard.

Priority: Must  
Related requirements: FR-025, FR-029, RER-001, RER-004  
Related use case: UC-007

Acceptance criteria:

- Given I have export permission, when I request a CSV export, then a CSV file is generated.
- Given filters are applied, when the export is generated, then metadata records the filters, interval, source batch and generation time.
- Given exported rows are included, then each row has source row number or traceable record identifier.
- Given the export completes, then an audit event is recorded.

## US-009: Export Report Summary

As an Analyst, I want to export a report summary so that I can support a local demonstration or assessment discussion.

Priority: Should  
Related requirements: FR-026, FR-022, FR-029, RER-002, RER-003  
Related use case: UC-007

Acceptance criteria:

- Given selected dashboard filters, when I export a report summary, then it includes title, timestamp, filters, interval and key metrics.
- Given the report includes event comparisons, then it includes the non-causation disclaimer.
- Given no records match the filters, then the report states that no matching records were found.
- Given export completes, then an audit event is recorded.

## US-010: Review Audit History

As an Administrator, I want to review audit history so that imports, exports and administrative actions are accountable.

Priority: Must  
Related requirements: FR-029, NFR-012, AAR-001, AAR-002, AAR-003, AAR-004, AAR-005  
Related use case: UC-008

Acceptance criteria:

- Given audit events exist, when I open audit history, then I can see timestamp, actor, action, target and outcome.
- Given an upload occurs, then the audit history records the upload attempt and final status.
- Given an export occurs, then the audit history records the export action.
- Given a non-Administrator requests audit history, then the API returns HTTP 403.

## US-011: Deactivate Import Batch

As an Administrator, I want to deactivate a flawed import batch without deleting traceability so that incorrect data can be excluded from default analytics.

Priority: Should  
Related requirements: FR-030, FR-029, NFR-011, NFR-012  
Related use case: UC-008

Acceptance criteria:

- Given I am an Administrator, when I deactivate an import batch, then the batch is excluded from default analytics.
- Given a batch is deactivated, then its original rows and audit records remain stored.
- Given a batch is deactivated, then the action is recorded in the audit log.
- Given a Viewer or Analyst attempts deactivation, then the API returns HTTP 403.

## US-012: Use Accessible Dashboard

As a Viewer, I want the dashboard to work with keyboard controls and accessible alternatives so that I can use it without relying on a mouse or chart colour alone.

Priority: Must  
Related requirements: FR-031, NFR-008, NFR-009, NFR-010, AR-001 to AR-006  
Related use case: UC-004

Acceptance criteria:

- Given I use only the keyboard, when I navigate the dashboard, then I can reach filters, chart alternatives and export controls.
- Given a chart is displayed, then an equivalent table or text summary is available.
- Given validation severity is displayed, then it is not communicated by colour alone.
- Given focus moves through controls, then the focused control has a visible focus indicator.

