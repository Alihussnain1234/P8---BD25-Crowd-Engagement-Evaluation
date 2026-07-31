"""Reproducibly profile the BD25 Crowd Insights footfall CSV.

The script is intentionally dependency-free so it can run in a clean local
demonstration environment with only Python installed.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from statistics import mean, median
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATASET_CANDIDATES = (
    ROOT / "data" / "raw" / "city_centre_footfall (1).csv",
    ROOT / "data" / "raw" / "city_centre_footfall.csv",
)

EXPECTED_COLUMNS = [
    "Event Name",
    "area",
    "Interval",
    "Date",
    "Total Footfall",
    "Average Footfall",
    "Total Visiting",
    "Average Visiting",
    "Total Passing through",
    "Average Passing through",
    "Event took place",
]

NUMERIC_COLUMNS = [
    "Total Footfall",
    "Average Footfall",
    "Total Visiting",
    "Average Visiting",
    "Total Passing through",
    "Average Passing through",
]

ALLOWED_INTERVALS = {"daily", "weekly", "monthly", "dayOfWeek"}
WEEKDAY_LABELS = {
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
}
DATE_FORMAT = "%d/%m/%Y"
RECONCILIATION_TOLERANCE = Decimal("0.05")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dataset",
        type=Path,
        default=None,
        help="Path to the source CSV. Defaults to the known data/raw filenames.",
    )
    parser.add_argument(
        "--format",
        choices=("json", "markdown"),
        default="json",
        help="Output format written to stdout.",
    )
    return parser.parse_args()


def resolve_dataset(path: Path | None) -> Path:
    if path:
        candidate = path if path.is_absolute() else ROOT / path
        if candidate.exists():
            return candidate
        raise FileNotFoundError(f"Dataset not found: {candidate}")

    for candidate in DEFAULT_DATASET_CANDIDATES:
        if candidate.exists():
            return candidate
    joined = ", ".join(str(path) for path in DEFAULT_DATASET_CANDIDATES)
    raise FileNotFoundError(f"No default dataset found. Checked: {joined}")


def decimal_or_none(value: str) -> Decimal | None:
    text = value.strip()
    if text == "":
        return None
    try:
        return Decimal(text)
    except InvalidOperation:
        return None


def parse_date(value: str) -> str | None:
    text = value.strip()
    try:
        return datetime.strptime(text, DATE_FORMAT).date().isoformat()
    except ValueError:
        return None


def percentile(values: list[float], percentile_value: float) -> float:
    if not values:
        raise ValueError("percentile requires at least one value")
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * percentile_value
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction


def quantile_summary(values: list[Decimal]) -> dict[str, Any]:
    float_values = [float(value) for value in values]
    return {
        "min": round(min(float_values), 6),
        "q1": round(percentile(float_values, 0.25), 6),
        "median": round(median(float_values), 6),
        "mean": round(mean(float_values), 6),
        "q3": round(percentile(float_values, 0.75), 6),
        "max": round(max(float_values), 6),
    }


def detect_outliers(rows: list[dict[str, str]], numeric_values: dict[str, dict[int, Decimal]]) -> dict[str, Any]:
    outliers: dict[str, Any] = {"by_interval": {}, "overall": {}}

    for column in NUMERIC_COLUMNS:
        values = list(numeric_values[column].values())
        if len(values) >= 4:
            outliers["overall"][column] = outlier_summary(values, numeric_values[column], rows)

        outliers["by_interval"][column] = {}
        for interval in sorted({row["Interval"] for row in rows}):
            row_numbers = [index for index, row in enumerate(rows, start=2) if row["Interval"] == interval]
            interval_values = {
                row_number: numeric_values[column][row_number]
                for row_number in row_numbers
                if row_number in numeric_values[column]
            }
            if len(interval_values) >= 4:
                outliers["by_interval"][column][interval] = outlier_summary(
                    list(interval_values.values()),
                    interval_values,
                    rows,
                )
    return outliers


def outlier_summary(
    values: list[Decimal],
    values_by_row: dict[int, Decimal],
    rows: list[dict[str, str]],
) -> dict[str, Any]:
    float_values = [float(value) for value in values]
    q1 = percentile(float_values, 0.25)
    q3 = percentile(float_values, 0.75)
    iqr = q3 - q1
    lower = q1 - (1.5 * iqr)
    upper = q3 + (1.5 * iqr)
    matches = [
        {
            "csv_row_number": row_number,
            "interval": rows[row_number - 2]["Interval"],
            "date_value": rows[row_number - 2]["Date"],
            "value": float(value),
        }
        for row_number, value in values_by_row.items()
        if float(value) < lower or float(value) > upper
    ]
    return {
        "lower_bound": round(lower, 6),
        "upper_bound": round(upper, 6),
        "count": len(matches),
        "sample_rows": matches[:10],
    }


def infer_column_types(rows: list[dict[str, str]]) -> dict[str, str]:
    inferred: dict[str, str] = {}
    for column in EXPECTED_COLUMNS:
        non_blank = [row[column].strip() for row in rows if row[column].strip()]
        if not non_blank:
            inferred[column] = "empty"
        elif column in NUMERIC_COLUMNS and all(decimal_or_none(value) is not None for value in non_blank):
            inferred[column] = "decimal"
        elif column == "Date":
            parsed = sum(1 for value in non_blank if parse_date(value) is not None)
            labels = sum(1 for value in non_blank if value in WEEKDAY_LABELS)
            if parsed and labels:
                inferred[column] = "date_or_category_label"
            elif parsed:
                inferred[column] = "date"
            else:
                inferred[column] = "text"
        elif len(set(non_blank)) <= 20:
            inferred[column] = "categorical_text"
        else:
            inferred[column] = "text"
    return inferred


def profile_dataset(dataset_path: Path) -> dict[str, Any]:
    with dataset_path.open(newline="", encoding="utf-8-sig") as csv_file:
        reader = csv.DictReader(csv_file)
        rows = list(reader)
        columns = reader.fieldnames or []

    missing_columns = [column for column in EXPECTED_COLUMNS if column not in columns]
    extra_columns = [column for column in columns if column not in EXPECTED_COLUMNS]
    if missing_columns:
        raise ValueError(f"Cannot profile dataset with missing columns: {missing_columns}")

    missing_values = {
        column: sum(1 for row in rows if row[column].strip() == "")
        for column in EXPECTED_COLUMNS
    }

    numeric_values: dict[str, dict[int, Decimal]] = {column: {} for column in NUMERIC_COLUMNS}
    non_numeric: dict[str, list[dict[str, Any]]] = {column: [] for column in NUMERIC_COLUMNS}
    negative_values: dict[str, list[dict[str, Any]]] = {column: [] for column in NUMERIC_COLUMNS}
    parsed_dates: dict[int, str] = {}
    invalid_dates: list[dict[str, Any]] = []
    weekday_labels: list[dict[str, Any]] = []
    total_reconciliation_failures = []
    average_reconciliation_failures = []

    for row_number, row in enumerate(rows, start=2):
        parsed = parse_date(row["Date"])
        if parsed is None:
            invalid_dates.append({"csv_row_number": row_number, "value": row["Date"], "interval": row["Interval"]})
            if row["Date"].strip() in WEEKDAY_LABELS:
                weekday_labels.append({"csv_row_number": row_number, "value": row["Date"], "interval": row["Interval"]})
        else:
            parsed_dates[row_number] = parsed

        for column in NUMERIC_COLUMNS:
            value = decimal_or_none(row[column])
            if value is None:
                non_numeric[column].append({"csv_row_number": row_number, "value": row[column]})
                continue
            numeric_values[column][row_number] = value
            if value < 0:
                negative_values[column].append({"csv_row_number": row_number, "value": str(value)})

        required_for_total = ["Total Footfall", "Total Visiting", "Total Passing through"]
        required_for_average = ["Average Footfall", "Average Visiting", "Average Passing through"]
        if all(row_number in numeric_values[column] for column in required_for_total):
            delta = numeric_values["Total Footfall"][row_number] - (
                numeric_values["Total Visiting"][row_number]
                + numeric_values["Total Passing through"][row_number]
            )
            if abs(delta) > RECONCILIATION_TOLERANCE:
                total_reconciliation_failures.append(
                    {"csv_row_number": row_number, "difference": float(delta), "interval": row["Interval"], "date_value": row["Date"]}
                )
        if all(row_number in numeric_values[column] for column in required_for_average):
            delta = numeric_values["Average Footfall"][row_number] - (
                numeric_values["Average Visiting"][row_number]
                + numeric_values["Average Passing through"][row_number]
            )
            if abs(delta) > RECONCILIATION_TOLERANCE:
                average_reconciliation_failures.append(
                    {"csv_row_number": row_number, "difference": float(delta), "interval": row["Interval"], "date_value": row["Date"]}
                )

    exact_duplicate_groups = [
        {"count": count, "sample_values": dict(zip(columns, key))}
        for key, count in Counter(tuple(row[column] for column in columns) for row in rows).items()
        if count > 1
    ]

    repeated_dates = [
        {"date_value": value, "count": count}
        for value, count in Counter(row["Date"] for row in rows).most_common()
        if count > 1
    ]

    interval_counts = Counter(row["Interval"] for row in rows)
    event_name_counts = Counter(row["Event Name"] for row in rows)
    event_status_counts = Counter(row["Event took place"] for row in rows)

    coverage_by_event_status = defaultdict(lambda: Counter())
    coverage_by_event_name = defaultdict(lambda: Counter())
    for row in rows:
        status = row["Event took place"] or "(blank)"
        event_name = row["Event Name"] or "(blank)"
        coverage_by_event_status[status][row["Interval"]] += 1
        coverage_by_event_name[event_name][row["Interval"]] += 1

    numeric_summaries = {
        column: {
            "overall": quantile_summary(list(values_by_row.values())) if values_by_row else None,
            "by_interval": {
                interval: quantile_summary(
                    [
                        values_by_row[row_number]
                        for row_number, row in enumerate(rows, start=2)
                        if row["Interval"] == interval and row_number in values_by_row
                    ]
                )
                for interval in sorted(interval_counts)
                if [
                    values_by_row[row_number]
                    for row_number, row in enumerate(rows, start=2)
                    if row["Interval"] == interval and row_number in values_by_row
                ]
            },
        }
        for column, values_by_row in numeric_values.items()
    }

    parseable_date_values = list(parsed_dates.values())
    profile = {
        "dataset_path": str(dataset_path.relative_to(ROOT)),
        "record_count": len(rows),
        "header": columns,
        "expected_columns_present": missing_columns == [],
        "missing_columns": missing_columns,
        "extra_columns": extra_columns,
        "inferred_column_types": infer_column_types(rows),
        "aggregation_intervals": dict(sorted(interval_counts.items())),
        "date_range": {
            "parseable_min": min(parseable_date_values) if parseable_date_values else None,
            "parseable_max": max(parseable_date_values) if parseable_date_values else None,
            "parseable_count": len(parseable_date_values),
            "invalid_count": len(invalid_dates),
        },
        "event_names": dict(event_name_counts.most_common()),
        "event_status_values": dict(event_status_counts.most_common()),
        "missing_values": missing_values,
        "invalid_dates": {"count": len(invalid_dates), "sample_rows": invalid_dates[:20]},
        "weekday_labels_in_date_field": {"count": len(weekday_labels), "rows": weekday_labels},
        "exact_duplicates": {"duplicate_group_count": len(exact_duplicate_groups), "duplicate_extra_row_count": sum(group["count"] - 1 for group in exact_duplicate_groups), "groups": exact_duplicate_groups[:10]},
        "repeated_dates": {"date_value_count": len(repeated_dates), "top_values": repeated_dates[:20]},
        "negative_values": {column: {"count": len(values), "sample_rows": values[:10]} for column, values in negative_values.items()},
        "non_numeric_values": {column: {"count": len(values), "sample_rows": values[:10]} for column, values in non_numeric.items()},
        "outliers_iqr": detect_outliers(rows, numeric_values),
        "reconciliation": {
            "tolerance": float(RECONCILIATION_TOLERANCE),
            "total_footfall_failures": {
                "count": len(total_reconciliation_failures),
                "sample_rows": total_reconciliation_failures[:20],
            },
            "average_footfall_failures": {
                "count": len(average_reconciliation_failures),
                "sample_rows": average_reconciliation_failures[:20],
            },
        },
        "numeric_summaries": numeric_summaries,
        "coverage": {
            "by_event_status_and_interval": {status: dict(counts) for status, counts in sorted(coverage_by_event_status.items())},
            "by_event_name_and_interval": {name: dict(counts) for name, counts in sorted(coverage_by_event_name.items())},
        },
        "analytical_limitations": [
            "The dataset has only one area value, so comparisons across areas are not supported by the supplied data.",
            "Aggregate intervals use different scales and must not be combined silently.",
            "Event rows are observational; comparisons can describe differences but cannot prove causation.",
            "Weekday labels in the Date column need to be modelled as category labels until source semantics are confirmed.",
            "Event and non-event rows are unevenly distributed across intervals and dates.",
        ],
    }
    return profile


def render_markdown(profile: dict[str, Any]) -> str:
    lines = [
        "# Dataset Profile",
        "",
        f"Dataset: `{profile['dataset_path']}`",
        f"Records: {profile['record_count']}",
        f"Columns: {len(profile['header'])}",
        "",
        "## Aggregation Intervals",
        "",
    ]
    for interval, count in profile["aggregation_intervals"].items():
        lines.append(f"- `{interval}`: {count}")
    lines.extend(
        [
            "",
            "## Date Range",
            "",
            f"- Parseable minimum: {profile['date_range']['parseable_min']}",
            f"- Parseable maximum: {profile['date_range']['parseable_max']}",
            f"- Invalid date/category labels: {profile['date_range']['invalid_count']}",
            "",
            "## Reconciliation",
            "",
            f"- Total footfall failures: {profile['reconciliation']['total_footfall_failures']['count']}",
            f"- Average footfall failures: {profile['reconciliation']['average_footfall_failures']['count']}",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> None:
    args = parse_args()
    dataset_path = resolve_dataset(args.dataset)
    profile = profile_dataset(dataset_path)
    if args.format == "markdown":
        print(render_markdown(profile), end="")
    else:
        print(json.dumps(profile, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
