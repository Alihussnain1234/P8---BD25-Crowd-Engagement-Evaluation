import { useQuery } from "@tanstack/react-query";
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
  fetchDatasets,
  fetchDayOfWeek,
  fetchEventNameComparison,
  fetchEventVsNonEvent,
  fetchHighestLowestPeriods,
  fetchSummaryMetrics,
  fetchTimeSeries,
  fetchVisitingPassing,
  SummaryMetricsResponse,
} from "../api/client";
import { useAuth } from "../auth-context";

const intervalLabels: Record<AggregationInterval, string> = {
  daily: "Daily",
  weekly: "Weekly",
  monthly: "Monthly",
  dayOfWeek: "Day of week",
};

const numberFormatter = new Intl.NumberFormat("en-GB", {
  maximumFractionDigits: 1,
});

const compactFormatter = new Intl.NumberFormat("en-GB", {
  notation: "compact",
  maximumFractionDigits: 1,
});

interface FilterFormState {
  dataset_id: string;
  interval: AggregationInterval;
  start_date: string;
  end_date: string;
  event_name: string;
  event_status: EventStatusFilter;
}

const defaultFormState: FilterFormState = {
  dataset_id: "",
  interval: "daily",
  start_date: "",
  end_date: "",
  event_name: "",
  event_status: "all",
};

function toAnalyticsFilters(state: FilterFormState): AnalyticsFilters {
  return {
    dataset_id: state.dataset_id || undefined,
    interval: state.interval,
    start_date: state.start_date || undefined,
    end_date: state.end_date || undefined,
    event_name: state.event_name.trim() || undefined,
    event_status: state.event_status === "all" ? undefined : state.event_status === "true",
  };
}

function formatNumber(value: number | null | undefined): string {
  if (value === null || value === undefined) {
    return "No data";
  }
  return numberFormatter.format(value);
}

function formatCompact(value: number | null | undefined): string {
  if (value === null || value === undefined) {
    return "No data";
  }
  return compactFormatter.format(value);
}

function PageShell({ children }: { children: ReactNode }) {
  return (
    <section className="mx-auto flex w-full max-w-7xl flex-1 flex-col gap-6 px-4 py-6 sm:px-6 lg:px-8">
      {children}
    </section>
  );
}

function useCanViewEventAnalytics(): boolean {
  const { user } = useAuth();
  return user?.role === "analyst" || user?.role === "administrator";
}

