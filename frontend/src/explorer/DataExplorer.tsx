import { useMutation, useQuery } from "@tanstack/react-query";
import { FormEvent, ReactNode, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";

import {
  AggregationInterval,
  DatasetRead,
  EventStatusFilter,
  exportFootfallRecordsCsv,
  fetchDatasets,
  fetchFootfallRecords,
  FootfallRecordExplorerItem,
  RecordExplorerFilters,
  RecordSortField,
  SortDirection,
} from "../api/client";
import { useAuth } from "../auth-context";

const intervalLabels: Record<AggregationInterval, string> = {
  daily: "Daily",
  weekly: "Weekly",
  monthly: "Monthly",
  dayOfWeek: "Day of week",
};

const sortLabels: Record<RecordSortField, string> = {
  date: "Date or category",
  interval: "Interval",
  event_name: "Event name",
  event_status: "Event status",
  total_footfall: "Total footfall",
  average_footfall: "Average footfall",
  total_visiting: "Total visiting",
  total_passing_through: "Total passing through",
  validation_status: "Validation status",
};

const sortableColumns: { field: RecordSortField; label: string }[] = [
  { field: "date", label: "Date or category" },
  { field: "interval", label: "Interval" },
  { field: "event_name", label: "Event name" },
  { field: "event_status", label: "Event status" },
  { field: "total_footfall", label: "Total footfall" },
  { field: "average_footfall", label: "Average footfall" },
  { field: "total_visiting", label: "Total visiting" },
  { field: "total_passing_through", label: "Total passing through" },
  { field: "validation_status", label: "Validation status" },
];

interface FilterFormState {
  dataset_id: string;
  interval: AggregationInterval;
  start_date: string;
  end_date: string;
  event_name: string;
  event_status: EventStatusFilter;
  minimum_footfall: string;
  maximum_footfall: string;
  search_term: string;
  page_size: string;
}

const defaultFormState: FilterFormState = {
  dataset_id: "",
  interval: "daily",
  start_date: "",
  end_date: "",
  event_name: "",
  event_status: "all",
  minimum_footfall: "",
  maximum_footfall: "",
  search_term: "",
  page_size: "25",
};

const numberFormatter = new Intl.NumberFormat("en-GB", {
  maximumFractionDigits: 1,
});

export function DataExplorer() {
  const [searchParams, setSearchParams] = useSearchParams();
  const { user } = useAuth();
  const canExport = user?.role === "analyst" || user?.role === "administrator";
  const filters = useMemo(() => filtersFromSearchParams(searchParams), [searchParams]);
  const [formState, setFormState] = useState<FilterFormState>(() =>
    formStateFromSearchParams(searchParams),
  );
  const [expandedRows, setExpandedRows] = useState<Set<string>>(() => new Set());

  const datasetsQuery = useQuery({
    queryKey: ["datasets"],
    queryFn: fetchDatasets,
    retry: false,
  });
  const recordsQuery = useQuery({
    queryKey: ["records", filters],
    queryFn: () => fetchFootfallRecords(filters),
    retry: false,
  });
  const exportMutation = useMutation({
    mutationFn: () => exportFootfallRecordsCsv(filters),
    onSuccess: ({ blob, filename }) => {
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = filename;
      anchor.click();
      URL.revokeObjectURL(url);
    },
  });

  function applySearchParams(next: URLSearchParams) {
    setSearchParams(next, { replace: false });
    setExpandedRows(new Set());
  }

  function handleApply(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    applySearchParams(searchParamsFromForm(formState, filters.sort_by, filters.sort_direction, 1));
  }

  function handleClear() {
    setFormState(defaultFormState);
    applySearchParams(new URLSearchParams());
  }

  function handlePageChange(page: number) {
    const next = new URLSearchParams(searchParams);
    if (page <= 1) {
      next.delete("page");
    } else {
      next.set("page", String(page));
    }
    applySearchParams(next);
  }

  function handleSort(field: RecordSortField) {
    const nextDirection: SortDirection =
      filters.sort_by === field && filters.sort_direction === "asc" ? "desc" : "asc";
    const next = new URLSearchParams(searchParams);
    next.set("sort_by", field);
    next.set("sort_direction", nextDirection);
    next.delete("page");
    applySearchParams(next);
  }

  function toggleRow(recordId: string) {
    setExpandedRows((current) => {
      const next = new Set(current);
      if (next.has(recordId)) {
        next.delete(recordId);
      } else {
        next.add(recordId);
      }
      return next;
    });
  }

  return (
    <section className="mx-auto flex w-full max-w-7xl flex-1 flex-col gap-6 px-4 py-6 sm:px-6 lg:px-8">
      <ExplorerHeader interval={filters.interval} />
      <FilterPanel
        datasets={datasetsQuery.data?.items ?? []}
        formState={formState}
        isLoadingDatasets={datasetsQuery.isLoading}
        onApply={handleApply}
        onChange={setFormState}
        onClear={handleClear}
      />
      <AppliedFilters datasets={datasetsQuery.data?.items ?? []} filters={filters} />

      <div className="flex flex-col gap-3 rounded-lg border border-slate-200 bg-white p-4 shadow-sm sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-lg font-semibold text-slate-950">Filtered records</h2>
          <p className="mt-1 text-sm text-slate-600" aria-live="polite">
            {recordsQuery.isLoading
              ? "Loading records"
              : `${numberFormatter.format(recordsQuery.data?.total_items ?? 0)} records match the current filters.`}
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          {canExport ? (
            <button
              className="rounded-md bg-teal-700 px-4 py-2 text-sm font-semibold text-white outline-none hover:bg-teal-800 focus:ring-2 focus:ring-teal-700 focus:ring-offset-2 disabled:cursor-not-allowed disabled:bg-slate-500"
              disabled={exportMutation.isPending || recordsQuery.isLoading}
              onClick={() => exportMutation.mutate()}
              type="button"
            >
              {exportMutation.isPending ? "Preparing export" : "Export filtered CSV"}
            </button>
          ) : (
            <span className="rounded-md border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-amber-950">
              CSV export requires Analyst access.
            </span>
          )}
        </div>
      </div>

      {exportMutation.isError ? (
        <div
          className="rounded-lg border border-red-300 bg-red-50 p-4 text-sm text-red-950"
          role="alert"
        >
          CSV export could not be prepared. Check your permissions and active filters.
        </div>
      ) : null}
      {recordsQuery.isError ? <ErrorState /> : null}

      {!recordsQuery.isError ? (
        <RecordTable
          expandedRows={expandedRows}
          filters={filters}
          isLoading={recordsQuery.isLoading}
          items={recordsQuery.data?.items ?? []}
          onSort={handleSort}
          onToggleRow={toggleRow}
        />
      ) : null}

      {recordsQuery.data ? (
        <PaginationControls
          onPageChange={handlePageChange}
          page={recordsQuery.data.page}
          pageSize={recordsQuery.data.page_size}
          totalItems={recordsQuery.data.total_items}
          totalPages={recordsQuery.data.total_pages}
        />
      ) : null}
    </section>
  );
}

function ExplorerHeader({ interval }: { interval: AggregationInterval }) {
  return (
    <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
      <div>
        <p className="text-sm font-semibold uppercase text-teal-700">Record-level inspection</p>
        <h1 className="mt-2 text-3xl font-semibold text-slate-950">Explore Data</h1>
        <p className="mt-2 max-w-3xl text-sm text-slate-600">
          Browse imported footfall rows with source traceability, validation status and warnings.
        </p>
      </div>
      <div className="rounded-lg border border-teal-700 bg-white px-4 py-3 text-sm shadow-sm">
        <span className="block font-medium text-slate-600">Selected interval</span>
        <strong className="text-xl text-teal-800">{intervalLabels[interval]}</strong>
      </div>
    </div>
  );
}

function FilterPanel({
  datasets,
  formState,
  isLoadingDatasets,
  onApply,
  onChange,
  onClear,
}: {
  datasets: DatasetRead[];
  formState: FilterFormState;
  isLoadingDatasets: boolean;
  onApply: (event: FormEvent<HTMLFormElement>) => void;
  onChange: (state: FilterFormState) => void;
  onClear: () => void;
}) {
  return (
    <form className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm" onSubmit={onApply}>
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <label className="flex flex-col gap-2 text-sm font-medium text-slate-800">
          Search
          <input
            className="rounded-md border border-slate-300 px-3 py-2 text-slate-950 outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-700"
            onChange={(event) => onChange({ ...formState, search_term: event.target.value })}
            placeholder="Area, date or event"
            type="search"
            value={formState.search_term}
          />
        </label>

        <label className="flex flex-col gap-2 text-sm font-medium text-slate-800">
          Dataset
          <select
            className="rounded-md border border-slate-300 bg-white px-3 py-2 text-slate-950 outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-700"
            disabled={isLoadingDatasets}
            onChange={(event) => onChange({ ...formState, dataset_id: event.target.value })}
            value={formState.dataset_id}
          >
            <option value="">All imported datasets</option>
            {datasets.map((dataset) => (
              <option key={dataset.id} value={dataset.id}>
                {dataset.source_filename}
              </option>
            ))}
          </select>
        </label>

        <label className="flex flex-col gap-2 text-sm font-medium text-slate-800">
          Interval
          <select
            className="rounded-md border border-slate-300 bg-white px-3 py-2 text-slate-950 outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-700"
            onChange={(event) =>
              onChange({
                ...formState,
                interval: event.target.value as AggregationInterval,
              })
            }
            value={formState.interval}
          >
            <option value="daily">Daily</option>
            <option value="weekly">Weekly</option>
            <option value="monthly">Monthly</option>
            <option value="dayOfWeek">Day of week</option>
          </select>
        </label>

        <label className="flex flex-col gap-2 text-sm font-medium text-slate-800">
          Event status
          <select
            className="rounded-md border border-slate-300 bg-white px-3 py-2 text-slate-950 outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-700"
            onChange={(event) =>
              onChange({ ...formState, event_status: event.target.value as EventStatusFilter })
            }
            value={formState.event_status}
          >
            <option value="all">All statuses</option>
            <option value="true">Event records</option>
            <option value="false">Non-event records</option>
          </select>
        </label>

        <label className="flex flex-col gap-2 text-sm font-medium text-slate-800">
          Start date
          <input
            className="rounded-md border border-slate-300 px-3 py-2 text-slate-950 outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-700"
            onChange={(event) => onChange({ ...formState, start_date: event.target.value })}
            type="date"
            value={formState.start_date}
          />
        </label>

        <label className="flex flex-col gap-2 text-sm font-medium text-slate-800">
          End date
          <input
            className="rounded-md border border-slate-300 px-3 py-2 text-slate-950 outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-700"
            onChange={(event) => onChange({ ...formState, end_date: event.target.value })}
            type="date"
            value={formState.end_date}
          />
        </label>

        <label className="flex flex-col gap-2 text-sm font-medium text-slate-800">
          Event name
          <input
            className="rounded-md border border-slate-300 px-3 py-2 text-slate-950 outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-700"
            onChange={(event) => onChange({ ...formState, event_name: event.target.value })}
            placeholder="Exact event name"
            type="search"
            value={formState.event_name}
          />
        </label>

        <label className="flex flex-col gap-2 text-sm font-medium text-slate-800">
          Page size
          <select
            className="rounded-md border border-slate-300 bg-white px-3 py-2 text-slate-950 outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-700"
            onChange={(event) => onChange({ ...formState, page_size: event.target.value })}
            value={formState.page_size}
          >
            <option value="10">10 rows</option>
            <option value="25">25 rows</option>
            <option value="50">50 rows</option>
            <option value="100">100 rows</option>
          </select>
        </label>

        <label className="flex flex-col gap-2 text-sm font-medium text-slate-800">
          Minimum footfall
          <input
            className="rounded-md border border-slate-300 px-3 py-2 text-slate-950 outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-700"
            min="0"
            onChange={(event) => onChange({ ...formState, minimum_footfall: event.target.value })}
            type="number"
            value={formState.minimum_footfall}
          />
        </label>

        <label className="flex flex-col gap-2 text-sm font-medium text-slate-800">
          Maximum footfall
          <input
            className="rounded-md border border-slate-300 px-3 py-2 text-slate-950 outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-700"
            min="0"
            onChange={(event) => onChange({ ...formState, maximum_footfall: event.target.value })}
            type="number"
            value={formState.maximum_footfall}
          />
        </label>
      </div>
      <div className="mt-4 flex flex-wrap gap-3">
        <button
          className="rounded-md bg-teal-700 px-4 py-2 text-sm font-semibold text-white outline-none hover:bg-teal-800 focus:ring-2 focus:ring-teal-700 focus:ring-offset-2"
          type="submit"
        >
          Apply filters
        </button>
        <button
          className="rounded-md border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-800 outline-none hover:bg-slate-100 focus:ring-2 focus:ring-teal-700 focus:ring-offset-2"
          onClick={onClear}
          type="button"
        >
          Clear all
        </button>
      </div>
    </form>
  );
}

function AppliedFilters({
  datasets,
  filters,
}: {
  datasets: DatasetRead[];
  filters: RecordExplorerFilters;
}) {
  const dataset = datasets.find((item) => item.id === filters.dataset_id);
  const chips = [
    `Interval: ${intervalLabels[filters.interval]}`,
    `Dataset: ${dataset?.source_filename ?? "All imported datasets"}`,
    `Search: ${filters.search_term ?? "Any"}`,
    `Start: ${filters.start_date ?? "Any"}`,
    `End: ${filters.end_date ?? "Any"}`,
    `Event name: ${filters.event_name ?? "Any"}`,
    `Event status: ${eventFilterLabel(filters.event_status)}`,
    `Footfall: ${filters.minimum_footfall ?? "0"} to ${filters.maximum_footfall ?? "Any"}`,
    `Sort: ${sortLabels[filters.sort_by]} ${filters.sort_direction}`,
  ];

  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
      <h2 className="text-sm font-semibold text-slate-950">Applied filters</h2>
      <ul className="mt-3 flex flex-wrap gap-2" aria-label="Applied filters">
        {chips.map((chip) => (
          <li
            className="rounded-md border border-slate-300 bg-slate-50 px-3 py-1 text-sm text-slate-700"
            key={chip}
          >
            {chip}
          </li>
        ))}
      </ul>
    </div>
  );
}

