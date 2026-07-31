# Analytics Definitions

Dataset: `data/raw/city_centre_footfall.csv`  
Implementation module: `backend/app/services/analytics.py`  
Implemented date: 2026-07-30

## Core Principle

Daily, weekly, monthly and day-of-week aggregates must never be combined silently.
Every analytics endpoint applies exactly one `aggregation_interval`.

Default intervals:

- General analytics endpoints default to `daily`.
- Day-of-week analytics defaults to `dayOfWeek`.
- Callers may request `daily`, `weekly`, `monthly` or `dayOfWeek`, but only one value per request is accepted.

All analytics responses include:

- Applied filters.
- Applied aggregation interval.
- Record count.
- Warnings where interpretation needs care.

## Implemented Endpoints

| Endpoint | Purpose | Access |
| --- | --- | --- |
| `GET /api/v1/analytics/summary` | Overall summary metrics for filtered records. | Viewer+ |
| `GET /api/v1/analytics/time-series` | Period-level footfall totals and central tendency. | Viewer+ |
| `GET /api/v1/analytics/visiting-vs-passing-through` | Period-level visiting and passing-through components. | Viewer+ |
| `GET /api/v1/analytics/day-of-week` | Day label or derived weekday comparison. | Viewer+ |
| `GET /api/v1/analytics/event-name-comparison` | Descriptive comparison by event name. | Analyst+ |
| `GET /api/v1/analytics/event-vs-non-event` | Descriptive event versus non-event baseline comparison. | Analyst+ |
| `GET /api/v1/analytics/highest-lowest-periods` | Highest and lowest periods by total footfall. | Viewer+ |
| `GET /api/v1/analytics/data-quality-summary` | Validation-status and import-issue counts. | Viewer+ |

## Filters

The analytics service supports these filters:

| Filter | Implementation |
| --- | --- |
| `dataset_id` | Restricts records to one imported dataset. |
| `interval` | Restricts records to one aggregation interval; defaults as described above. |
| `start_date` | Inclusive filter on `parsed_date`; category-label rows without `parsed_date` are excluded by this filter. |
| `end_date` | Inclusive filter on `parsed_date`; category-label rows without `parsed_date` are excluded by this filter. |
| `event_name` | Exact match on `event_name_normalised` after trimming request whitespace. |
| `event_status` | Boolean filter on `event_took_place`; `false` matches records explicitly stored as false. |
| `minimum_footfall` | Inclusive lower bound on `total_footfall`. |
| `maximum_footfall` | Inclusive upper bound on `total_footfall`. |
| `search_term` | Case-insensitive match against area, normalised event name or source date value. |
| `sort_by` | Supported values: `date`, `total_footfall`, `average_footfall`, `total_visiting`, `total_passing_through`, `event_name`. |
| `sort_direction` | `asc` or `desc`. |
| `page` | 1-based page number for paginated endpoints. |
| `page_size` | 1 to 250 items per page. |

Only datasets with status `imported` are included. Deactivated datasets are excluded from analytics.

## Metric Fields

| Metric | Source column | Implementation |
| --- | --- | --- |
| Total footfall | `Total Footfall` | Stored as `FootfallRecord.total_footfall`. |
| Average footfall | `Average Footfall` | Stored as `FootfallRecord.average_footfall`. |
| Total visiting | `Total Visiting` | Stored as `FootfallRecord.total_visiting`. |
| Average visiting | `Average Visiting` | Stored as `FootfallRecord.average_visiting`. |
| Total passing through | `Total Passing through` | Stored as `FootfallRecord.total_passing_through`. |
| Average passing through | `Average Passing through` | Stored as `FootfallRecord.average_passing_through`. |

Each record is counted once. Grouped outputs sum each included record once within its group.

## Summary Metrics

Endpoint: `GET /api/v1/analytics/summary`

For each metric field listed above where applicable:

```text
total = sum(metric values for filtered records)
mean = total / record_count
median = middle value after sorting, or average of the two middle values
minimum = smallest value
maximum = largest value
```

`event_record_count` is the count of records where `event_took_place is true`.
`non_event_record_count` is the count of records where `event_took_place is not true`.

When no records match, totals are `0` and mean, median, minimum and maximum are `null`.

## Time-Series Data

Endpoint: `GET /api/v1/analytics/time-series`

The endpoint uses only filtered records with a non-null `parsed_date`.
Rows with category labels are excluded because they are not dated periods.

Grouping key:

```text
period = parsed_date
```

For each period:

```text
record_count = count(records in period)
total_footfall = sum(total_footfall)
mean_footfall = mean(total_footfall)
median_footfall = median(total_footfall)
```

