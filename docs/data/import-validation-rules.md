# Import Validation Rules

Machine-readable version: `docs/data/validation-rules.json`  
Related requirements: FR-001 to FR-012, FR-016, FR-022, FR-025, NFR-011

## Import Philosophy

The importer must not silently clean questionable records. It should preserve original values, create normalised values only where the transformation is transparent, and attach validation issues to each affected row.

Records may have one of three statuses:

- `accepted`: no validation issues.
- `accepted_with_warnings`: usable but requires transparent disclosure.
- `rejected`: not usable for analytics until corrected or superseded.

## Transparent Row Model

Each processed row should preserve:

- Original data row number after the header.
- Original physical CSV line number for direct lookup in the file.
- Original source values.
- Normalised values.
- Validation status.
- Validation issues.
- Import batch identifier.

This model supports source traceability, reproducible exports and later audit review.

## Rule Definitions

| Rule ID | Field or row scope | Severity | Detection condition | User-facing message | May still be imported |
| --- | --- | --- | --- | --- | --- |
| VAL-001 | File header | error | One or more required source columns is missing. | The file cannot be imported because required columns are missing. | No |
| VAL-002 | File header | warning | Extra columns are present beyond the expected source columns. | The file contains extra columns; they will be preserved in raw data but excluded from standard analytics. | Yes |
| VAL-003 | `area` | error | `area` is blank. | Area is required for every row. | No |
| VAL-004 | `Interval` | error | `Interval` is blank or not one of `daily`, `weekly`, `monthly`, `dayOfWeek`. | Aggregation interval must be daily, weekly, monthly or dayOfWeek. | No |
| VAL-005 | `Date` | error | `Date` is blank. | Date or category label is required for every row. | No |
| VAL-006 | `Date` | warning | `Date` does not parse as `dd/mm/yyyy` but is a recognised weekday label. | Date contains a weekday category label and will be stored as a label, not a calendar date. | Yes |
| VAL-007 | `Date` | error | `Date` does not parse as `dd/mm/yyyy` and is not a recognised category label. | Date must be a valid dd/mm/yyyy date or recognised category label. | No |
| VAL-008 | Numeric metric fields | error | A required numeric metric is blank. | Footfall metric values are required. | No |
| VAL-009 | Numeric metric fields | error | A required numeric metric cannot be parsed as a decimal number. | Footfall metric values must be numeric. | No |
| VAL-010 | Numeric metric fields | error | A numeric metric is less than zero. | Footfall metric values cannot be negative. | No |
| VAL-011 | `Event Name` | warning | `Event Name` is blank and `Event took place` is `YES`. | Event status is YES but the event name is blank. | Yes |
| VAL-012 | `Event Name` | warning | `Event Name` is blank and `Event took place` is blank. | Event name is blank and will be treated as non-event or unspecified-event data. | Yes |
| VAL-013 | `Event took place` | warning | `Event took place` is neither blank nor `YES`. | Event status is not a recognised value and will be preserved for review. | Yes |
| VAL-014 | Row reconciliation | warning | `Total Footfall` differs from `Total Visiting + Total Passing through` by more than 0.05. | Total footfall does not reconcile with visiting plus passing-through values. | Yes |
| VAL-015 | Row reconciliation | warning | `Average Footfall` differs from `Average Visiting + Average Passing through` by more than 0.05. | Average footfall does not reconcile with average visiting plus average passing-through values. | Yes |
| VAL-016 | Row duplicate | warning | The row exactly matches another source row in all source columns. | This row is an exact duplicate of another row and should be reviewed. | Yes |
| VAL-017 | Date value | warning | The same raw `Date` value appears more than once. | This date value appears more than once; check interval and event context before comparing records. | Yes |
| VAL-018 | Numeric metric fields | warning | A numeric metric is outside its interval-specific 1.5 IQR bounds. | This metric is an interval-specific statistical outlier and should be reviewed. | Yes |
| VAL-019 | Analytics request | error | A chart or API request attempts to combine multiple aggregate intervals without explicit separation. | Daily, weekly, monthly and day-of-week aggregates cannot be combined silently. | No |
| VAL-020 | Event analysis | warning | Event comparison output is generated. | Event comparisons are descriptive and do not prove causation. | Yes |

## Importability Notes

- The supplied dataset has no current error-level row issues under these rules.
- The seven weekday labels in `Date` should be imported with warnings and stored in `date_label`.
- Blank event names with blank event status should be imported with transparent labelling, not rejected.
- Outliers should be imported with warnings because they may be genuine footfall peaks.
