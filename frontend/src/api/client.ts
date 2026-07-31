export interface HealthResponse {
  status: string;
  app_name: string;
  version: string;
  environment: string;
  database: string;
}

export type UserRole = "viewer" | "analyst" | "administrator";
export type UserStatus = "active" | "disabled";

export interface AuthUser {
  id: string;
  email: string;
  display_name: string;
  role: UserRole;
  status: UserStatus;
  last_login_at: string | null;
  disabled_at: string | null;
  created_at: string;
  updated_at: string;
  permissions: string[];
}

export interface LoginResponse {
  user: AuthUser;
  expires_at: string;
}

export interface CurrentUserResponse {
  user: AuthUser;
}

export type AggregationInterval = "daily" | "weekly" | "monthly" | "dayOfWeek";
export type EventStatusFilter = "all" | "true" | "false";

export interface DatasetRead {
  id: string;
  source_filename: string;
  stored_filename: string;
  file_sha256: string;
  uploaded_by_user_id: string;
  status: "uploaded" | "validated" | "imported" | "failed" | "deactivated";
  total_rows: number;
  accepted_rows: number;
  warning_rows: number;
  rejected_rows: number;
  validation_started_at: string | null;
  validation_completed_at: string | null;
  imported_at: string | null;
  deactivated_at: string | null;
  deactivated_by_user_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface DatasetListResponse {
  items: DatasetRead[];
}

export interface AnalyticsFilters {
  dataset_id?: string;
  interval: AggregationInterval;
  start_date?: string;
  end_date?: string;
  event_name?: string;
  event_status?: boolean;
}

export type RecordSortField =
  | "date"
  | "interval"
  | "event_name"
  | "event_status"
  | "total_footfall"
  | "average_footfall"
  | "total_visiting"
  | "total_passing_through"
  | "validation_status";

export type SortDirection = "asc" | "desc";
export type DateValueType = "calendar_date" | "category_label";
export type RowValidationStatus = "accepted" | "accepted_with_warnings" | "rejected";
export type ValidationSeverity = "error" | "warning";

export interface ImportIssueRead {
  id: string;
  dataset_id: string;
  footfall_record_id: string | null;
  source_row_number: number | null;
  source_file_line_number: number | null;
  rule_id: string;
  field_name: string | null;
  severity: ValidationSeverity;
  message: string;
  raw_value: string | null;
  may_import_record: boolean;
  created_at: string;
}

export interface FootfallRecordExplorerItem {
  id: string;
  dataset_id: string;
  source_row_number: number;
  source_file_line_number: number;
  area: string;
  aggregation_interval: AggregationInterval;
  source_date_value: string;
  date_value_type: DateValueType;
  parsed_date: string | null;
  date_label: string | null;
  total_footfall: number;
  average_footfall: number;
  total_visiting: number;
  average_visiting: number;
  total_passing_through: number;
  average_passing_through: number;
  event_name_raw: string | null;
  event_name_normalised: string | null;
  event_status_raw: string | null;
  event_took_place: boolean | null;
  validation_status: RowValidationStatus;
  import_issues: ImportIssueRead[];
}

export interface RecordExplorerFilters {
  dataset_id?: string;
  interval: AggregationInterval;
  start_date?: string;
  end_date?: string;
  event_name?: string;
  event_status?: boolean;
  minimum_footfall?: string;
  maximum_footfall?: string;
  search_term?: string;
  sort_by: RecordSortField;
  sort_direction: SortDirection;
  page: number;
  page_size: number;
}

export interface AppliedRecordFilters {
  dataset_id: string | null;
  aggregation_interval: AggregationInterval;
  start_date: string | null;
  end_date: string | null;
  event_name: string | null;
  event_status: boolean | null;
  minimum_footfall: number | null;
  maximum_footfall: number | null;
  search_term: string | null;
  sort_by: RecordSortField;
  sort_direction: SortDirection;
  page: number;
  page_size: number;
}

export interface FootfallRecordSearchResponse {
  items: FootfallRecordExplorerItem[];
  total_items: number;
  page: number;
  page_size: number;
  total_pages: number;
  applied_filters: AppliedRecordFilters;
}

export interface AppliedAnalyticsFilters {
  dataset_id: string | null;
  aggregation_interval: AggregationInterval;
  start_date: string | null;
  end_date: string | null;
  event_name: string | null;
  event_status: boolean | null;
  minimum_footfall: number | null;
  maximum_footfall: number | null;
  search_term: string | null;
  sort_by: string;
  sort_direction: "asc" | "desc";
  page: number;
  page_size: number;
}

export interface AnalyticsMeta {
  applied_filters: AppliedAnalyticsFilters;
  record_count: number;
  warnings: string[];
}

export interface MetricStats {
  total: number;
  mean: number | null;
  median: number | null;
  minimum: number | null;
  maximum: number | null;
}

export interface SummaryMetricsResponse {
  meta: AnalyticsMeta;
  total_footfall: MetricStats;
  average_footfall: MetricStats;
  total_visiting: MetricStats;
  total_passing_through: MetricStats;
  event_record_count: number;
  non_event_record_count: number;
}

export interface TimeSeriesPoint {
  period: string;
  record_count: number;
  total_footfall: number;
  mean_footfall: number | null;
  median_footfall: number | null;
}

export interface TimeSeriesResponse {
  meta: AnalyticsMeta;
  items: TimeSeriesPoint[];
  total_items: number;
}

export interface VisitingPassingPoint {
  period: string;
  record_count: number;
  total_visiting: number;
  total_passing_through: number;
  visiting_share_percent: number | null;
  passing_through_share_percent: number | null;
}

export interface VisitingPassingResponse {
  meta: AnalyticsMeta;
  items: VisitingPassingPoint[];
  total_items: number;
}

export interface DayOfWeekPoint {
  day: string;
  record_count: number;
  total_footfall: number;
  mean_footfall: number | null;
  median_footfall: number | null;
}

export interface DayOfWeekResponse {
  meta: AnalyticsMeta;
  items: DayOfWeekPoint[];
}

export interface EventNameComparisonPoint {
  event_name: string | null;
  record_count: number;
  total_footfall: number;
  mean_footfall: number | null;
  median_footfall: number | null;
}

export interface EventNameComparisonResponse {
  meta: AnalyticsMeta;
  items: EventNameComparisonPoint[];
  methodological_warning: string;
}

export interface ComparisonStats {
  record_count: number;
  mean: number | null;
  median: number | null;
  total_visiting_mean: number | null;
  total_visiting_median: number | null;
  total_passing_through_mean: number | null;
  total_passing_through_median: number | null;
}

export interface EventVsNonEventResponse {
  meta: AnalyticsMeta;
  event: ComparisonStats;
  baseline: ComparisonStats;
  absolute_difference: number | null;
  percentage_difference: number | null;
  visiting_mean_difference: number | null;
  passing_through_mean_difference: number | null;
  baseline_method: string;
  methodological_warning: string;
}

export interface PeriodExtremesPoint {
  period: string;
  record_count: number;
  total_footfall: number;
  mean_footfall: number | null;
  median_footfall: number | null;
}

export interface HighestLowestPeriodsResponse {
  meta: AnalyticsMeta;
  highest: PeriodExtremesPoint[];
  lowest: PeriodExtremesPoint[];
}

export interface DataQualitySummaryResponse {
  meta: AnalyticsMeta;
  validation_status_counts: Record<string, number>;
  issue_severity_counts: Record<string, number>;
  issue_rule_counts: Record<string, number>;
  datasets_in_scope: number;
}

export interface CsvExportResponse {
  blob: Blob;
  filename: string;
}

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";

async function parseError(response: Response): Promise<string> {
  try {
    const payload = (await response.json()) as { detail?: string };
    return payload.detail ?? `Request failed with status ${response.status}`;
  } catch {
    return `Request failed with status ${response.status}`;
  }
}

export async function apiRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${apiBaseUrl}${path}`, {
    ...options,
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
  });

  if (!response.ok) {
    throw new ApiError(response.status, await parseError(response));
  }

  return response.json() as Promise<T>;
}

export async function fetchHealth(): Promise<HealthResponse> {
  return apiRequest<HealthResponse>("/api/v1/health");
}

export async function loginWithPassword(email: string, password: string): Promise<LoginResponse> {
  return apiRequest<LoginResponse>("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export async function fetchCurrentUser(): Promise<AuthUser> {
  const response = await apiRequest<CurrentUserResponse>("/api/v1/auth/me");
  return response.user;
}

export async function logoutSession(): Promise<void> {
  await apiRequest<{ message: string }>("/api/v1/auth/logout", { method: "POST" });
}

function analyticsSearchParams(filters: AnalyticsFilters): URLSearchParams {
  const params = new URLSearchParams();
  params.set("interval", filters.interval);
  if (filters.dataset_id) {
    params.set("dataset_id", filters.dataset_id);
  }
  if (filters.start_date) {
    params.set("start_date", filters.start_date);
  }
  if (filters.end_date) {
    params.set("end_date", filters.end_date);
  }
  if (filters.event_name) {
    params.set("event_name", filters.event_name);
  }
  if (filters.event_status !== undefined) {
    params.set("event_status", String(filters.event_status));
  }
  return params;
}

function recordSearchParams(
  filters: RecordExplorerFilters,
  { includePagination = true }: { includePagination?: boolean } = {},
): URLSearchParams {
  const params = new URLSearchParams();
  params.set("interval", filters.interval);
  params.set("sort_by", filters.sort_by);
  params.set("sort_direction", filters.sort_direction);
  if (includePagination) {
    params.set("page", String(filters.page));
    params.set("page_size", String(filters.page_size));
  }
  if (filters.dataset_id) {
    params.set("dataset_id", filters.dataset_id);
  }
  if (filters.start_date) {
    params.set("start_date", filters.start_date);
  }
  if (filters.end_date) {
    params.set("end_date", filters.end_date);
  }
  if (filters.event_name) {
    params.set("event_name", filters.event_name);
  }
  if (filters.event_status !== undefined) {
    params.set("event_status", String(filters.event_status));
  }
  if (filters.minimum_footfall) {
    params.set("minimum_footfall", filters.minimum_footfall);
  }
  if (filters.maximum_footfall) {
    params.set("maximum_footfall", filters.maximum_footfall);
  }
  if (filters.search_term) {
    params.set("search_term", filters.search_term);
  }
  return params;
}

export async function fetchDatasets(): Promise<DatasetListResponse> {
  return apiRequest<DatasetListResponse>("/api/v1/datasets");
}

export async function fetchSummaryMetrics(
  filters: AnalyticsFilters,
): Promise<SummaryMetricsResponse> {
  return apiRequest<SummaryMetricsResponse>(
    `/api/v1/analytics/summary?${analyticsSearchParams(filters)}`,
  );
}

export async function fetchTimeSeries(filters: AnalyticsFilters): Promise<TimeSeriesResponse> {
  return apiRequest<TimeSeriesResponse>(
    `/api/v1/analytics/time-series?${analyticsSearchParams(filters)}`,
  );
}

export async function fetchVisitingPassing(
  filters: AnalyticsFilters,
): Promise<VisitingPassingResponse> {
  return apiRequest<VisitingPassingResponse>(
    `/api/v1/analytics/visiting-vs-passing-through?${analyticsSearchParams(filters)}`,
  );
}

export async function fetchDayOfWeek(filters: AnalyticsFilters): Promise<DayOfWeekResponse> {
  return apiRequest<DayOfWeekResponse>(
    `/api/v1/analytics/day-of-week?${analyticsSearchParams(filters)}`,
  );
}

export async function fetchEventNameComparison(
  filters: AnalyticsFilters,
): Promise<EventNameComparisonResponse> {
  return apiRequest<EventNameComparisonResponse>(
    `/api/v1/analytics/event-name-comparison?${analyticsSearchParams(filters)}`,
  );
}

export async function fetchEventVsNonEvent(
  filters: AnalyticsFilters,
): Promise<EventVsNonEventResponse> {
  return apiRequest<EventVsNonEventResponse>(
    `/api/v1/analytics/event-vs-non-event?${analyticsSearchParams(filters)}`,
  );
}

export async function fetchHighestLowestPeriods(
  filters: AnalyticsFilters,
): Promise<HighestLowestPeriodsResponse> {
  const params = analyticsSearchParams(filters);
  params.set("limit", "1");
  return apiRequest<HighestLowestPeriodsResponse>(
    `/api/v1/analytics/highest-lowest-periods?${params}`,
  );
}

export async function fetchDataQualitySummary(
  filters: AnalyticsFilters,
): Promise<DataQualitySummaryResponse> {
  return apiRequest<DataQualitySummaryResponse>(
    `/api/v1/analytics/data-quality-summary?${analyticsSearchParams(filters)}`,
  );
}

export async function fetchFootfallRecords(
  filters: RecordExplorerFilters,
): Promise<FootfallRecordSearchResponse> {
  return apiRequest<FootfallRecordSearchResponse>(`/api/v1/records?${recordSearchParams(filters)}`);
}

export async function exportFootfallRecordsCsv(
  filters: RecordExplorerFilters,
): Promise<CsvExportResponse> {
  const response = await fetch(
    `${apiBaseUrl}/api/v1/records/export.csv?${recordSearchParams(filters, {
      includePagination: false,
    })}`,
    {
      credentials: "include",
    },
  );
  if (!response.ok) {
    throw new ApiError(response.status, await parseError(response));
  }
  return {
    blob: await response.blob(),
    filename: filenameFromDisposition(response.headers.get("content-disposition")),
  };
}

function filenameFromDisposition(value: string | null): string {
  const match = value?.match(/filename="?([^";]+)"?/i);
  return match?.[1] ?? "bd25-footfall-filtered-export.csv";
}
