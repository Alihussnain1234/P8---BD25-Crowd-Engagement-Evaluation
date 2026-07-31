import { useMutation, useQuery } from "@tanstack/react-query";
import { FormEvent, ReactNode, useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import {
  AggregationInterval,
  AnalyticsFilters,
  DatasetRead,
  EventStatusFilter,
  exportFootfallRecordsCsv,
  fetchDataQualitySummary,
  fetchDatasets,
  fetchEventVsNonEvent,
  fetchFootfallRecords,
  fetchSummaryMetrics,
  fetchTimeSeries,
  fetchVisitingPassing,
  RecordExplorerFilters,
} from "../api/client";
import { useAuth } from "../auth-context";

const intervalLabels: Record<AggregationInterval, string> = {
  daily: "Daily",
  weekly: "Weekly",
  monthly: "Monthly",
  dayOfWeek: "Day of week",
};

interface ReportFormState {
  title: string;
  dataset_id: string;
  interval: AggregationInterval;
  start_date: string;
  end_date: string;
  event_name: string;
  event_status: EventStatusFilter;
  include_summary: boolean;
  include_charts: boolean;
  include_event_comparison: boolean;
  include_data_quality: boolean;
  include_records: boolean;
}

const defaultFormState: ReportFormState = {
  title: "BD25 Crowd Insights Evidence Report",
  dataset_id: "",
  interval: "daily",
  start_date: "",
  end_date: "",
  event_name: "",
  event_status: "all",
  include_summary: true,
  include_charts: true,
  include_event_comparison: false,
  include_data_quality: true,
  include_records: true,
};

const numberFormatter = new Intl.NumberFormat("en-GB", {
  maximumFractionDigits: 1,
});

export function Reports() {
  const { user } = useAuth();
  const [formState, setFormState] = useState<ReportFormState>(defaultFormState);
  const [appliedState, setAppliedState] = useState<ReportFormState | null>(null);
  const [generatedAt, setGeneratedAt] = useState<Date | null>(null);
  const filters = useMemo(
    () => toAnalyticsFilters(appliedState ?? formState),
    [appliedState, formState],
  );
  const activeState = appliedState ?? formState;

  const datasetsQuery = useQuery({
    queryKey: ["datasets"],
    queryFn: fetchDatasets,
    retry: false,
  });
  const summaryQuery = useQuery({
    enabled: Boolean(appliedState?.include_summary),
    queryKey: ["reports", "summary", filters],
    queryFn: () => fetchSummaryMetrics(filters),
    retry: false,
  });
  const timeSeriesQuery = useQuery({
    enabled: Boolean(appliedState?.include_charts),
    queryKey: ["reports", "time-series", filters],
    queryFn: () => fetchTimeSeries(filters),
    retry: false,
  });
  const visitingQuery = useQuery({
    enabled: Boolean(appliedState?.include_charts),
    queryKey: ["reports", "visiting", filters],
    queryFn: () => fetchVisitingPassing(filters),
    retry: false,
  });
  const dataQualityQuery = useQuery({
    enabled: Boolean(appliedState?.include_data_quality),
    queryKey: ["reports", "data-quality", filters],
    queryFn: () => fetchDataQualitySummary(filters),
    retry: false,
  });
  const eventComparisonQuery = useQuery({
    enabled: Boolean(appliedState?.include_event_comparison && appliedState.event_name.trim()),
    queryKey: ["reports", "event-comparison", filters],
    queryFn: () => fetchEventVsNonEvent(filters),
    retry: false,
  });
  const recordsQuery = useQuery({
    enabled: Boolean(appliedState?.include_records),
    queryKey: ["reports", "records", activeState],
    queryFn: () => fetchFootfallRecords(toRecordFilters(activeState)),
    retry: false,
  });
  const exportMutation = useMutation({
    mutationFn: () => exportFootfallRecordsCsv(toRecordFilters(activeState)),
    onSuccess: ({ blob, filename }) => {
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = filename;
      anchor.click();
      URL.revokeObjectURL(url);
    },
  });

  const isReportLoading =
    summaryQuery.isLoading ||
    timeSeriesQuery.isLoading ||
    visitingQuery.isLoading ||
    dataQualityQuery.isLoading ||
    eventComparisonQuery.isLoading ||
    recordsQuery.isLoading;
  const hasReportError =
    summaryQuery.isError ||
    timeSeriesQuery.isError ||
    visitingQuery.isError ||
    dataQualityQuery.isError ||
    eventComparisonQuery.isError ||
    recordsQuery.isError;

  function handlePreview(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setAppliedState({ ...formState, event_name: formState.event_name.trim() });
    setGeneratedAt(new Date());
  }

  function handlePrint() {
    if (!appliedState) {
      setAppliedState({ ...formState, event_name: formState.event_name.trim() });
      setGeneratedAt(new Date());
    }
    window.print();
  }

  return (
    <section className="mx-auto flex w-full max-w-7xl flex-1 flex-col gap-6 px-4 py-6 sm:px-6 lg:px-8">
      <ReportBuilder
        datasets={datasetsQuery.data?.items ?? []}
        formState={formState}
        isExporting={exportMutation.isPending}
        isLoadingDatasets={datasetsQuery.isLoading}
        onChange={setFormState}
        onExport={() => exportMutation.mutate()}
        onPreview={handlePreview}
        onPrint={handlePrint}
      />
      {exportMutation.isError ? (
        <div
          className="rounded-lg border border-red-300 bg-red-50 p-4 text-sm text-red-950"
          role="alert"
        >
          CSV export could not be generated. Check your permissions and selected filters.
        </div>
      ) : null}
      {!appliedState ? (
        <StatusPanel>Choose filters and sections, then preview the report.</StatusPanel>
      ) : null}
      {isReportLoading ? <StatusPanel>Generating report preview</StatusPanel> : null}
      {hasReportError ? (
        <div
          className="rounded-lg border border-red-300 bg-red-50 p-4 text-sm text-red-950"
          role="alert"
        >
          Report preview could not be generated from the selected data.
        </div>
      ) : null}
      {appliedState && !hasReportError ? (
        <PrintableReport
          dataQuality={dataQualityQuery.data}
          datasets={datasetsQuery.data?.items ?? []}
          eventComparison={eventComparisonQuery.data}
          generatedAt={generatedAt ?? new Date()}
          generatingUser={user?.display_name ?? "Unknown user"}
          records={recordsQuery.data?.items ?? []}
          recordsTotal={recordsQuery.data?.total_items ?? 0}
          state={appliedState}
          summary={summaryQuery.data}
          timeSeries={timeSeriesQuery.data?.items ?? []}
          visiting={visitingQuery.data?.items ?? []}
        />
      ) : null}
    </section>
  );
}

function ReportBuilder({
  datasets,
  formState,
  isExporting,
  isLoadingDatasets,
  onChange,
  onExport,
  onPreview,
  onPrint,
}: {
  datasets: DatasetRead[];
  formState: ReportFormState;
  isExporting: boolean;
  isLoadingDatasets: boolean;
  onChange: (state: ReportFormState) => void;
  onExport: () => void;
  onPreview: (event: FormEvent<HTMLFormElement>) => void;
  onPrint: () => void;
}) {
  return (
    <form
      className="no-print rounded-lg border border-slate-200 bg-white p-4 shadow-sm"
      onSubmit={onPreview}
    >
      <div className="flex flex-col gap-2 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-sm font-semibold uppercase text-teal-700">Assessment evidence</p>
          <h1 className="mt-2 text-3xl font-semibold text-slate-950">Reports</h1>
          <p className="mt-2 max-w-3xl text-sm text-slate-600">
            Preview a structured report, export the same filtered records to CSV, or print and save
            as PDF.
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          <button
            className="rounded-md border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-800 outline-none hover:bg-slate-100 focus:ring-2 focus:ring-teal-700 focus:ring-offset-2"
            disabled={isExporting}
            onClick={onExport}
            type="button"
          >
            {isExporting ? "Preparing CSV" : "Export filtered CSV"}
          </button>
          <button
            className="rounded-md border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-800 outline-none hover:bg-slate-100 focus:ring-2 focus:ring-teal-700 focus:ring-offset-2"
            onClick={onPrint}
            type="button"
          >
            Generate / print report
          </button>
          <button
            className="rounded-md bg-teal-700 px-4 py-2 text-sm font-semibold text-white outline-none hover:bg-teal-800 focus:ring-2 focus:ring-teal-700 focus:ring-offset-2"
            type="submit"
          >
            Preview report
          </button>
        </div>
      </div>
      <div className="mt-5 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <label className="flex flex-col gap-2 text-sm font-medium text-slate-800">
          Report title
          <input
            className="rounded-md border border-slate-300 px-3 py-2 text-slate-950 outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-700"
            onChange={(event) => onChange({ ...formState, title: event.target.value })}
            value={formState.title}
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
              onChange({ ...formState, interval: event.target.value as AggregationInterval })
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
            placeholder="Required for event comparison"
            value={formState.event_name}
          />
        </label>
      </div>
      <fieldset className="mt-5">
        <legend className="text-sm font-semibold text-slate-950">Report sections</legend>
        <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <SectionCheckbox
            checked={formState.include_summary}
            label="Summary statistics"
            onChange={(checked) => onChange({ ...formState, include_summary: checked })}
          />
          <SectionCheckbox
            checked={formState.include_charts}
            label="Selected charts"
            onChange={(checked) => onChange({ ...formState, include_charts: checked })}
          />
          <SectionCheckbox
            checked={formState.include_event_comparison}
            label="Event comparison"
            onChange={(checked) => onChange({ ...formState, include_event_comparison: checked })}
          />
          <SectionCheckbox
            checked={formState.include_data_quality}
            label="Data-quality warnings"
            onChange={(checked) => onChange({ ...formState, include_data_quality: checked })}
          />
          <SectionCheckbox
            checked={formState.include_records}
            label="Record sample"
            onChange={(checked) => onChange({ ...formState, include_records: checked })}
          />
        </div>
      </fieldset>
    </form>
  );
}

function SectionCheckbox({
  checked,
  label,
  onChange,
}: {
  checked: boolean;
  label: string;
  onChange: (checked: boolean) => void;
}) {
  return (
    <label className="flex items-center gap-3 rounded-md border border-slate-300 bg-slate-50 px-3 py-2 text-sm font-medium text-slate-800">
      <input
        checked={checked}
        className="h-4 w-4 accent-teal-700"
        onChange={(event) => onChange(event.target.checked)}
        type="checkbox"
      />
      {label}
    </label>
  );
}

function PrintableReport({
  dataQuality,
  datasets,
  eventComparison,
  generatedAt,
  generatingUser,
  records,
  recordsTotal,
  state,
  summary,
  timeSeries,
  visiting,
}: {
  dataQuality:
    | {
        validation_status_counts: Record<string, number>;
        issue_severity_counts: Record<string, number>;
        issue_rule_counts: Record<string, number>;
      }
    | undefined;
  datasets: DatasetRead[];
  eventComparison:
    | {
        event: { record_count: number; mean: number | null; median: number | null };
        baseline: { record_count: number; mean: number | null; median: number | null };
        absolute_difference: number | null;
        percentage_difference: number | null;
        methodological_warning: string;
      }
    | undefined;
  generatedAt: Date;
  generatingUser: string;
  records: {
    id: string;
    parsed_date: string | null;
    date_label: string | null;
    source_date_value: string;
    event_name_normalised: string | null;
    total_footfall: number;
    validation_status: string;
  }[];
  recordsTotal: number;
  state: ReportFormState;
  summary:
    | {
        meta: { record_count: number; warnings: string[] };
        total_footfall: { total: number; mean: number | null; median: number | null };
        total_visiting: { total: number };
        total_passing_through: { total: number };
        event_record_count: number;
      }
    | undefined;
  timeSeries: { period: string; total_footfall: number; mean_footfall: number | null }[];
  visiting: { period: string; total_visiting: number; total_passing_through: number }[];
}) {
  const dataset = datasets.find((item) => item.id === state.dataset_id);
  return (
    <article className="report-page rounded-lg border border-slate-200 bg-white p-6 shadow-sm">
      <header className="border-b border-slate-300 pb-5">
        <p className="text-sm font-semibold uppercase text-teal-700">BD25 Crowd Insights</p>
        <h2 className="mt-2 text-3xl font-semibold text-slate-950">{state.title}</h2>
        <dl className="mt-4 grid gap-3 text-sm text-slate-700 sm:grid-cols-2 lg:grid-cols-3">
          <ReportMeta label="Generated" value={generatedAt.toLocaleString()} />
          <ReportMeta label="Generating user" value={generatingUser} />
          <ReportMeta label="Dataset" value={dataset?.source_filename ?? "All imported datasets"} />
          <ReportMeta label="Selected interval" value={intervalLabels[state.interval]} />
          <ReportMeta
            label="Date range"
            value={`${state.start_date || "Any"} to ${state.end_date || "Any"}`}
          />
          <ReportMeta label="Event filter" value={state.event_name || "Any"} />
        </dl>
      </header>

      <ReportSection title="Applied Filters">
        <p className="text-sm text-slate-700">
          Dataset: {dataset?.source_filename ?? "All imported datasets"}; interval:{" "}
          {intervalLabels[state.interval]}; event status: {eventStatusLabel(state.event_status)};
          event name: {state.event_name || "Any"}.
        </p>
      </ReportSection>

      {state.include_summary && summary ? (
        <ReportSection title="Summary Statistics">
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <Metric label="Total footfall" value={formatNumber(summary.total_footfall.total)} />
            <Metric label="Mean footfall" value={formatNullable(summary.total_footfall.mean)} />
            <Metric label="Median footfall" value={formatNullable(summary.total_footfall.median)} />
            <Metric label="Observations" value={formatNumber(summary.meta.record_count)} />
            <Metric label="Total visiting" value={formatNumber(summary.total_visiting.total)} />
            <Metric
              label="Total passing through"
              value={formatNumber(summary.total_passing_through.total)}
            />
            <Metric label="Event records" value={formatNumber(summary.event_record_count)} />
          </div>
          {summary.meta.record_count === 0 ? (
            <p className="mt-3 rounded-md border border-amber-300 bg-amber-50 p-3 text-sm text-amber-950">
              Empty result: no records match the selected filters.
            </p>
          ) : null}
        </ReportSection>
      ) : null}

      {state.include_charts ? (
        <ReportSection title="Selected Charts">
          <div className="grid gap-4 lg:grid-cols-2">
            <ReportChart title="Footfall over time">
              <NoDataGuard itemCount={timeSeries.length}>
                <ResponsiveContainer height="100%" width="100%">
                  <LineChart data={timeSeries} margin={{ bottom: 12, left: 8, right: 18, top: 18 }}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="period" minTickGap={18} tickMargin={10} />
                    <YAxis domain={[0, "auto"]} tickFormatter={formatCompact} width={58} />
                    <Tooltip formatter={(value) => formatNumber(Number(value))} />
                    <Legend />
                    <Line
                      dataKey="total_footfall"
                      name="Total footfall"
                      stroke="#0f766e"
                      strokeWidth={2.5}
                      type="monotone"
                    />
                  </LineChart>
                </ResponsiveContainer>
              </NoDataGuard>
            </ReportChart>
            <ReportChart title="Visiting versus passing through">
              <NoDataGuard itemCount={visiting.length}>
                <ResponsiveContainer height="100%" width="100%">
                  <BarChart data={visiting} margin={{ bottom: 12, left: 8, right: 18, top: 18 }}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="period" minTickGap={18} tickMargin={10} />
                    <YAxis domain={[0, "auto"]} tickFormatter={formatCompact} width={58} />
                    <Tooltip formatter={(value) => formatNumber(Number(value))} />
                    <Legend />
                    <Bar dataKey="total_visiting" fill="#0f766e" name="Total visiting" />
                    <Bar
                      dataKey="total_passing_through"
                      fill="#475569"
                      name="Total passing through"
                    />
                  </BarChart>
                </ResponsiveContainer>
              </NoDataGuard>
            </ReportChart>
          </div>
        </ReportSection>
      ) : null}

      {state.include_event_comparison ? (
        <ReportSection title="Event Comparison">
          {eventComparison ? (
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <Metric
                label="Event sample"
                value={formatNumber(eventComparison.event.record_count)}
              />
              <Metric
                label="Baseline sample"
                value={formatNumber(eventComparison.baseline.record_count)}
              />
              <Metric label="Event mean" value={formatNullable(eventComparison.event.mean)} />
              <Metric label="Baseline mean" value={formatNullable(eventComparison.baseline.mean)} />
              <Metric
                label="Absolute difference"
                value={formatSigned(eventComparison.absolute_difference)}
              />
              <Metric
                label="Percentage difference"
                value={formatPercent(eventComparison.percentage_difference)}
              />
              <p className="rounded-md border border-amber-300 bg-amber-50 p-3 text-sm text-amber-950 sm:col-span-2 lg:col-span-4">
                {eventComparison.methodological_warning}
              </p>
            </div>
          ) : (
            <p className="text-sm text-slate-700">
              Select an event name and preview again to include event comparison statistics.
            </p>
          )}
        </ReportSection>
      ) : null}

      {state.include_data_quality ? (
        <ReportSection title="Data-Quality Warnings">
          {dataQuality ? (
            <div className="grid gap-3 lg:grid-cols-3">
              <KeyValueList
                title="Validation status"
                values={dataQuality.validation_status_counts}
              />
              <KeyValueList title="Issue severities" values={dataQuality.issue_severity_counts} />
              <KeyValueList title="Issue rules" values={dataQuality.issue_rule_counts} />
            </div>
          ) : (
            <p className="text-sm text-slate-700">No data-quality summary is available.</p>
          )}
        </ReportSection>
      ) : null}

      {state.include_records ? (
        <ReportSection title="Record Sample">
          <p className="mb-3 text-sm text-slate-700">
            Showing up to 10 records from {formatNumber(recordsTotal)} filtered records. Use CSV
            export for the complete filtered table.
          </p>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[760px] border-collapse text-left text-sm">
              <thead className="bg-slate-100">
                <tr>
                  <th className="border border-slate-300 px-2 py-2" scope="col">
                    Date or category
                  </th>
                  <th className="border border-slate-300 px-2 py-2" scope="col">
                    Event name
                  </th>
                  <th className="border border-slate-300 px-2 py-2" scope="col">
                    Total footfall
                  </th>
                  <th className="border border-slate-300 px-2 py-2" scope="col">
                    Validation status
                  </th>
                </tr>
              </thead>
              <tbody>
                {records.length ? (
                  records.map((record) => (
                    <tr key={record.id}>
                      <td className="border border-slate-300 px-2 py-2">
                        {record.parsed_date ?? record.date_label ?? record.source_date_value}
                      </td>
                      <td className="border border-slate-300 px-2 py-2">
                        {record.event_name_normalised ?? "No event name recorded"}
                      </td>
                      <td className="border border-slate-300 px-2 py-2 tabular-nums">
                        {formatNumber(record.total_footfall)}
                      </td>
                      <td className="border border-slate-300 px-2 py-2">
                        {record.validation_status.replace(/_/g, " ")}
                      </td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td className="border border-slate-300 px-2 py-2" colSpan={4}>
                      Empty result: no records match the selected filters.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </ReportSection>
      ) : null}

      <ReportSection title="Methodology Note">
        <p className="text-sm text-slate-700">
          Analytics use one selected aggregation interval at a time. Event comparisons are
          descriptive only and do not prove causation. CSV exports are filtered through the same API
          filter model and protect spreadsheet users from formula injection.
        </p>
      </ReportSection>

      <footer className="mt-8 border-t border-slate-300 pt-4 text-sm text-slate-700">
        <strong>Confidentiality notice:</strong> This report is prepared for supplementary
        assessment evidence and should be handled according to the coursework NDA and institutional
        requirements.
      </footer>
    </article>
  );
}

function ReportMeta({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt className="font-semibold text-slate-950">{label}</dt>
      <dd>{value}</dd>
    </div>
  );
}

function ReportSection({ children, title }: { children: ReactNode; title: string }) {
  return (
    <section className="report-section mt-6 break-inside-avoid">
      <h3 className="mb-3 text-xl font-semibold text-slate-950">{title}</h3>
      {children}
    </section>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-md border border-slate-300 bg-slate-50 p-3">
      <p className="text-sm text-slate-600">{label}</p>
      <p className="mt-1 text-xl font-semibold text-slate-950">{value}</p>
    </div>
  );
}

function ReportChart({ children, title }: { children: ReactNode; title: string }) {
  return (
    <figure className="break-inside-avoid rounded-md border border-slate-300 p-3">
      <figcaption className="mb-2 text-sm font-semibold text-slate-950">{title}</figcaption>
      <div className="h-64 min-h-64 w-full" data-testid="report-chart-container">
        {children}
      </div>
    </figure>
  );
}

function KeyValueList({ title, values }: { title: string; values: Record<string, number> }) {
  const entries = Object.entries(values);
  return (
    <div className="rounded-md border border-slate-300 p-3">
      <h4 className="text-sm font-semibold text-slate-950">{title}</h4>
      {entries.length ? (
        <dl className="mt-2 space-y-1 text-sm">
          {entries.map(([key, value]) => (
            <div className="flex justify-between gap-4" key={key}>
              <dt className="capitalize text-slate-700">{key.replace(/_/g, " ")}</dt>
              <dd className="font-semibold tabular-nums text-slate-950">{formatNumber(value)}</dd>
            </div>
          ))}
        </dl>
      ) : (
        <p className="mt-2 text-sm text-slate-700">None recorded.</p>
      )}
    </div>
  );
}

function NoDataGuard({ children, itemCount }: { children: ReactNode; itemCount: number }) {
  if (itemCount === 0) {
    return (
      <div className="flex h-full items-center justify-center rounded-md border border-dashed border-slate-300 bg-slate-50 p-4 text-center text-sm text-slate-600">
        No chart data matches the selected filters.
      </div>
    );
  }
  return <>{children}</>;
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

function toAnalyticsFilters(state: ReportFormState): AnalyticsFilters {
  return {
    dataset_id: state.dataset_id || undefined,
    interval: state.interval,
    start_date: state.start_date || undefined,
    end_date: state.end_date || undefined,
    event_name: state.event_name.trim() || undefined,
    event_status: state.event_status === "all" ? undefined : state.event_status === "true",
  };
}

function toRecordFilters(state: ReportFormState): RecordExplorerFilters {
  return {
    dataset_id: state.dataset_id || undefined,
    interval: state.interval,
    start_date: state.start_date || undefined,
    end_date: state.end_date || undefined,
    event_name: state.event_name.trim() || undefined,
    event_status: state.event_status === "all" ? undefined : state.event_status === "true",
    sort_by: "date",
    sort_direction: "asc",
    page: 1,
    page_size: 10,
  };
}

function eventStatusLabel(value: EventStatusFilter): string {
  if (value === "true") {
    return "Event records";
  }
  if (value === "false") {
    return "Non-event records";
  }
  return "All statuses";
}

function formatNumber(value: number): string {
  return numberFormatter.format(value);
}

function formatCompact(value: number): string {
  return new Intl.NumberFormat("en-GB", {
    maximumFractionDigits: 1,
    notation: "compact",
  }).format(value);
}

function formatNullable(value: number | null): string {
  return value === null ? "No data" : formatNumber(value);
}

function formatSigned(value: number | null): string {
  if (value === null) {
    return "No data";
  }
  return value > 0 ? `+${formatNumber(value)}` : formatNumber(value);
}

function formatPercent(value: number | null): string {
  if (value === null) {
    return "Not calculated";
  }
  return `${formatNumber(value)}%`;
}
