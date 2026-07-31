# Data Dictionary

Dataset profiled: `data/raw/city_centre_footfall.csv`  
Profiling script: `scripts/profile_dataset.py`  
Profile date: 2026-07-30  
Source file status: original CSV must remain unaltered

## Dataset Overview

The dataset contains Bradford city-centre footfall aggregates. It has 826 data records and 11 columns. All expected columns are present and no extra columns were found.

The file currently present in the repository is named `city_centre_footfall.csv`. The user prompt refers to `city_centre_footfall (1).csv`; the profiling script supports both names, but the actual inspected file is `data/raw/city_centre_footfall.csv`.

## Source Columns

| Source column | Inferred type | Missing values | Normalised field | Import handling | Notes |
| --- | --- | ---: | --- | --- | --- |
| `Event Name` | Categorical text | 529 | `event_name_raw`, `event_name_normalised` | Optional | Blank values are expected for non-event or unspecified-event rows and must not be treated as corrupted data by default. |
| `area` | Categorical text | 0 | `area` | Required | Only observed value is `Bradford - City Centre`; multi-area analytics are not supported by this dataset. |
| `Interval` | Categorical text | 0 | `aggregation_interval` | Required controlled value | Observed values are `daily`, `weekly`, `monthly` and `dayOfWeek`. |
| `Date` | Date or category label | 0 | `source_date_value`, `parsed_date`, `date_label` | Required raw value; parsed conditionally | 819 values parse as dates using `dd/mm/yyyy`; 7 values are weekday labels. |
| `Total Footfall` | Decimal | 0 | `total_footfall` | Required numeric | Non-negative decimal. Reconciles with `Total Visiting` plus `Total Passing through` in the supplied data. |
| `Average Footfall` | Decimal | 0 | `average_footfall` | Required numeric | Non-negative decimal. Reconciles with `Average Visiting` plus `Average Passing through` in the supplied data. |
| `Total Visiting` | Decimal | 0 | `total_visiting` | Required numeric | Component of total footfall. |
| `Average Visiting` | Decimal | 0 | `average_visiting` | Required numeric | Component of average footfall. |
| `Total Passing through` | Decimal | 0 | `total_passing_through` | Required numeric | Component of total footfall. |
| `Average Passing through` | Decimal | 0 | `average_passing_through` | Required numeric | Component of average footfall. |
| `Event took place` | Categorical text | 529 | `event_status_raw`, `event_took_place` | Optional controlled value | Observed values are blank and `YES`. Blank is valid for non-event or unspecified-event rows. |

## Recommended Stored Model

The importer should preserve both raw and normalised values.

| Field | Purpose |
| --- | --- |
| `id` | Internal record identifier. |
| `import_batch_id` | Links every row to the upload/import that created it. |
| `source_filename` | Original uploaded filename. |
| `source_row_number` | Original data row number after the header; the first data row is 1. |
| `source_file_line_number` | Original physical CSV line number, including the header line; the first data row is line 2. |
| `raw_values` | JSON/object copy of all original source column values. |
| `area` | Normalised area value. |
| `aggregation_interval` | Controlled interval value: `daily`, `weekly`, `monthly` or `dayOfWeek`. |
| `source_date_value` | Exact original `Date` field. |
| `parsed_date` | Calendar date when parsing succeeds; null for weekday/category labels. |
| `date_label` | Category label when the date field does not parse as a calendar date. |
| `total_footfall` | Decimal normalised value. |
| `average_footfall` | Decimal normalised value. |
| `total_visiting` | Decimal normalised value. |
| `average_visiting` | Decimal normalised value. |
| `total_passing_through` | Decimal normalised value. |
| `average_passing_through` | Decimal normalised value. |
| `event_name_raw` | Exact original event name value. |
| `event_name_normalised` | Trimmed event name, null when blank. |
| `event_status_raw` | Exact original event-status value. |
| `event_took_place` | Boolean or null derived from `Event took place`. |
| `validation_status` | `accepted`, `accepted_with_warnings` or `rejected`. |
| `validation_issues` | List of validation rule IDs and messages for the row. |

## Interval Counts

| Interval | Records | Interpretation |
| --- | ---: | --- |
| `daily` | 370 | Daily records. For these rows, total and average values are the same scale. |
| `weekly` | 365 | Weekly aggregate records. Totals are much larger than daily totals; averages are per-day style values. |
| `monthly` | 84 | Monthly aggregate records. Includes both dated month-style values and 7 weekday label rows. |
| `dayOfWeek` | 7 | Aggregate records using date-like values at the beginning of the file. These totals are much larger than daily, weekly and monthly rows. |

## Event Coverage

| Event grouping | Daily | Weekly | Monthly | DayOfWeek | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Blank event name/status | 320 | 144 | 58 | 7 | 529 |
| `Ramadan Pavilion` / `YES` | 50 | 0 | 0 | 0 | 50 |
| `Tower of now` / `YES` | 0 | 221 | 26 | 0 | 247 |

Event coverage is uneven. Event and non-event comparisons must control for interval type and date coverage, and must be presented as descriptive rather than causal.