Sorting defaults to date ascending. Pagination is applied after grouping and sorting.

## Visiting Versus Passing Through

Endpoint: `GET /api/v1/analytics/visiting-vs-passing-through`

The endpoint uses only filtered records with a non-null `parsed_date`.

For each period:

```text
total_visiting = sum(total_visiting)
total_passing_through = sum(total_passing_through)
combined_component_total = total_visiting + total_passing_through
visiting_share_percent = total_visiting / combined_component_total * 100
passing_through_share_percent = total_passing_through / combined_component_total * 100
```

If `combined_component_total` is zero, both percentage shares are `null`.

## Day-Of-Week Analysis

Endpoint: `GET /api/v1/analytics/day-of-week`

Default interval: `dayOfWeek`.

Grouping key:

- Use `date_label` when present.
- Otherwise derive the weekday name from `parsed_date`.

For each day:

```text
record_count = count(records in day)
total_footfall = sum(total_footfall)
mean_footfall = mean(total_footfall)
median_footfall = median(total_footfall)
```

Output is ordered Monday to Sunday. Unknown labels sort after recognised weekdays.

## Event-Name Comparison

Endpoint: `GET /api/v1/analytics/event-name-comparison`

Grouping key:

```text
event_name = event_name_normalised
```

Blank event names remain `null`; they are not treated as malformed data.

For each event-name group:

```text
record_count = count(records in group)
total_footfall = sum(total_footfall)
mean_footfall = mean(total_footfall)
median_footfall = median(total_footfall)
```

Output is descriptive only and includes the warning:

```text
Event comparisons are descriptive only. Differences are not evidence that an event caused a change in footfall.
```

## Event Versus Non-Event Comparison

Endpoint: `GET /api/v1/analytics/event-vs-non-event`

Baseline method:

```text
Event records are compared with non-event records from the same aggregation interval
and selected date window after the same dataset and footfall filters are applied.
```

If `event_name` is supplied, it is applied only to the event group. The baseline still uses non-event rows from the same interval, dataset, date window, search term and footfall range.

Definitions:

```text
event_group = records where event_took_place is true
              and, when supplied, event_name_normalised equals event_name

baseline_group = records where event_took_place is not true
```

For each group:

```text
record_count = count(records in group)
mean = mean(total_footfall)
median = median(total_footfall)
total_visiting_mean = mean(total_visiting)
total_visiting_median = median(total_visiting)
total_passing_through_mean = mean(total_passing_through)
total_passing_through_median = median(total_passing_through)
```

Difference formulas:

```text
absolute_difference = event.mean - baseline.mean
percentage_difference = (event.mean - baseline.mean) / baseline.mean * 100
visiting_mean_difference = event.total_visiting_mean - baseline.total_visiting_mean
passing_through_mean_difference =
  event.total_passing_through_mean - baseline.total_passing_through_mean
```

If either group has no records, affected means, medians and differences are `null`.
If the baseline mean is zero, `percentage_difference` is `null` to avoid division by zero.

The endpoint must not describe correlation as causation. It always returns the methodological warning shown in the event-name comparison section.

## Highest And Lowest Periods

Endpoint: `GET /api/v1/analytics/highest-lowest-periods`

Grouping key:

- `parsed_date.isoformat()` for dated rows.
- `date_label` for category-label rows.
- `source_date_value` as a fallback.

For each period:

```text
record_count = count(records in period)
total_footfall = sum(total_footfall)
mean_footfall = mean(total_footfall)
median_footfall = median(total_footfall)
```

The endpoint returns the highest and lowest `limit` periods sorted by `total_footfall`.

## Data-Quality Summary

Endpoint: `GET /api/v1/analytics/data-quality-summary`

The endpoint applies the same record filters and returns:

```text
validation_status_counts = count(filtered footfall records by validation_status)
issue_severity_counts = count(import issues by severity for the selected dataset/records)
issue_rule_counts = count(import issues by rule_id for the selected dataset/records)
datasets_in_scope = count(imported datasets in scope)
```

When `dataset_id` is supplied, issues are restricted to that dataset.
When filtered records exist, issues are restricted to those records plus dataset-level or rejected-row issues without a `footfall_record_id`.

## Warnings

Small-sample warnings are returned when:

- Total filtered record count is less than `3`.
- Event record count is less than `3` in event versus non-event comparison.
- Baseline record count is less than `3` in event versus non-event comparison.

Event comparisons also return a plain-language non-causation warning.

## Rounding

Decimal values are rounded to four decimal places before serialisation.
Integer-looking values may serialise as JSON numbers without trailing decimal places.
