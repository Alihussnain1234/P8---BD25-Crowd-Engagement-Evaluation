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
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import {
  AggregationInterval,
  AnalyticsFilters,
  DatasetRead,
  EventVsNonEventResponse,
  fetchDatasets,
  fetchEventNameComparison,
  fetchEventVsNonEvent,
  fetchFootfallRecords,
  fetchTimeSeries,
  FootfallRecordExplorerItem,
  RecordExplorerFilters,
  TimeSeriesPoint,
} from "../api/client";
import { compareMeanDirection } from "./calculations";

const intervalLabels: Record<AggregationInterval, string> = {
  daily: "Daily",
  weekly: "Weekly",
  monthly: "Monthly",
  dayOfWeek: "Day of week",
};

const baselineMethods = [
  {
    id: "same_interval_non_event",
    label: "Same interval non-event baseline",
    description:
      "Compares selected event records with non-event records from the same interval, dataset and date window.",
  },
];

interface EventFormState {
  dataset_id: string;
  interval: AggregationInterval;
  event_name: string;
  start_date: string;
  end_date: string;
  baseline_method: string;
}

const defaultFormState: EventFormState = {
  dataset_id: "",
  interval: "daily",
  event_name: "",
  start_date: "",
  end_date: "",
  baseline_method: baselineMethods[0].id,
};

const numberFormatter = new Intl.NumberFormat("en-GB", {
  maximumFractionDigits: 1,
});

const percentFormatter = new Intl.NumberFormat("en-GB", {
  maximumFractionDigits: 1,
  signDisplay: "exceptZero",
});

