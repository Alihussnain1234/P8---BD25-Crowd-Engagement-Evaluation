# Data Quality Report

Dataset profiled: `data/raw/city_centre_footfall.csv`  
Profiling script: `scripts/profile_dataset.py`  
Profile command: `python scripts\profile_dataset.py --dataset data\raw\city_centre_footfall.csv --format json`  
Profile date: 2026-07-30

## Summary

The dataset is usable for a local analytics demonstrator, but it must be imported transparently. The main quality issue is not corrupted numeric data; it is mixed aggregate semantics. Daily, weekly, monthly and day-of-week records use different scales and must not be combined silently.

## Record And Column Checks

| Check | Result |
| --- | --- |
| Data records | 826 |
| Columns | 11 |
| Expected columns present | Yes |
| Extra columns | None |
| Exact duplicate rows | 0 |
| Numeric non-numeric values | 0 |
| Negative numeric values | 0 |
| Total reconciliation failures | 0 using tolerance 0.05 |
| Average reconciliation failures | 0 using tolerance 0.05 |

## Aggregation Intervals

| Interval | Records | Key observation |
| --- | ---: | --- |
| `daily` | 370 | Daily total and average values are identical in scale. |
| `weekly` | 365 | Weekly totals are around hundreds of thousands; averages are around daily values. |
| `monthly` | 84 | Monthly totals are around millions; includes 7 weekday label rows. |
| `dayOfWeek` | 7 | Totals are around tens of millions, much larger than other intervals. |

Design impact: analytics endpoints and charts must require an interval filter or return interval-separated results.

## Date Quality

| Date quality measure | Result |
| --- | ---: |
| Parseable dates | 819 |
| Invalid dates or category labels | 7 |
| Parseable minimum date | 2019-01-01 |
| Parseable maximum date | 2026-01-04 |
| Repeated date values | 118 |

The seven non-parseable date values are weekday labels, all in rows marked `monthly`:

| CSV row | Date value | Interval |
| ---: | --- | --- |
| 821 | Friday | monthly |
| 822 | Monday | monthly |
| 823 | Saturday | monthly |
| 824 | Sunday | monthly |
| 825 | Thursday | monthly |
| 826 | Tuesday | monthly |
| 827 | Wednesday | monthly |

Repeated dates are not exact duplicates. They occur because different interval records can share a visible date label. The most repeated values are `01/04/2024`, `01/07/2024`, `01/09/2025` and `01/12/2025`, each appearing 3 times.

Design impact: store `source_date_value`, `parsed_date` and `date_label` separately. Date-range filters should operate only on `parsed_date` unless the user explicitly opens a category-label view.

## Missing Values

| Column | Missing values | Quality decision |
| --- | ---: | --- |
| `Event Name` | 529 | Valid blank for non-event or unspecified-event rows. |
| `Event took place` | 529 | Valid blank for non-event or unspecified-event rows. |
| All other columns | 0 | Required values are present in the supplied file. |

Blank event names must not be automatically treated as corrupted data. They should be preserved and interpreted alongside `Event took place`.

## Event And Non-Event Coverage

| Event status/name | Records | Coverage |
| --- | ---: | --- |
| Blank event name and blank status | 529 | Daily, weekly, monthly and dayOfWeek. |
| `Ramadan Pavilion`, `YES` | 50 | Daily only. |
| `Tower of now`, `YES` | 247 | Weekly and monthly only. |

Design impact: event comparisons are not evenly distributed across intervals. `Ramadan Pavilion` appears only in daily records, while `Tower of now` appears only in weekly and monthly records. The UI must prevent event charts from implying like-for-like comparison when interval coverage differs.

## Reconciliation Checks

The profile checked both component equations with a tolerance of 0.05:

- `Total Footfall = Total Visiting + Total Passing through`
- `Average Footfall = Average Visiting + Average Passing through`

Both reconciliations passed for all 826 rows.

Design impact: reconciliation can be implemented as a warning rule for future uploads. A future row that fails reconciliation should not be silently corrected.

## Outliers

Outliers were detected using the 1.5 IQR rule. Because interval types use different scales, overall outlier counts are dominated by interval mixing and are less useful than interval-specific checks.

| Metric | Overall outlier count | Important interval-specific finding |
| --- | ---: | --- |
| `Total Footfall` | 90 | 7 high daily outliers; 1 low dayOfWeek outlier. |
| `Average Footfall` | 50 | 7 high daily outliers; 1 low dayOfWeek outlier. |
| `Total Visiting` | 90 | 8 high daily outliers; 1 low dayOfWeek outlier. |
| `Average Visiting` | 49 | 8 high daily outliers; 1 low dayOfWeek outlier. |
| `Total Passing through` | 90 | 8 high daily outliers; 1 low dayOfWeek outlier. |
| `Average Passing through` | 51 | 8 high daily outliers; 1 low dayOfWeek outlier. |

Daily high-outlier sample dates include `07/05/2024`, `01/07/2024`, `06/09/2024`, `22/10/2024`, `04/12/2024`, `09/12/2024` and `20/12/2024`.

Design impact: outliers should be warnings, not automatic rejection. Some may represent genuine high-footfall periods or events. The data-quality UI should show them for analyst review.

## Differences Among Aggregate Types

- `daily` records have totals equal to averages, which suggests one-day observations.
- `weekly` records have weekly totals with average values in the same broad range as daily rows.
- `monthly` records have larger totals and average values in the same broad range as daily and weekly averages.
- `dayOfWeek` records have very large totals and should be treated as category aggregates, not dated daily rows.
- The `monthly` interval contains seven weekday-label rows, suggesting source export semantics are broader than a strict calendar-month table.

Design impact: the database should preserve interval and source date semantics; the front end should present separate chart modes for time-series and category comparison.

## Biases And Analytical Limitations

- The dataset contains only one area, so it cannot compare Bradford city centre against other locations.
- Event and non-event coverage is uneven by interval and date range.
- The dataset is aggregate-only; it cannot support individual movement, demographics or personal behaviour analysis.
- Event records are observational. Differences around events may reflect seasonality, weather, holidays, measurement changes or other external factors.
- P8 and coursework briefs are still missing, so the final interpretation may need adjustment when official source material is supplied.