function RecordTable({
  expandedRows,
  filters,
  isLoading,
  items,
  onSort,
  onToggleRow,
}: {
  expandedRows: Set<string>;
  filters: RecordExplorerFilters;
  isLoading: boolean;
  items: FootfallRecordExplorerItem[];
  onSort: (field: RecordSortField) => void;
  onToggleRow: (recordId: string) => void;
}) {
  if (isLoading) {
    return <StatusPanel>Loading filtered records</StatusPanel>;
  }

  if (items.length === 0) {
    return <StatusPanel>No footfall records match the active filters.</StatusPanel>;
  }

  return (
    <div className="overflow-hidden rounded-lg border border-slate-200 bg-white shadow-sm">
      <div className="overflow-x-auto">
        <table className="min-w-[1120px] w-full border-collapse text-left text-sm">
          <caption className="sr-only">Filtered Bradford footfall records</caption>
          <thead className="bg-slate-100 text-slate-800">
            <tr>
              <th className="w-16 px-3 py-3 font-semibold" scope="col">
                Details
              </th>
              {sortableColumns.map((column) => (
                <th className="px-3 py-3 font-semibold" key={column.field} scope="col">
                  <button
                    aria-label={`Sort by ${column.label} ${
                      filters.sort_by === column.field && filters.sort_direction === "asc"
                        ? "descending"
                        : "ascending"
                    }`}
                    className="inline-flex items-center gap-2 rounded-md px-1 py-1 text-left outline-none hover:text-teal-800 focus:ring-2 focus:ring-teal-700"
                    onClick={() => onSort(column.field)}
                    type="button"
                  >
                    <span>{column.label}</span>
                    <span aria-hidden="true">{sortGlyph(filters, column.field)}</span>
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {items.map((record) => (
              <RecordRows
                expanded={expandedRows.has(record.id)}
                key={record.id}
                onToggle={() => onToggleRow(record.id)}
                record={record}
              />
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function RecordRows({
  expanded,
  onToggle,
  record,
}: {
  expanded: boolean;
  onToggle: () => void;
  record: FootfallRecordExplorerItem;
}) {
  const detailsId = `record-details-${record.id}`;
  return (
    <>
      <tr className="align-top hover:bg-slate-50">
        <td className="px-3 py-3">
          <button
            aria-controls={detailsId}
            aria-expanded={expanded}
            className="rounded-md border border-slate-300 px-2 py-1 text-xs font-semibold text-slate-800 outline-none hover:bg-slate-100 focus:ring-2 focus:ring-teal-700"
            onClick={onToggle}
            type="button"
          >
            {expanded ? "Hide" : "Show"}
          </button>
        </td>
        <td className="px-3 py-3">
          <DateCell record={record} />
        </td>
        <td className="px-3 py-3">{intervalLabels[record.aggregation_interval]}</td>
        <td className="px-3 py-3">
          {record.event_name_normalised ? (
            record.event_name_normalised
          ) : (
            <span className="text-slate-500">No event name recorded</span>
          )}
        </td>
        <td className="px-3 py-3">{eventValueLabel(record.event_took_place)}</td>
        <td className="px-3 py-3 tabular-nums">{formatNumber(record.total_footfall)}</td>
        <td className="px-3 py-3 tabular-nums">{formatNumber(record.average_footfall)}</td>
        <td className="px-3 py-3 tabular-nums">{formatNumber(record.total_visiting)}</td>
        <td className="px-3 py-3 tabular-nums">{formatNumber(record.total_passing_through)}</td>
        <td className="px-3 py-3">
          <ValidationBadge record={record} />
        </td>
      </tr>
      {expanded ? (
        <tr id={detailsId}>
          <td className="bg-slate-50 px-4 py-4" colSpan={10}>
            <RecordDetails record={record} />
          </td>
        </tr>
      ) : null}
    </>
  );
}

function DateCell({ record }: { record: FootfallRecordExplorerItem }) {
  const displayValue =
    record.date_value_type === "calendar_date"
      ? (record.parsed_date ?? record.source_date_value)
      : (record.date_label ?? record.source_date_value);
  const label = record.date_value_type === "calendar_date" ? "Real date" : "Category label";
  return (
    <div className="flex min-w-36 flex-col gap-1">
      <span className="font-medium text-slate-950">{displayValue}</span>
      <span className="w-fit rounded-md border border-slate-300 bg-slate-50 px-2 py-0.5 text-xs text-slate-700">
        {label}
      </span>
    </div>
  );
}

function ValidationBadge({ record }: { record: FootfallRecordExplorerItem }) {
  const hasWarnings = record.validation_status === "accepted_with_warnings";
  const classes = hasWarnings
    ? "border-amber-300 bg-amber-50 text-amber-950"
    : "border-teal-300 bg-teal-50 text-teal-950";
  return (
    <span className={`inline-flex rounded-md border px-2 py-1 text-xs font-semibold ${classes}`}>
      {hasWarnings ? `Warnings (${record.import_issues.length})` : "Accepted"}
    </span>
  );
}

function RecordDetails({ record }: { record: FootfallRecordExplorerItem }) {
  return (
    <div className="grid gap-4 lg:grid-cols-3">
      <DetailBlock title="Source traceability">
        <p>Dataset ID: {record.dataset_id}</p>
        <p>Source row: {record.source_row_number}</p>
        <p>Source file line: {record.source_file_line_number}</p>
        <p>Area: {record.area}</p>
      </DetailBlock>
      <DetailBlock title="Original event values">
        <p>Raw event name: {record.event_name_raw?.trim() || "Blank"}</p>
        <p>Normalised event name: {record.event_name_normalised || "No event name recorded"}</p>
        <p>Raw event status: {record.event_status_raw?.trim() || "Blank"}</p>
      </DetailBlock>
      <DetailBlock title="Validation warnings">
        {record.import_issues.length ? (
          <ul className="space-y-2">
            {record.import_issues.map((issue) => (
              <li key={issue.id}>
                <strong>{issue.rule_id}</strong>: {issue.message}
              </li>
            ))}
          </ul>
        ) : (
          <p>No row-level validation warnings are recorded.</p>
        )}
      </DetailBlock>
    </div>
  );
}

function DetailBlock({ children, title }: { children: ReactNode; title: string }) {
  return (
    <div>
      <h3 className="text-sm font-semibold text-slate-950">{title}</h3>
      <div className="mt-2 space-y-1 break-words text-sm text-slate-700">{children}</div>
    </div>
  );
}

function PaginationControls({
  onPageChange,
  page,
  pageSize,
  totalItems,
  totalPages,
}: {
  onPageChange: (page: number) => void;
  page: number;
  pageSize: number;
  totalItems: number;
  totalPages: number;
}) {
  const start = totalItems === 0 ? 0 : (page - 1) * pageSize + 1;
  const end = Math.min(totalItems, page * pageSize);
  return (
    <div className="flex flex-col gap-3 rounded-lg border border-slate-200 bg-white p-4 text-sm shadow-sm sm:flex-row sm:items-center sm:justify-between">
      <p className="text-slate-700">
        Showing {numberFormatter.format(start)} to {numberFormatter.format(end)} of{" "}
        {numberFormatter.format(totalItems)} records
      </p>
      <div className="flex gap-2">
        <button
          className="rounded-md border border-slate-300 px-3 py-2 font-semibold text-slate-800 outline-none hover:bg-slate-100 focus:ring-2 focus:ring-teal-700 disabled:cursor-not-allowed disabled:text-slate-400"
          disabled={page <= 1}
          onClick={() => onPageChange(page - 1)}
          type="button"
        >
          Previous
        </button>
        <span className="rounded-md border border-slate-300 px-3 py-2 text-slate-700">
          Page {page} of {totalPages}
        </span>
        <button
          className="rounded-md border border-slate-300 px-3 py-2 font-semibold text-slate-800 outline-none hover:bg-slate-100 focus:ring-2 focus:ring-teal-700 disabled:cursor-not-allowed disabled:text-slate-400"
          disabled={page >= totalPages}
          onClick={() => onPageChange(page + 1)}
          type="button"
        >
          Next
        </button>
      </div>
    </div>
  );
}

function ErrorState() {
  return (
    <div className="rounded-lg border border-red-300 bg-red-50 p-5 text-red-950" role="alert">
      Filtered records could not be loaded. Check the API service and try again.
    </div>
  );
}

function StatusPanel({ children }: { children: ReactNode }) {
  return (
    <div
      className="rounded-lg border border-slate-200 bg-white p-5 text-sm text-slate-700 shadow-sm"
      role="status"
    >
      {children}
    </div>
  );
}

function filtersFromSearchParams(searchParams: URLSearchParams): RecordExplorerFilters {
  return {
    dataset_id: optionalParam(searchParams, "dataset_id"),
    interval: parseInterval(searchParams.get("interval")),
    start_date: optionalParam(searchParams, "start_date"),
    end_date: optionalParam(searchParams, "end_date"),
    event_name: optionalParam(searchParams, "event_name"),
    event_status: parseEventStatus(searchParams.get("event_status")),
    minimum_footfall: optionalParam(searchParams, "minimum_footfall"),
    maximum_footfall: optionalParam(searchParams, "maximum_footfall"),
    search_term: optionalParam(searchParams, "search_term"),
    sort_by: parseSortField(searchParams.get("sort_by")),
    sort_direction: parseSortDirection(searchParams.get("sort_direction")),
    page: parsePositiveInteger(searchParams.get("page"), 1),
    page_size: parsePositiveInteger(searchParams.get("page_size"), 25),
  };
}

function formStateFromSearchParams(searchParams: URLSearchParams): FilterFormState {
  const eventStatus = searchParams.get("event_status");
  return {
    ...defaultFormState,
    dataset_id: searchParams.get("dataset_id") ?? "",
    interval: parseInterval(searchParams.get("interval")),
    start_date: searchParams.get("start_date") ?? "",
    end_date: searchParams.get("end_date") ?? "",
    event_name: searchParams.get("event_name") ?? "",
    event_status: eventStatus === "true" || eventStatus === "false" ? eventStatus : "all",
    minimum_footfall: searchParams.get("minimum_footfall") ?? "",
    maximum_footfall: searchParams.get("maximum_footfall") ?? "",
    search_term: searchParams.get("search_term") ?? "",
    page_size: searchParams.get("page_size") ?? defaultFormState.page_size,
  };
}

function searchParamsFromForm(
  state: FilterFormState,
  sortBy: RecordSortField,
  sortDirection: SortDirection,
  page: number,
): URLSearchParams {
  const params = new URLSearchParams();
  params.set("interval", state.interval);
  params.set("sort_by", sortBy);
  params.set("sort_direction", sortDirection);
  params.set("page_size", state.page_size);
  if (page > 1) {
    params.set("page", String(page));
  }
  appendIfPresent(params, "dataset_id", state.dataset_id);
  appendIfPresent(params, "start_date", state.start_date);
  appendIfPresent(params, "end_date", state.end_date);
  appendIfPresent(params, "event_name", state.event_name.trim());
  appendIfPresent(params, "minimum_footfall", state.minimum_footfall);
  appendIfPresent(params, "maximum_footfall", state.maximum_footfall);
  appendIfPresent(params, "search_term", state.search_term.trim());
  if (state.event_status !== "all") {
    params.set("event_status", state.event_status);
  }
  return params;
}

function appendIfPresent(params: URLSearchParams, key: string, value: string) {
  if (value) {
    params.set(key, value);
  }
}

function optionalParam(searchParams: URLSearchParams, key: string): string | undefined {
  return searchParams.get(key) || undefined;
}

function parseInterval(value: string | null): AggregationInterval {
  return value === "weekly" || value === "monthly" || value === "dayOfWeek" ? value : "daily";
}

function parseSortField(value: string | null): RecordSortField {
  return sortableColumns.some((column) => column.field === value)
    ? (value as RecordSortField)
    : "date";
}

function parseSortDirection(value: string | null): SortDirection {
  return value === "desc" ? "desc" : "asc";
}

function parseEventStatus(value: string | null): boolean | undefined {
  if (value === "true") {
    return true;
  }
  if (value === "false") {
    return false;
  }
  return undefined;
}

function parsePositiveInteger(value: string | null, fallback: number): number {
  const parsed = Number(value);
  return Number.isInteger(parsed) && parsed > 0 ? parsed : fallback;
}

function sortGlyph(filters: RecordExplorerFilters, field: RecordSortField): string {
  if (filters.sort_by !== field) {
    return "-";
  }
  return filters.sort_direction === "asc" ? "asc" : "desc";
}

function eventValueLabel(value: boolean | null): string {
  if (value === true) {
    return "Event";
  }
  if (value === false) {
    return "Non-event";
  }
  return "Unknown";
}

function eventFilterLabel(value: boolean | undefined): string {
  if (value === true) {
    return "Event records";
  }
  if (value === false) {
    return "Non-event records";
  }
  return "Any";
}

function formatNumber(value: number): string {
  return numberFormatter.format(value);
}