export function EventAnalysis() {
  const [formState, setFormState] = useState<EventFormState>(defaultFormState);
  const [appliedState, setAppliedState] = useState<EventFormState | null>(null);
  const [formError, setFormError] = useState<string | null>(null);

  const optionFilters = useMemo<AnalyticsFilters>(
    () => ({
      dataset_id: formState.dataset_id || undefined,
      interval: formState.interval,
      start_date: formState.start_date || undefined,
      end_date: formState.end_date || undefined,
    }),
    [formState.dataset_id, formState.end_date, formState.interval, formState.start_date],
  );
  const appliedFilters = useMemo(
    () => (appliedState ? toAnalyticsFilters(appliedState) : null),
    [appliedState],
  );

  const datasetsQuery = useQuery({
    queryKey: ["datasets"],
    queryFn: fetchDatasets,
    retry: false,
  });
  const eventOptionsQuery = useQuery({
    queryKey: ["analytics", "event-options", optionFilters],
    queryFn: () => fetchEventNameComparison(optionFilters),
    retry: false,
  });
  const comparisonQuery = useQuery({
    enabled: Boolean(appliedFilters),
    queryKey: ["analytics", "event-impact", appliedFilters],
    queryFn: () => fetchEventVsNonEvent(appliedFilters as AnalyticsFilters),
    retry: false,
  });
  const eventTimeSeriesQuery = useQuery({
    enabled: Boolean(appliedFilters),
    queryKey: ["analytics", "event-impact", "event-time-series", appliedFilters],
    queryFn: () => fetchTimeSeries({ ...(appliedFilters as AnalyticsFilters), event_status: true }),
    retry: false,
  });
  const baselineTimeSeriesQuery = useQuery({
    enabled: Boolean(appliedFilters),
    queryKey: ["analytics", "event-impact", "baseline-time-series", appliedFilters],
    queryFn: () =>
      fetchTimeSeries({
        ...(appliedFilters as AnalyticsFilters),
        event_name: undefined,
        event_status: false,
      }),
    retry: false,
  });
  const eventRecordsQuery = useQuery({
    enabled: Boolean(appliedState),
    queryKey: ["records", "event-impact", "event-records", appliedState],
    queryFn: () => fetchFootfallRecords(toRecordFilters(appliedState as EventFormState, true)),
    retry: false,
  });
  const baselineRecordsQuery = useQuery({
    enabled: Boolean(appliedState),
    queryKey: ["records", "event-impact", "baseline-records", appliedState],
    queryFn: () => fetchFootfallRecords(toRecordFilters(appliedState as EventFormState, false)),
    retry: false,
  });

  const eventOptions = useMemo(
    () =>
      (eventOptionsQuery.data?.items ?? [])
        .filter((item) => item.event_name && item.record_count > 0)
        .map((item) => item.event_name as string),
    [eventOptionsQuery.data?.items],
  );
  const comparison = comparisonQuery.data;
  const eventRecords = eventRecordsQuery.data?.items ?? [];
  const baselineRecords = baselineRecordsQuery.data?.items ?? [];
  const contextSeries = mergeTimeSeries(
    eventTimeSeriesQuery.data?.items ?? [],
    baselineTimeSeriesQuery.data?.items ?? [],
  );
  const outlierMessage = describeOutliers([...eventRecords, ...baselineRecords]);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!formState.event_name.trim()) {
      setFormError("Select an event before running the comparison.");
      return;
    }
    setFormError(null);
    setAppliedState({
      ...formState,
      event_name: formState.event_name.trim(),
    });
  }

  return (
    <section className="mx-auto flex w-full max-w-7xl flex-1 flex-col gap-6 px-4 py-6 sm:px-6 lg:px-8">
      <EventHeader interval={appliedState?.interval ?? formState.interval} />
      <EventFilterPanel
        datasets={datasetsQuery.data?.items ?? []}
        eventOptions={eventOptions}
        formError={formError}
        formState={formState}
        isLoadingDatasets={datasetsQuery.isLoading}
        isLoadingEvents={eventOptionsQuery.isLoading}
        onChange={setFormState}
        onSubmit={handleSubmit}
      />

      {!appliedState ? (
        <StatusPanel>
          Select a dataset if required, choose one interval and event, then run the comparison.
        </StatusPanel>
      ) : null}

      {comparisonQuery.isLoading ? <StatusPanel>Running event comparison</StatusPanel> : null}
      {comparisonQuery.isError ? (
        <AlertTone tone="error">Event comparison could not be loaded from the API.</AlertTone>
      ) : null}

      {comparison ? (
        <>
          <AppliedMethod
            state={appliedState as EventFormState}
            datasets={datasetsQuery.data?.items ?? []}
          />
          <WarningPanel
            comparison={comparison}
            outlierMessage={outlierMessage}
            selectedEvent={appliedState?.event_name ?? ""}
          />
          <Interpretation comparison={comparison} selectedEvent={appliedState?.event_name ?? ""} />
          <StatsGrid comparison={comparison} />

          <section className="grid gap-5 xl:grid-cols-2" aria-label="Event analysis charts">
            <ChartFrame
              description="Mean and median footfall for the selected event records and the chosen non-event baseline."
              title="Event versus baseline summary"
            >
              <NoDataGuard
                itemCount={comparison.event.record_count + comparison.baseline.record_count}
              >
                <ResponsiveContainer height="100%" width="100%">
                  <BarChart
                    data={comparisonBars(comparison)}
                    margin={{ bottom: 12, left: 8, right: 18, top: 18 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="group" tickMargin={10} />
                    <YAxis domain={[0, "auto"]} tickFormatter={formatCompact} width={58} />
                    <Tooltip formatter={(value) => formatNumber(Number(value))} />
                    <Legend />
                    <Bar dataKey="mean" fill="#0f766e" name="Mean footfall" />
                    <Bar dataKey="median" fill="#7c3aed" name="Median footfall" />
                  </BarChart>
                </ResponsiveContainer>
              </NoDataGuard>
            </ChartFrame>

            <ChartFrame
              description="Differences are event means minus baseline means for footfall and movement components."
              title="Comparison differences"
            >
              <NoDataGuard
                itemCount={differenceBars(comparison).filter((item) => item.value !== null).length}
              >
                <ResponsiveContainer height="100%" width="100%">
                  <BarChart
                    data={differenceBars(comparison)}
                    margin={{ bottom: 12, left: 8, right: 18, top: 18 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="metric" tickMargin={10} />
                    <YAxis tickFormatter={formatCompact} width={58} />
                    <Tooltip formatter={(value) => formatNumber(Number(value))} />
                    <Legend />
                    <Bar dataKey="value" fill="#0369a1" name="Difference" />
                  </BarChart>
                </ResponsiveContainer>
              </NoDataGuard>
            </ChartFrame>

            <ChartFrame
              description="Time-series totals for selected event records and baseline records in the same date window."
              title="Time-series context"
            >
              <NoDataGuard itemCount={contextSeries.length}>
                <ResponsiveContainer height="100%" width="100%">
                  <LineChart
                    data={contextSeries}
                    margin={{ bottom: 12, left: 8, right: 18, top: 18 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="period" minTickGap={18} tickMargin={10} />
                    <YAxis domain={[0, "auto"]} tickFormatter={formatCompact} width={58} />
                    <Tooltip formatter={(value) => formatNumber(Number(value))} />
                    <Legend />
                    <Line
                      dataKey="event_total"
                      name="Event total"
                      stroke="#0f766e"
                      strokeWidth={2.5}
                      type="monotone"
                    />
                    <Line
                      dataKey="baseline_total"
                      name="Baseline total"
                      stroke="#475569"
                      strokeWidth={2.5}
                      type="monotone"
                    />
                  </LineChart>
                </ResponsiveContainer>
              </NoDataGuard>
            </ChartFrame>

            <ChartFrame
              description="Each point is one record from the event group or baseline group returned for the comparison sample."
              title="Distribution comparison"
            >
              <NoDataGuard itemCount={distributionPoints(eventRecords, baselineRecords).length}>
                <ResponsiveContainer height="100%" width="100%">
                  <ScatterChart margin={{ bottom: 12, left: 8, right: 18, top: 18 }}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="group" name="Group" type="category" />
                    <YAxis
                      dataKey="total_footfall"
                      domain={[0, "auto"]}
                      name="Total footfall"
                      tickFormatter={formatCompact}
                      width={58}
                    />
                    <Tooltip
                      cursor={{ strokeDasharray: "3 3" }}
                      formatter={(value) => formatNumber(Number(value))}
                    />
                    <Legend />
                    <Scatter
                      data={distributionPoints(eventRecords, baselineRecords)}
                      fill="#0f766e"
                      name="Record footfall"
                    />
                  </ScatterChart>
                </ResponsiveContainer>
              </NoDataGuard>
            </ChartFrame>
          </section>

          <RecordsUsedTable
            baselineCount={
              baselineRecordsQuery.data?.total_items ?? comparison.baseline.record_count
            }
            baselineRecords={baselineRecords}
            eventCount={eventRecordsQuery.data?.total_items ?? comparison.event.record_count}
            eventRecords={eventRecords}
            isLoading={eventRecordsQuery.isLoading || baselineRecordsQuery.isLoading}
          />
        </>
      ) : null}
    </section>
  );
}

function EventHeader({ interval }: { interval: AggregationInterval }) {
  return (
    <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
      <div>
        <p className="text-sm font-semibold uppercase text-teal-700">Descriptive comparison</p>
        <h1 className="mt-2 text-3xl font-semibold text-slate-950">Event Analysis</h1>
        <p className="mt-2 max-w-3xl text-sm text-slate-600">
          Compare selected event records against a documented baseline without implying causation.
        </p>
      </div>
      <div className="rounded-lg border border-teal-700 bg-white px-4 py-3 text-sm shadow-sm">
        <span className="block font-medium text-slate-600">Selected interval</span>
        <strong className="text-xl text-teal-800">{intervalLabels[interval]}</strong>
      </div>
    </div>
  );
}

function EventFilterPanel({
  datasets,
  eventOptions,
  formError,
  formState,
  isLoadingDatasets,
  isLoadingEvents,
  onChange,
  onSubmit,
}: {
  datasets: DatasetRead[];
  eventOptions: string[];
  formError: string | null;
  formState: EventFormState;
  isLoadingDatasets: boolean;
  isLoadingEvents: boolean;
  onChange: (state: EventFormState) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
}) {
  return (
    <form className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm" onSubmit={onSubmit}>
      {formError ? (
        <div
          className="mb-4 rounded-lg border border-red-300 bg-red-50 p-3 text-sm text-red-950"
          role="alert"
        >
          {formError}
        </div>
      ) : null}
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        <label className="flex flex-col gap-2 text-sm font-medium text-slate-800">
          Dataset
          <select
            className="rounded-md border border-slate-300 bg-white px-3 py-2 text-slate-950 outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-700"
            disabled={isLoadingDatasets}
            onChange={(event) =>
              onChange({ ...formState, dataset_id: event.target.value, event_name: "" })
            }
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
                event_name: "",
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
          Event
          <select
            className="rounded-md border border-slate-300 bg-white px-3 py-2 text-slate-950 outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-700"
            disabled={isLoadingEvents}
            onChange={(event) => onChange({ ...formState, event_name: event.target.value })}
            value={formState.event_name}
          >
            <option value="">Select event</option>
            {eventOptions.map((eventName) => (
              <option key={eventName} value={eventName}>
                {eventName}
              </option>
            ))}
          </select>
        </label>

        <label className="flex flex-col gap-2 text-sm font-medium text-slate-800">
          Start date
          <input
            className="rounded-md border border-slate-300 px-3 py-2 text-slate-950 outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-700"
            onChange={(event) =>
              onChange({ ...formState, start_date: event.target.value, event_name: "" })
            }
            type="date"
            value={formState.start_date}
          />
        </label>

        <label className="flex flex-col gap-2 text-sm font-medium text-slate-800">
          End date
          <input
            className="rounded-md border border-slate-300 px-3 py-2 text-slate-950 outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-700"
            onChange={(event) =>
              onChange({ ...formState, end_date: event.target.value, event_name: "" })
            }
            type="date"
            value={formState.end_date}
          />
        </label>

        <label className="flex flex-col gap-2 text-sm font-medium text-slate-800">
          Baseline method
          <select
            className="rounded-md border border-slate-300 bg-white px-3 py-2 text-slate-950 outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-700"
            onChange={(event) => onChange({ ...formState, baseline_method: event.target.value })}
            value={formState.baseline_method}
          >
            {baselineMethods.map((method) => (
              <option key={method.id} value={method.id}>
                {method.label}
              </option>
            ))}
          </select>
        </label>
      </div>
      <p className="mt-3 text-sm text-slate-600">{baselineMethods[0].description}</p>
      <div className="mt-4">
        <button
          className="rounded-md bg-teal-700 px-4 py-2 text-sm font-semibold text-white outline-none hover:bg-teal-800 focus:ring-2 focus:ring-teal-700 focus:ring-offset-2"
          type="submit"
        >
          Run comparison
        </button>
      </div>
    </form>
  );
}

function AppliedMethod({ datasets, state }: { datasets: DatasetRead[]; state: EventFormState }) {
  const dataset = datasets.find((item) => item.id === state.dataset_id);
  const chips = [
    `Dataset: ${dataset?.source_filename ?? "All imported datasets"}`,
    `Interval: ${intervalLabels[state.interval]}`,
    `Event: ${state.event_name}`,
    `Start: ${state.start_date || "Any"}`,
    `End: ${state.end_date || "Any"}`,
    `Baseline: ${baselineMethods[0].label}`,
  ];
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
      <h2 className="text-sm font-semibold text-slate-950">Comparison setup</h2>
      <ul className="mt-3 flex flex-wrap gap-2" aria-label="Comparison setup">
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

function WarningPanel({
  comparison,
  outlierMessage,
  selectedEvent,
}: {
  comparison: EventVsNonEventResponse;
  outlierMessage: string;
  selectedEvent: string;
}) {
  const messages = [
    comparison.methodological_warning,
    ...comparison.meta.warnings,
    comparison.event.record_count === 0
      ? `No valid event records were found for ${selectedEvent}.`
      : null,
    comparison.baseline.record_count === 0
      ? "No valid baseline records were found for the chosen period."
      : null,
    comparison.baseline.mean === 0
      ? "The baseline mean is zero, so the percentage difference is not calculated."
      : null,
    comparison.event.record_count > 1
      ? `The selected event appears in ${comparison.event.record_count} records; the result aggregates multiple occurrences.`
      : null,
    outlierMessage,
  ].filter(Boolean);
  return (
    <div
      className="rounded-lg border border-amber-300 bg-amber-50 p-4 text-sm text-amber-950"
      role="note"
    >
      <h2 className="font-semibold">Methodological warnings</h2>
      <ul className="mt-2 list-disc space-y-1 pl-5">
        {messages.map((message) => (
          <li key={message}>{message}</li>
        ))}
      </ul>
    </div>
  );
}

function Interpretation({
  comparison,
  selectedEvent,
}: {
  comparison: EventVsNonEventResponse;
  selectedEvent: string;
}) {
  let text = "No valid comparison data is available for the selected event and baseline.";
  const direction = compareMeanDirection(comparison.event, comparison.baseline);
  if (direction !== "unavailable") {
    if (direction === "higher") {
      text = `The selected ${selectedEvent} records had a higher average footfall than the chosen baseline during this period.`;
    } else if (direction === "lower") {
      text = `The selected ${selectedEvent} records had a lower average footfall than the chosen baseline during this period.`;
    } else {
      text = `The selected ${selectedEvent} records had the same average footfall as the chosen baseline during this period.`;
    }
  }
  return (
    <div className="rounded-lg border border-teal-300 bg-teal-50 p-4 text-teal-950">
      <h2 className="text-sm font-semibold">Plain-language interpretation</h2>
      <p className="mt-2 text-sm">{text}</p>
    </div>
  );
}

function StatsGrid({ comparison }: { comparison: EventVsNonEventResponse }) {
  const cards = [
    ["Event records", formatNumber(comparison.event.record_count), "selected event sample size"],
    ["Baseline records", formatNumber(comparison.baseline.record_count), "non-event sample size"],
    ["Event mean", formatNullable(comparison.event.mean), "mean total footfall"],
    ["Baseline mean", formatNullable(comparison.baseline.mean), "mean total footfall"],
    ["Event median", formatNullable(comparison.event.median), "median total footfall"],
    ["Baseline median", formatNullable(comparison.baseline.median), "median total footfall"],
    [
      "Absolute difference",
      formatSigned(comparison.absolute_difference),
      "event mean minus baseline mean",
    ],
    [
      "Percentage difference",
      formatPercent(comparison.percentage_difference),
      "relative to baseline mean",
    ],
    [
      "Visiting difference",
      formatSigned(comparison.visiting_mean_difference),
      "mean visiting difference",
    ],
    [
      "Passing-through difference",
      formatSigned(comparison.passing_through_mean_difference),
      "mean passing-through difference",
    ],
  ];
  return (
    <section
      className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5"
      aria-label="Event comparison statistics"
    >
      {cards.map(([label, value, detail]) => (
        <div className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm" key={label}>
          <p className="text-sm font-medium text-slate-600">{label}</p>
          <p className="mt-2 break-words text-2xl font-semibold text-slate-950">{value}</p>
          <p className="mt-2 text-sm text-slate-600">{detail}</p>
        </div>
      ))}
    </section>
  );
}

function RecordsUsedTable({
  baselineCount,
  baselineRecords,
  eventCount,
  eventRecords,
  isLoading,
}: {
  baselineCount: number;
  baselineRecords: FootfallRecordExplorerItem[];
  eventCount: number;
  eventRecords: FootfallRecordExplorerItem[];
  isLoading: boolean;
}) {
  const rows = [
    ...eventRecords.map((record) => ({ group: "Event", record })),
    ...baselineRecords.map((record) => ({ group: "Baseline", record })),
  ];
  return (
    <section className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
      <div className="flex flex-col gap-1 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h2 className="text-lg font-semibold text-slate-950">Records used in comparison</h2>
          <p className="mt-1 text-sm text-slate-600">
            Showing sample rows from {formatNumber(eventCount)} event records and{" "}
            {formatNumber(baselineCount)} baseline records.
          </p>
        </div>
      </div>
      {isLoading ? <StatusPanel>Loading comparison records</StatusPanel> : null}
      {!isLoading && rows.length === 0 ? (
        <StatusPanel>No valid comparison data is available.</StatusPanel>
      ) : null}
      {!isLoading && rows.length ? (
        <div className="mt-4 overflow-x-auto">
          <table className="min-w-[940px] w-full border-collapse text-left text-sm">
            <caption className="sr-only">Records included in the event comparison sample</caption>
            <thead className="bg-slate-100 text-slate-800">
              <tr>
                <th className="px-3 py-3 font-semibold" scope="col">
                  Group
                </th>
                <th className="px-3 py-3 font-semibold" scope="col">
                  Date or category
                </th>
                <th className="px-3 py-3 font-semibold" scope="col">
                  Event name
                </th>
                <th className="px-3 py-3 font-semibold" scope="col">
                  Total footfall
                </th>
                <th className="px-3 py-3 font-semibold" scope="col">
                  Total visiting
                </th>
                <th className="px-3 py-3 font-semibold" scope="col">
                  Total passing through
                </th>
                <th className="px-3 py-3 font-semibold" scope="col">
                  Validation status
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {rows.map(({ group, record }) => (
                <tr key={`${group}-${record.id}`}>
                  <td className="px-3 py-3 font-medium">{group}</td>
                  <td className="px-3 py-3">
                    {record.parsed_date ?? record.date_label ?? record.source_date_value}
                  </td>
                  <td className="px-3 py-3">
                    {record.event_name_normalised ?? "No event name recorded"}
                  </td>
                  <td className="px-3 py-3 tabular-nums">{formatNumber(record.total_footfall)}</td>
                  <td className="px-3 py-3 tabular-nums">{formatNumber(record.total_visiting)}</td>
                  <td className="px-3 py-3 tabular-nums">
                    {formatNumber(record.total_passing_through)}
                  </td>
                  <td className="px-3 py-3">{record.validation_status.replace(/_/g, " ")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </section>
  );
}

function ChartFrame({
  children,
  description,
  title,
}: {
  children: ReactNode;
  description: string;
  title: string;
}) {
  const descriptionId = `${title.toLowerCase().replace(/[^a-z0-9]+/g, "-")}-description`;
  const titleId = `${descriptionId}-title`;
  return (
    <figure
      aria-describedby={descriptionId}
      aria-labelledby={titleId}
      className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm"
    >
      <h2 className="text-lg font-semibold text-slate-950" id={titleId}>
        {title}
      </h2>
      <p className="mt-1 text-sm text-slate-600" id={descriptionId}>
        {description}
      </p>
      <div className="mt-3 h-72 min-h-72 w-full" data-testid="event-chart-container">
        {children}
      </div>
    </figure>
  );
}

function NoDataGuard({ children, itemCount }: { children: ReactNode; itemCount: number }) {
  if (itemCount === 0) {
    return (
      <div className="flex h-full items-center justify-center rounded-md border border-dashed border-slate-300 bg-slate-50 p-4 text-center text-sm text-slate-600">
        No valid comparison data is available for this chart.
      </div>
    );
  }
  return <>{children}</>;
}

function AlertTone({ children, tone }: { children: ReactNode; tone: "error" }) {
  const classes = tone === "error" ? "border-red-300 bg-red-50 text-red-950" : "";
  return (
    <div className={`rounded-lg border p-5 text-sm ${classes}`} role="alert">
      {children}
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

function toAnalyticsFilters(state: EventFormState): AnalyticsFilters {
  return {
    dataset_id: state.dataset_id || undefined,
    interval: state.interval,
    start_date: state.start_date || undefined,
    end_date: state.end_date || undefined,
    event_name: state.event_name,
  };
}

function toRecordFilters(state: EventFormState, isEventGroup: boolean): RecordExplorerFilters {
  return {
    dataset_id: state.dataset_id || undefined,
    interval: state.interval,
    start_date: state.start_date || undefined,
    end_date: state.end_date || undefined,
    event_name: isEventGroup ? state.event_name : undefined,
    event_status: isEventGroup,
    sort_by: "date",
    sort_direction: "asc",
    page: 1,
    page_size: 10,
  };
}

function comparisonBars(comparison: EventVsNonEventResponse) {
  return [
    {
      group: "Event",
      mean: comparison.event.mean ?? 0,
      median: comparison.event.median ?? 0,
    },
    {
      group: "Baseline",
      mean: comparison.baseline.mean ?? 0,
      median: comparison.baseline.median ?? 0,
    },
  ];
}

function differenceBars(comparison: EventVsNonEventResponse) {
  return [
    { metric: "Footfall", value: comparison.absolute_difference },
    { metric: "Visiting", value: comparison.visiting_mean_difference },
    { metric: "Passing through", value: comparison.passing_through_mean_difference },
  ];
}

function mergeTimeSeries(eventPoints: TimeSeriesPoint[], baselinePoints: TimeSeriesPoint[]) {
  const byPeriod = new Map<
    string,
    { period: string; event_total: number | null; baseline_total: number | null }
  >();
  for (const point of eventPoints) {
    byPeriod.set(point.period, {
      period: point.period,
      event_total: point.total_footfall,
      baseline_total: byPeriod.get(point.period)?.baseline_total ?? null,
    });
  }
  for (const point of baselinePoints) {
    byPeriod.set(point.period, {
      period: point.period,
      event_total: byPeriod.get(point.period)?.event_total ?? null,
      baseline_total: point.total_footfall,
    });
  }
  return [...byPeriod.values()].sort((a, b) => a.period.localeCompare(b.period));
}

function distributionPoints(
  eventRecords: FootfallRecordExplorerItem[],
  baselineRecords: FootfallRecordExplorerItem[],
) {
  return [
    ...eventRecords.map((record) => ({ group: "Event", total_footfall: record.total_footfall })),
    ...baselineRecords.map((record) => ({
      group: "Baseline",
      total_footfall: record.total_footfall,
    })),
  ];
}

function describeOutliers(records: FootfallRecordExplorerItem[]): string {
  if (records.length < 4) {
    return "Outlier screening needs at least four displayed comparison records; inspect row values directly for very small samples.";
  }
  const values = records.map((record) => record.total_footfall).sort((a, b) => a - b);
  const lower = values.slice(0, Math.floor(values.length / 2));
  const upper = values.slice(Math.ceil(values.length / 2));
  const q1 = median(lower);
  const q3 = median(upper);
  const iqr = q3 - q1;
  const lowFence = q1 - 1.5 * iqr;
  const highFence = q3 + 1.5 * iqr;
  const outliers = values.filter((value) => value < lowFence || value > highFence);
  if (!outliers.length) {
    return "No obvious outliers were detected in the displayed comparison records using a simple IQR screen.";
  }
  return `${outliers.length} displayed comparison record value appears outside the simple IQR outlier screen.`;
}

function median(values: number[]): number {
  if (!values.length) {
    return 0;
  }
  const mid = Math.floor(values.length / 2);
  return values.length % 2 === 0 ? (values[mid - 1] + values[mid]) / 2 : values[mid];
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
  return `${percentFormatter.format(value)}%`;
}