export function Dashboard() {
  const [formState, setFormState] = useState<FilterFormState>(defaultFormState);
  const [appliedState, setAppliedState] = useState<FilterFormState>(defaultFormState);
  const filters = useMemo(() => toAnalyticsFilters(appliedState), [appliedState]);
  const canViewEventAnalytics = useCanViewEventAnalytics();

  const datasetsQuery = useQuery({
    queryKey: ["datasets"],
    queryFn: fetchDatasets,
    retry: false,
  });
  const summaryQuery = useQuery({
    queryKey: ["analytics", "summary", filters],
    queryFn: () => fetchSummaryMetrics(filters),
    retry: false,
  });
  const timeSeriesQuery = useQuery({
    queryKey: ["analytics", "time-series", filters],
    queryFn: () => fetchTimeSeries(filters),
    retry: false,
  });
  const visitingPassingQuery = useQuery({
    queryKey: ["analytics", "visiting-passing", filters],
    queryFn: () => fetchVisitingPassing(filters),
    retry: false,
  });
  const dayOfWeekQuery = useQuery({
    queryKey: ["analytics", "day-of-week", filters],
    queryFn: () => fetchDayOfWeek(filters),
    retry: false,
  });
  const highestQuery = useQuery({
    queryKey: ["analytics", "highest-lowest", filters],
    queryFn: () => fetchHighestLowestPeriods(filters),
    retry: false,
  });
  const eventComparisonQuery = useQuery({
    enabled: canViewEventAnalytics,
    queryKey: ["analytics", "event-comparison", filters],
    queryFn: () => fetchEventNameComparison(filters),
    retry: false,
  });
  const eventVsNonEventQuery = useQuery({
    enabled: canViewEventAnalytics,
    queryKey: ["analytics", "event-vs-non-event", filters],
    queryFn: () => fetchEventVsNonEvent(filters),
    retry: false,
  });

  const isLoading =
    summaryQuery.isLoading ||
    timeSeriesQuery.isLoading ||
    visitingPassingQuery.isLoading ||
    dayOfWeekQuery.isLoading ||
    highestQuery.isLoading ||
    (canViewEventAnalytics && (eventComparisonQuery.isLoading || eventVsNonEventQuery.isLoading));

  const hasError =
    datasetsQuery.isError ||
    summaryQuery.isError ||
    timeSeriesQuery.isError ||
    visitingPassingQuery.isError ||
    dayOfWeekQuery.isError ||
    highestQuery.isError ||
    (canViewEventAnalytics && (eventComparisonQuery.isError || eventVsNonEventQuery.isError));

  function handleApply(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setAppliedState(formState);
  }

  function handleClear() {
    setFormState(defaultFormState);
    setAppliedState(defaultFormState);
  }

  return (
    <PageShell>
      <DashboardHeader interval={filters.interval} />
      <FilterPanel
        datasets={datasetsQuery.data?.items ?? []}
        formState={formState}
        isLoadingDatasets={datasetsQuery.isLoading}
        onApply={handleApply}
        onChange={setFormState}
        onClear={handleClear}
      />
      <AppliedFilters filters={filters} datasets={datasetsQuery.data?.items ?? []} />

      {isLoading ? <LoadingState /> : null}
      {hasError ? <ErrorState /> : null}

      {!isLoading && !hasError && summaryQuery.data ? (
        <>
          <SummaryCards highestPeriod={highestQuery.data?.highest[0]} summary={summaryQuery.data} />
          <section className="grid gap-5 xl:grid-cols-2" aria-label="Dashboard charts">
            <ChartFrame
              description="Line chart of total footfall by period. The vertical axis starts at zero."
              title="Footfall over time"
              tooltip="Shows total footfall for each returned period using the selected interval only."
            >
              <NoDataGuard itemCount={timeSeriesQuery.data?.items.length ?? 0}>
                <ResponsiveContainer height="100%" width="100%">
                  <LineChart
                    data={timeSeriesQuery.data?.items ?? []}
                    margin={{ bottom: 12, left: 8, right: 18, top: 18 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="period" minTickGap={18} tickMargin={10} />
                    <YAxis
                      allowDataOverflow={false}
                      domain={[0, "auto"]}
                      tickFormatter={formatCompact}
                      width={58}
                    />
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
            </ChartFrame>

            <ChartFrame
              description="Grouped bars comparing total visiting and total passing-through counts by period."
              title="Visiting versus passing through"
              tooltip="Component totals are shown separately so they are not confused with total footfall."
            >
              <NoDataGuard itemCount={visitingPassingQuery.data?.items.length ?? 0}>
                <ResponsiveContainer height="100%" width="100%">
                  <BarChart
                    data={visitingPassingQuery.data?.items ?? []}
                    margin={{ bottom: 12, left: 8, right: 18, top: 18 }}
                  >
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
            </ChartFrame>

            <ChartFrame
              description="Bar chart of total footfall grouped by weekday labels or derived weekdays."
              title="Day-of-week comparison"
              tooltip="Uses the selected interval. Day-of-week source rows remain separate when that interval is selected."
            >
              <NoDataGuard itemCount={dayOfWeekQuery.data?.items.length ?? 0}>
                <ResponsiveContainer height="100%" width="100%">
                  <BarChart
                    data={dayOfWeekQuery.data?.items ?? []}
                    margin={{ bottom: 12, left: 8, right: 18, top: 18 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="day" tickMargin={10} />
                    <YAxis domain={[0, "auto"]} tickFormatter={formatCompact} width={58} />
                    <Tooltip formatter={(value) => formatNumber(Number(value))} />
                    <Legend />
                    <Bar dataKey="total_footfall" fill="#0369a1" name="Total footfall" />
                  </BarChart>
                </ResponsiveContainer>
              </NoDataGuard>
            </ChartFrame>

            <ChartFrame
              description="Bar chart comparing mean and median footfall for event records and non-event baseline records."
              footer={
                canViewEventAnalytics && eventVsNonEventQuery.data ? (
                  <p className="text-sm text-slate-600">
                    Records: event {eventVsNonEventQuery.data.event.record_count}, non-event{" "}
                    {eventVsNonEventQuery.data.baseline.record_count}.{" "}
                    {eventVsNonEventQuery.data.methodological_warning}
                  </p>
                ) : null
              }
              title="Event versus non-event comparison"
              tooltip="Descriptive comparison only. Differences are not evidence that an event caused a change."
            >
              {canViewEventAnalytics ? (
                <NoDataGuard
                  itemCount={
                    (eventVsNonEventQuery.data?.event.record_count ?? 0) +
                    (eventVsNonEventQuery.data?.baseline.record_count ?? 0)
                  }
                >
                  <ResponsiveContainer height="100%" width="100%">
                    <BarChart
                      data={[
                        {
                          group: "Event",
                          mean: eventVsNonEventQuery.data?.event.mean ?? 0,
                          median: eventVsNonEventQuery.data?.event.median ?? 0,
                        },
                        {
                          group: "Non-event",
                          mean: eventVsNonEventQuery.data?.baseline.mean ?? 0,
                          median: eventVsNonEventQuery.data?.baseline.median ?? 0,
                        },
                      ]}
                      margin={{ bottom: 12, left: 8, right: 18, top: 18 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="group" tickMargin={10} />
                      <YAxis domain={[0, "auto"]} tickFormatter={formatCompact} width={58} />
                      <Tooltip formatter={(value) => formatNumber(Number(value))} />
                      <Legend />
                      <Bar dataKey="mean" fill="#0f766e" name="Mean footfall" />
                      <Bar dataKey="median" fill="#9333ea" name="Median footfall" />
                    </BarChart>
                  </ResponsiveContainer>
                </NoDataGuard>
              ) : (
                <PermissionNotice />
              )}
            </ChartFrame>

            <ChartFrame
              description="Bar chart of total footfall grouped by event name when event-name data is available."
              title="Breakdown by event name"
              tooltip="Blank event names are shown as no event name and are not treated as corrupted records."
            >
              {canViewEventAnalytics ? (
                <NoDataGuard itemCount={eventComparisonQuery.data?.items.length ?? 0}>
                  <ResponsiveContainer height="100%" width="100%">
                    <BarChart
                      data={(eventComparisonQuery.data?.items ?? []).slice(0, 8).map((item) => ({
                        event_name: item.event_name ?? "No event name",
                        total_footfall: item.total_footfall,
                        record_count: item.record_count,
                      }))}
                      margin={{ bottom: 12, left: 8, right: 18, top: 18 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="event_name" minTickGap={14} tickMargin={10} />
                      <YAxis domain={[0, "auto"]} tickFormatter={formatCompact} width={58} />
                      <Tooltip formatter={(value) => formatNumber(Number(value))} />
                      <Legend />
                      <Bar dataKey="total_footfall" fill="#7c3aed" name="Total footfall" />
                    </BarChart>
                  </ResponsiveContainer>
                </NoDataGuard>
              ) : (
                <PermissionNotice />
              )}
            </ChartFrame>
          </section>
        </>
      ) : null}
    </PageShell>
  );
}

function DashboardHeader({ interval }: { interval: AggregationInterval }) {
  return (
    <div className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
      <div>
        <p className="text-sm font-semibold uppercase text-teal-700">
          Bradford city-centre monitoring
        </p>
        <h1 className="mt-2 text-3xl font-semibold text-slate-950">Dashboard</h1>
        <p className="mt-2 max-w-3xl text-sm text-slate-600">
          Analytical summaries use one selected aggregation interval at a time.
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
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-6">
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
          Event status
          <select
            className="rounded-md border border-slate-300 bg-white px-3 py-2 text-slate-950 outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-700"
            onChange={(event) =>
              onChange({
                ...formState,
                event_status: event.target.value as EventStatusFilter,
              })
            }
            value={formState.event_status}
          >
            <option value="all">All statuses</option>
            <option value="true">Event records</option>
            <option value="false">Non-event records</option>
          </select>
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
          Clear filters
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
  filters: AnalyticsFilters;
}) {
  const dataset = datasets.find((item) => item.id === filters.dataset_id);
  const chips = [
    `Interval: ${intervalLabels[filters.interval]}`,
    `Dataset: ${dataset?.source_filename ?? "All imported datasets"}`,
    `Start: ${filters.start_date ?? "Any"}`,
    `End: ${filters.end_date ?? "Any"}`,
    `Event name: ${filters.event_name ?? "Any"}`,
    `Event status: ${
      filters.event_status === undefined
        ? "Any"
        : filters.event_status
          ? "Event records"
          : "Non-event records"
    }`,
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

function SummaryCards({
  highestPeriod,
  summary,
}: {
  highestPeriod:
    | {
        period: string;
        total_footfall: number;
      }
    | undefined;
  summary: SummaryMetricsResponse;
}) {
  const cards = [
    ["Total footfall", formatNumber(summary.total_footfall.total), "people counted"],
    ["Mean footfall", formatNumber(summary.total_footfall.mean), "per observation"],
    ["Median footfall", formatNumber(summary.total_footfall.median), "per observation"],
    ["Total visiting", formatNumber(summary.total_visiting.total), "visiting component"],
    [
      "Total passing through",
      formatNumber(summary.total_passing_through.total),
      "passing-through component",
    ],
    ["Observations", formatNumber(summary.meta.record_count), "records in scope"],
    ["Event records", formatNumber(summary.event_record_count), "flagged as event records"],
    [
      "Highest-footfall period",
      highestPeriod
        ? `${highestPeriod.period} (${formatNumber(highestPeriod.total_footfall)})`
        : "No data",
      "period total",
    ],
  ];

  return (
    <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4" aria-label="Summary cards">
      {cards.map(([label, value, detail]) => (
        <div className="rounded-lg border border-slate-200 bg-white p-5 shadow-sm" key={label}>
          <p className="text-sm font-medium text-slate-600">{label}</p>
          <p className="mt-2 break-words text-2xl font-semibold text-slate-950">{value}</p>
          <p className="mt-2 text-sm text-slate-600">{detail}</p>
        </div>
      ))}
    </section>
  );
}

function ChartFrame({
  children,
  description,
  footer,
  title,
  tooltip,
}: {
  children: ReactNode;
  description: string;
  footer?: ReactNode;
  title: string;
  tooltip: string;
}) {
  const descriptionId = `${title.toLowerCase().replace(/[^a-z0-9]+/g, "-")}-description`;
  const titleId = `${descriptionId}-title`;

  return (
    <figure
      aria-describedby={descriptionId}
      aria-labelledby={titleId}
      className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm"
    >
      <div className="mb-3 flex items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-950" id={titleId}>
            {title}
          </h2>
          <p className="mt-1 text-sm text-slate-600" id={descriptionId}>
            {description}
          </p>
        </div>
        <span
          aria-label={`Methodology note: ${tooltip}`}
          className="shrink-0 rounded-md border border-slate-300 px-2 py-1 text-xs font-semibold text-slate-700"
          title={tooltip}
        >
          Method
        </span>
      </div>
      <div className="h-72 min-h-72 w-full" data-testid="responsive-chart-container">
        {children}
      </div>
      {footer ? <div className="mt-3">{footer}</div> : null}
    </figure>
  );
}

function NoDataGuard({ children, itemCount }: { children: ReactNode; itemCount: number }) {
  if (itemCount === 0) {
    return (
      <div className="flex h-full items-center justify-center rounded-md border border-dashed border-slate-300 bg-slate-50 p-4 text-center text-sm text-slate-600">
        No data matches the selected filters.
      </div>
    );
  }
  return <>{children}</>;
}

function PermissionNotice() {
  return (
    <div className="flex h-full items-center justify-center rounded-md border border-amber-300 bg-amber-50 p-4 text-center text-sm text-amber-950">
      Event comparison charts require an Analyst or Administrator account.
    </div>
  );
}

function LoadingState() {
  return (
    <div
      className="rounded-lg border border-slate-200 bg-white p-5 text-sm text-slate-700 shadow-sm"
      role="status"
    >
      Loading dashboard analytics
    </div>
  );
}

function ErrorState() {
  return (
    <div className="rounded-lg border border-red-300 bg-red-50 p-5 text-red-950" role="alert">
      Dashboard analytics could not be loaded. Check the API service and try again.
    </div>
  );
}
