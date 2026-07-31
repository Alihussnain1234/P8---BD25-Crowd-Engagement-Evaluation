import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import {
  AggregationInterval,
  AnalyticsMeta,
  AuthUser,
  SummaryMetricsResponse,
  UserRole,
} from "./api/client";
import { App } from "./App";
import { compareMeanDirection } from "./events/calculations";

const datasetId = "22222222-2222-2222-2222-222222222222";

function makeUser(role: UserRole = "analyst"): AuthUser {
  return {
    id: "11111111-1111-1111-1111-111111111111",
    email: `${role}@example.test`,
    display_name: `${role[0].toUpperCase()}${role.slice(1)} User`,
    role,
    status: "active",
    last_login_at: null,
    disabled_at: null,
    created_at: "2026-07-30T09:00:00Z",
    updated_at: "2026-07-30T09:00:00Z",
    permissions: [],
  };
}

function jsonResponse(payload: unknown, status = 200): Response {
  return new Response(JSON.stringify(payload), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function renderApp(path = "/", state?: unknown) {
  render(
    <MemoryRouter initialEntries={[state ? { pathname: path, state } : path]}>
      <App />
    </MemoryRouter>,
  );
}

function requestUrl(input: RequestInfo | URL): URL {
  if (input instanceof Request) {
    return new URL(input.url);
  }
  return new URL(String(input));
}

function meta(interval: AggregationInterval = "daily", recordCount = 4): AnalyticsMeta {
  return {
    applied_filters: {
      dataset_id: null,
      aggregation_interval: interval,
      start_date: null,
      end_date: null,
      event_name: null,
      event_status: null,
      minimum_footfall: null,
      maximum_footfall: null,
      search_term: null,
      sort_by: "date",
      sort_direction: "asc",
      page: 1,
      page_size: 50,
    },
    record_count: recordCount,
    warnings: [],
  };
}

function summaryPayload(recordCount = 4): SummaryMetricsResponse {
  return {
    meta: meta("daily", recordCount),
    total_footfall: {
      total: recordCount ? 1000 : 0,
      mean: recordCount ? 250 : null,
      median: recordCount ? 250 : null,
      minimum: recordCount ? 100 : null,
      maximum: recordCount ? 400 : null,
    },
    average_footfall: {
      total: recordCount ? 1000 : 0,
      mean: recordCount ? 250 : null,
      median: recordCount ? 250 : null,
      minimum: recordCount ? 100 : null,
      maximum: recordCount ? 400 : null,
    },
    total_visiting: {
      total: recordCount ? 600 : 0,
      mean: recordCount ? 150 : null,
      median: recordCount ? 150 : null,
      minimum: recordCount ? 60 : null,
      maximum: recordCount ? 240 : null,
    },
    total_passing_through: {
      total: recordCount ? 400 : 0,
      mean: recordCount ? 100 : null,
      median: recordCount ? 100 : null,
      minimum: recordCount ? 40 : null,
      maximum: recordCount ? 160 : null,
    },
    event_record_count: recordCount ? 2 : 0,
    non_event_record_count: recordCount ? 2 : 0,
  };
}

function datasetPayload() {
  return {
    items: [
      {
        id: datasetId,
        source_filename: "city_centre_footfall.csv",
        stored_filename: "city_centre_footfall.csv",
        file_sha256: "a".repeat(64),
        uploaded_by_user_id: "11111111-1111-1111-1111-111111111111",
        status: "imported",
        total_rows: 826,
        accepted_rows: 210,
        warning_rows: 616,
        rejected_rows: 0,
        validation_started_at: null,
        validation_completed_at: null,
        imported_at: "2026-07-30T09:00:00Z",
        deactivated_at: null,
        deactivated_by_user_id: null,
        created_at: "2026-07-30T09:00:00Z",
        updated_at: "2026-07-30T09:00:00Z",
      },
    ],
  };
}

type ComparisonMode = "higher" | "zeroBaseline" | "missingEvent";

function eventComparisonPayload(count: number, mode: ComparisonMode) {
  const isEmpty = count === 0;
  if (mode === "zeroBaseline") {
    return {
      meta: {
        ...meta("daily", count),
        warnings: ["Baseline sample size is small; interpret baseline statistics cautiously."],
      },
      event: {
        record_count: 2,
        mean: 120,
        median: 120,
        total_visiting_mean: 80,
        total_visiting_median: 80,
        total_passing_through_mean: 40,
        total_passing_through_median: 40,
      },
      baseline: {
        record_count: 2,
        mean: 0,
        median: 0,
        total_visiting_mean: 0,
        total_visiting_median: 0,
        total_passing_through_mean: 0,
        total_passing_through_median: 0,
      },
      absolute_difference: 120,
      percentage_difference: null,
      visiting_mean_difference: 80,
      passing_through_mean_difference: 40,
      baseline_method: "Event records are compared with non-event records from the same interval.",
      methodological_warning:
        "Event comparisons are descriptive only. Differences are not evidence that an event caused a change in footfall.",
    };
  }
  if (mode === "missingEvent") {
    return {
      meta: {
        ...meta("daily", count),
        warnings: ["Event sample size is small; interpret event statistics cautiously."],
      },
      event: {
        record_count: 0,
        mean: null,
        median: null,
        total_visiting_mean: null,
        total_visiting_median: null,
        total_passing_through_mean: null,
        total_passing_through_median: null,
      },
      baseline: {
        record_count: 2,
        mean: 200,
        median: 200,
        total_visiting_mean: 120,
        total_visiting_median: 120,
        total_passing_through_mean: 80,
        total_passing_through_median: 80,
      },
      absolute_difference: null,
      percentage_difference: null,
      visiting_mean_difference: null,
      passing_through_mean_difference: null,
      baseline_method: "Event records are compared with non-event records from the same interval.",
      methodological_warning:
        "Event comparisons are descriptive only. Differences are not evidence that an event caused a change in footfall.",
    };
  }
  return {
    meta: meta("daily", count),
    event: {
      record_count: isEmpty ? 0 : 2,
      mean: isEmpty ? null : 300,
      median: isEmpty ? null : 300,
      total_visiting_mean: isEmpty ? null : 180,
      total_visiting_median: isEmpty ? null : 180,
      total_passing_through_mean: isEmpty ? null : 120,
      total_passing_through_median: isEmpty ? null : 120,
    },
    baseline: {
      record_count: isEmpty ? 0 : 2,
      mean: isEmpty ? null : 200,
      median: isEmpty ? null : 200,
      total_visiting_mean: isEmpty ? null : 120,
      total_visiting_median: isEmpty ? null : 120,
      total_passing_through_mean: isEmpty ? null : 80,
      total_passing_through_median: isEmpty ? null : 80,
    },
    absolute_difference: isEmpty ? null : 100,
    percentage_difference: isEmpty ? null : 50,
    visiting_mean_difference: isEmpty ? null : 60,
    passing_through_mean_difference: isEmpty ? null : 40,
    baseline_method: "Event records are compared with non-event records from the same interval.",
    methodological_warning:
      "Event comparisons are descriptive only. Differences are not evidence that an event caused a change in footfall.",
  };
}

function analyticsPayload(
  pathname: string,
  empty = false,
  comparisonMode: ComparisonMode = "higher",
) {
  const count = empty ? 0 : 4;
  if (pathname.endsWith("/summary")) {
    return summaryPayload(count);
  }
  if (pathname.endsWith("/time-series")) {
    return {
      meta: meta("daily", count),
      total_items: empty ? 0 : 2,
      items: empty
        ? []
        : [
            {
              period: "2024-01-01",
              record_count: 1,
              total_footfall: 100,
              mean_footfall: 100,
              median_footfall: 100,
            },
            {
              period: "2024-01-02",
              record_count: 1,
              total_footfall: 400,
              mean_footfall: 400,
              median_footfall: 400,
            },
          ],
    };
  }
  if (pathname.endsWith("/visiting-vs-passing-through")) {
    return {
      meta: meta("daily", count),
      total_items: empty ? 0 : 2,
      items: empty
        ? []
        : [
            {
              period: "2024-01-01",
              record_count: 1,
              total_visiting: 60,
              total_passing_through: 40,
              visiting_share_percent: 60,
              passing_through_share_percent: 40,
            },
            {
              period: "2024-01-02",
              record_count: 1,
              total_visiting: 240,
              total_passing_through: 160,
              visiting_share_percent: 60,
              passing_through_share_percent: 40,
            },
          ],
    };
  }
  if (pathname.endsWith("/day-of-week")) {
    return {
      meta: meta("daily", count),
      items: empty
        ? []
        : [
            {
              day: "Monday",
              record_count: 2,
              total_footfall: 500,
              mean_footfall: 250,
              median_footfall: 250,
            },
          ],
    };
  }
  if (pathname.endsWith("/event-vs-non-event")) {
    return eventComparisonPayload(count, comparisonMode);
  }
  if (pathname.endsWith("/event-name-comparison")) {
    return {
      meta: meta("daily", count),
      methodological_warning:
        "Event comparisons are descriptive only. Differences are not evidence that an event caused a change in footfall.",
      items: empty
        ? []
        : [
            {
              event_name: "Market",
              record_count: 2,
              total_footfall: 400,
              mean_footfall: 200,
              median_footfall: 200,
            },
          ],
    };
  }
  if (pathname.endsWith("/highest-lowest-periods")) {
    return {
      meta: meta("daily", count),
      highest: empty
        ? []
        : [
            {
              period: "2024-01-02",
              record_count: 1,
              total_footfall: 400,
              mean_footfall: 400,
              median_footfall: 400,
            },
          ],
      lowest: [],
    };
  }
  if (pathname.endsWith("/data-quality-summary")) {
    return {
      meta: meta("daily", count),
      validation_status_counts: empty ? {} : { accepted: 3, accepted_with_warnings: 1 },
      issue_severity_counts: empty ? {} : { warning: 1 },
      issue_rule_counts: empty ? {} : { "VAL-012": 1 },
      datasets_in_scope: empty ? 0 : 1,
    };
  }
  return {};
}

function recordsPayload(url: URL) {
  const allItems = [
    {
      id: "33333333-3333-3333-3333-333333333331",
      dataset_id: datasetId,
      source_row_number: 1,
      source_file_line_number: 2,
      area: "Bradford City Centre",
      aggregation_interval: "daily",
      source_date_value: "2024-01-01",
      date_value_type: "calendar_date",
      parsed_date: "2024-01-01",
      date_label: null,
      total_footfall: 100,
      average_footfall: 100,
      total_visiting: 60,
      average_visiting: 60,
      total_passing_through: 40,
      average_passing_through: 40,
      event_name_raw: "Market",
      event_name_normalised: "Market",
      event_status_raw: "YES",
      event_took_place: true,
      validation_status: "accepted",
      import_issues: [],
    },
    {
      id: "33333333-3333-3333-3333-333333333332",
      dataset_id: datasetId,
      source_row_number: 2,
      source_file_line_number: 3,
      area: "Bradford City Centre",
      aggregation_interval: "daily",
      source_date_value: "2024-01-02",
      date_value_type: "calendar_date",
      parsed_date: "2024-01-02",
      date_label: null,
      total_footfall: 250,
      average_footfall: 250,
      total_visiting: 150,
      average_visiting: 150,
      total_passing_through: 100,
      average_passing_through: 100,
      event_name_raw: "",
      event_name_normalised: null,
      event_status_raw: "NO",
      event_took_place: false,
      validation_status: "accepted_with_warnings",
      import_issues: [
        {
          id: "44444444-4444-4444-4444-444444444444",
          dataset_id: datasetId,
          footfall_record_id: "33333333-3333-3333-3333-333333333332",
          source_row_number: 2,
          source_file_line_number: 3,
          rule_id: "VAL-012",
          field_name: "Event Name",
          severity: "warning",
          message: "Event name is blank but may be imported.",
          raw_value: "",
          may_import_record: true,
          created_at: "2026-07-30T09:00:00Z",
        },
      ],
    },
    {
      id: "33333333-3333-3333-3333-333333333333",
      dataset_id: datasetId,
      source_row_number: 3,
      source_file_line_number: 4,
      area: "Bradford City Centre",
      aggregation_interval: "dayOfWeek",
      source_date_value: "Monday",
      date_value_type: "category_label",
      parsed_date: null,
      date_label: "Monday",
      total_footfall: 75,
      average_footfall: 75,
      total_visiting: 45,
      average_visiting: 45,
      total_passing_through: 30,
      average_passing_through: 30,
      event_name_raw: null,
      event_name_normalised: null,
      event_status_raw: "",
      event_took_place: null,
      validation_status: "accepted",
      import_issues: [],
    },
  ];
  const interval = url.searchParams.get("interval") ?? "daily";
  const searchTerm = url.searchParams.get("search_term")?.toLowerCase();
  const eventName = url.searchParams.get("event_name");
  const eventStatus = url.searchParams.get("event_status");
  const minFootfall = Number(url.searchParams.get("minimum_footfall") ?? "0");
  const maxFootfall = Number(url.searchParams.get("maximum_footfall") ?? Number.MAX_SAFE_INTEGER);
  const page = Number(url.searchParams.get("page") ?? "1");
  const pageSize = Number(url.searchParams.get("page_size") ?? "25");
  const sortBy = url.searchParams.get("sort_by") ?? "date";
  const sortDirection = url.searchParams.get("sort_direction") ?? "asc";
  const filtered = allItems
    .filter((item) => item.aggregation_interval === interval)
    .filter((item) => {
      if (!searchTerm) {
        return true;
      }
      return [item.area, item.source_date_value, item.event_name_normalised ?? ""]
        .join(" ")
        .toLowerCase()
        .includes(searchTerm);
    })
    .filter((item) => {
      if (eventName) {
        return item.event_name_normalised === eventName;
      }
      return true;
    })
    .filter((item) => {
      if (eventStatus === "true") {
        return item.event_took_place === true;
      }
      if (eventStatus === "false") {
        return item.event_took_place === false;
      }
      return true;
    })
    .filter((item) => item.total_footfall >= minFootfall && item.total_footfall <= maxFootfall)
    .sort((a, b) => {
      const direction = sortDirection === "desc" ? -1 : 1;
      if (sortBy === "total_footfall") {
        return (a.total_footfall - b.total_footfall) * direction;
      }
      return (a.source_row_number - b.source_row_number) * direction;
    });
  const start = (page - 1) * pageSize;
  const items = filtered.slice(start, start + pageSize);
  return {
    items,
    total_items: filtered.length,
    page,
    page_size: pageSize,
    total_pages: Math.max(1, Math.ceil(filtered.length / pageSize)),
    applied_filters: {
      dataset_id: url.searchParams.get("dataset_id"),
      aggregation_interval: interval,
      start_date: url.searchParams.get("start_date"),
      end_date: url.searchParams.get("end_date"),
      event_name: url.searchParams.get("event_name"),
      event_status: eventStatus === null ? null : eventStatus === "true",
      minimum_footfall: url.searchParams.get("minimum_footfall")
        ? Number(url.searchParams.get("minimum_footfall"))
        : null,
      maximum_footfall: url.searchParams.get("maximum_footfall")
        ? Number(url.searchParams.get("maximum_footfall"))
        : null,
      search_term: url.searchParams.get("search_term"),
      sort_by: sortBy,
      sort_direction: sortDirection,
      page,
      page_size: pageSize,
    },
  };
}

function installApiMock({
  comparisonMode = "higher",
  empty = false,
  failAnalytics = false,
  user = makeUser("analyst"),
}: {
  comparisonMode?: ComparisonMode;
  empty?: boolean;
  failAnalytics?: boolean;
  user?: AuthUser | null;
} = {}) {
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = requestUrl(input);

    if (url.pathname === "/api/v1/auth/me") {
      return user
        ? jsonResponse({ user })
        : jsonResponse({ detail: "Missing authentication" }, 401);
    }
    if (url.pathname === "/api/v1/auth/login" && init?.method === "POST") {
      const body = JSON.parse(String(init.body)) as { email: string; password: string };
      if (body.password === "correct-local-password") {
        return jsonResponse({ user: makeUser("analyst"), expires_at: "2026-07-30T10:00:00Z" });
      }
      return jsonResponse({ detail: "Invalid credentials" }, 401);
    }
    if (url.pathname === "/api/v1/auth/logout") {
      return jsonResponse({ message: "Logged out." });
    }
    if (url.pathname === "/api/v1/datasets") {
      return jsonResponse(datasetPayload());
    }
    if (url.pathname === "/api/v1/records/export.csv") {
      return new Response("event_name,total_footfall\nMarket,100\n", {
        status: 200,
        headers: {
          "Content-Disposition": 'attachment; filename="bd25-footfall-daily-20260730.csv"',
          "Content-Type": "text/csv",
        },
      });
    }
    if (url.pathname === "/api/v1/records") {
      return jsonResponse(recordsPayload(url));
    }
    if (url.pathname.startsWith("/api/v1/analytics/")) {
      return failAnalytics
        ? jsonResponse({ detail: "Analytics unavailable" }, 500)
        : jsonResponse(analyticsPayload(url.pathname, empty, comparisonMode));
    }

    return jsonResponse({ detail: "Not found" }, 404);
  });

  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

describe("App authentication shell", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("renders the login form", async () => {
    installApiMock({ user: null });

    renderApp("/login");

    expect(await screen.findByRole("heading", { name: "BD25 Crowd Insights" })).toBeInTheDocument();
    expect(screen.getByLabelText("Email address")).toBeInTheDocument();
    expect(screen.getByLabelText("Password")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Sign in" })).toBeInTheDocument();
  });

  it("shows accessible validation messages", async () => {
    installApiMock({ user: null });
    const user = userEvent.setup();

    renderApp("/login");
    await user.click(await screen.findByRole("button", { name: "Sign in" }));

    expect(screen.getByText("Enter your email address.")).toBeInTheDocument();
    expect(screen.getByText("Enter your password.")).toBeInTheDocument();
    expect(screen.getByLabelText("Email address")).toHaveAttribute("aria-invalid", "true");
    expect(screen.getByLabelText("Password")).toHaveAttribute("aria-invalid", "true");
  });

  it("authenticates successfully and opens the requested route", async () => {
    const fetchMock = installApiMock({ user: null });
    const user = userEvent.setup();

    renderApp("/login", { from: { pathname: "/import" } });
    await user.type(await screen.findByLabelText("Email address"), "analyst@example.test");
    await user.type(screen.getByLabelText("Password"), "correct-local-password");
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByRole("heading", { name: "Import Data" })).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/v1/auth/login",
      expect.objectContaining({
        body: JSON.stringify({
          email: "analyst@example.test",
          password: "correct-local-password",
        }),
        credentials: "include",
        method: "POST",
      }),
    );
  });

  it("reports failed authentication without exposing account details", async () => {
    installApiMock({ user: null });
    const user = userEvent.setup();

    renderApp("/login");
    await user.type(await screen.findByLabelText("Email address"), "unknown@example.test");
    await user.type(screen.getByLabelText("Password"), "wrong-password");
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "The email or password was not recognised.",
    );
  });

  it("redirects unauthenticated users away from protected routes", async () => {
    installApiMock({ user: null });

    renderApp("/import");

    expect(await screen.findByRole("heading", { name: "BD25 Crowd Insights" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Sign in" })).toBeInTheDocument();
  });

  it("shows navigation according to the viewer role", async () => {
    installApiMock({ user: makeUser("viewer") });

    renderApp("/");

    expect(await screen.findByText("Viewer User")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Dashboard" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Explore Data" })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Reports" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Event Analysis" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Import Data" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Administration" })).not.toBeInTheDocument();
  });

  it("allows administrators to see administration navigation", async () => {
    installApiMock({ user: makeUser("administrator") });

    renderApp("/administration");

    expect(await screen.findByRole("heading", { name: "Administration" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Administration" })).toBeInTheDocument();
    expect(screen.getByText("Administrator User")).toBeInTheDocument();
  });

  it("blocks users from routes above their role", async () => {
    installApiMock({ user: makeUser("analyst") });

    renderApp("/administration");

    expect(await screen.findByRole("heading", { name: "Access restricted" })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Administration" })).not.toBeInTheDocument();
  });

  it("logs out and returns to the login page", async () => {
    const fetchMock = installApiMock({ user: makeUser("analyst") });
    const user = userEvent.setup();

    renderApp("/");
    await user.click(await screen.findByRole("button", { name: "Logout" }));

    expect(await screen.findByRole("button", { name: "Sign in" })).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/v1/auth/logout",
      expect.objectContaining({
        credentials: "include",
        method: "POST",
      }),
    );
  });

  it("shows session-expiration guidance", async () => {
    installApiMock({ user: null });

    renderApp("/login", { expired: true });

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Your session has expired. Sign in again to continue.",
    );
  });

  it("renders a polished not-found page inside the protected shell", async () => {
    installApiMock({ user: makeUser("viewer") });

    renderApp("/missing-page");

    expect(await screen.findByRole("heading", { name: "Page not found" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Return to dashboard" })).toBeInTheDocument();
  });
});

describe("Analytical dashboard", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("shows a loading state while analytics are pending", async () => {
    const fetchMock = vi.fn((input: RequestInfo | URL) => {
      const url = requestUrl(input);
      if (url.pathname === "/api/v1/auth/me") {
        return Promise.resolve(jsonResponse({ user: makeUser("analyst") }));
      }
      return new Promise<Response>(() => {});
    });
    vi.stubGlobal("fetch", fetchMock);

    renderApp("/");

    expect(await screen.findByText("Loading dashboard analytics")).toBeInTheDocument();
  });

  it("renders summary-card values from the analytics API", async () => {
    installApiMock();

    renderApp("/");

    const summaryCards = await screen.findByRole("region", { name: "Summary cards" });
    expect(within(summaryCards).getByText("Total footfall")).toBeInTheDocument();
    expect(within(summaryCards).getAllByText("1,000")[0]).toBeInTheDocument();
    expect(within(summaryCards).getByText("Mean footfall")).toBeInTheDocument();
    expect(within(summaryCards).getAllByText("250")[0]).toBeInTheDocument();
    expect(within(summaryCards).getByText("Median footfall")).toBeInTheDocument();
    expect(within(summaryCards).getByText("Observations")).toBeInTheDocument();
    expect(within(summaryCards).getByText("4")).toBeInTheDocument();
    expect(within(summaryCards).getByText("2024-01-02 (400)")).toBeInTheDocument();
  });

  it("applies filters to every dashboard analytics request", async () => {
    const fetchMock = installApiMock();
    const user = userEvent.setup();

    renderApp("/");
    await screen.findByRole("region", { name: "Summary cards" });

    await user.selectOptions(screen.getByLabelText("Dataset"), datasetId);
    await user.selectOptions(screen.getByLabelText("Interval"), "weekly");
    await user.type(screen.getByLabelText("Start date"), "2024-01-01");
    await user.type(screen.getByLabelText("End date"), "2024-01-31");
    await user.type(screen.getByLabelText("Event name"), "Market");
    await user.selectOptions(screen.getByLabelText("Event status"), "true");
    await user.click(screen.getByRole("button", { name: "Apply filters" }));

    expect(await screen.findAllByText("Weekly")).not.toHaveLength(0);
    expect(screen.getByText("Dataset: city_centre_footfall.csv")).toBeInTheDocument();
    expect(screen.getByText("Event status: Event records")).toBeInTheDocument();

    const weeklyAnalyticsCalls = fetchMock.mock.calls
      .map(([input]) => requestUrl(input))
      .filter(
        (url) =>
          url.pathname.startsWith("/api/v1/analytics/") &&
          url.searchParams.get("interval") === "weekly",
      );
    expect(weeklyAnalyticsCalls.length).toBeGreaterThanOrEqual(7);
    for (const url of weeklyAnalyticsCalls) {
      expect(url.searchParams.get("dataset_id")).toBe(datasetId);
      expect(url.searchParams.get("start_date")).toBe("2024-01-01");
      expect(url.searchParams.get("end_date")).toBe("2024-01-31");
      expect(url.searchParams.get("event_name")).toBe("Market");
      expect(url.searchParams.get("event_status")).toBe("true");
    }
  });

  it("keeps interval selection separate and prominent", async () => {
    const fetchMock = installApiMock();
    const user = userEvent.setup();

    renderApp("/");
    await screen.findByRole("region", { name: "Summary cards" });

    await user.selectOptions(screen.getByLabelText("Interval"), "monthly");
    await user.click(screen.getByRole("button", { name: "Apply filters" }));

    expect(await screen.findAllByText("Monthly")).not.toHaveLength(0);
    expect(screen.getByText("Interval: Monthly")).toBeInTheDocument();

    const monthlyCalls = fetchMock.mock.calls
      .map(([input]) => requestUrl(input))
      .filter((url) => url.pathname.startsWith("/api/v1/analytics/"))
      .filter((url) => url.searchParams.get("interval") === "monthly");
    expect(monthlyCalls.length).toBeGreaterThanOrEqual(7);
    for (const url of monthlyCalls) {
      expect(url.searchParams.getAll("interval")).toEqual(["monthly"]);
    }
  });

  it("handles empty analytical data without blank chart areas", async () => {
    installApiMock({ empty: true });

    renderApp("/");

    expect(await screen.findByText("Total footfall")).toBeInTheDocument();
    expect(screen.getAllByText("No data matches the selected filters.").length).toBeGreaterThan(0);
  });

  it("handles analytics API failure", async () => {
    installApiMock({ failAnalytics: true });

    renderApp("/");

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Dashboard analytics could not be loaded.",
    );
  });

  it("renders responsive chart containers for the required dashboard charts", async () => {
    installApiMock();

    renderApp("/");

    expect(await screen.findByRole("heading", { name: "Footfall over time" })).toBeInTheDocument();
    expect(screen.getAllByTestId("responsive-chart-container")).toHaveLength(5);
  });

  it("hides analyst-only comparison charts from viewer accounts", async () => {
    installApiMock({ user: makeUser("viewer") });

    renderApp("/");

    expect(await screen.findByRole("heading", { name: "Dashboard" })).toBeInTheDocument();
    expect(
      await screen.findAllByText(
        "Event comparison charts require an Analyst or Administrator account.",
      ),
    ).toHaveLength(2);
  });
});

describe("Data explorer", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  it("renders paginated records with missing-event and validation-warning details", async () => {
    const user = userEvent.setup();
    installApiMock();

    renderApp("/explore");

    expect(await screen.findByRole("heading", { name: "Explore Data" })).toBeInTheDocument();
    expect(await screen.findByText("2 records match the current filters.")).toBeInTheDocument();
    expect(screen.getByText("No event name recorded")).toBeInTheDocument();
    expect(screen.getByText("Warnings (1)")).toBeInTheDocument();

    await user.click(screen.getAllByRole("button", { name: "Show" })[1]);

    expect(screen.getByText("Source row: 2")).toBeInTheDocument();
    expect(screen.getByText("VAL-012")).toBeInTheDocument();
    expect(screen.getByText(/Event name is blank/)).toBeInTheDocument();
  });

  it("preserves filters in the URL and sends search terms to the records API", async () => {
    const fetchMock = installApiMock();
    const user = userEvent.setup();

    renderApp("/explore");
    await screen.findByText("2 records match the current filters.");

    await user.type(screen.getByLabelText("Search"), "Market");
    await user.click(screen.getByRole("button", { name: "Apply filters" }));

    expect(await screen.findByText("1 records match the current filters.")).toBeInTheDocument();
    await waitFor(() => {
      expect(
        fetchMock.mock.calls
          .map(([input]) => requestUrl(input))
          .some(
            (url) =>
              url.pathname === "/api/v1/records" &&
              url.searchParams.get("search_term") === "Market",
          ),
      ).toBe(true);
    });
  });

  it("uses server-side sorting and pagination parameters", async () => {
    const fetchMock = installApiMock();
    const user = userEvent.setup();

    renderApp("/explore?page_size=1");
    expect(await screen.findByText("Page 1 of 2")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Sort by Total footfall/i }));
    await user.click(screen.getByRole("button", { name: "Next" }));

    await waitFor(() => {
      const recordCalls = fetchMock.mock.calls
        .map(([input]) => requestUrl(input))
        .filter((url) => url.pathname === "/api/v1/records");
      expect(
        recordCalls.some(
          (url) =>
            url.searchParams.get("sort_by") === "total_footfall" &&
            url.searchParams.get("sort_direction") === "asc",
        ),
      ).toBe(true);
      expect(recordCalls.some((url) => url.searchParams.get("page") === "2")).toBe(true);
    });
  });

  it("applies combined filters without loading all records into the browser", async () => {
    const fetchMock = installApiMock();
    const user = userEvent.setup();

    renderApp("/explore");
    await screen.findByText("2 records match the current filters.");

    await user.selectOptions(screen.getByLabelText("Dataset"), datasetId);
    await user.selectOptions(screen.getByLabelText("Interval"), "daily");
    await user.type(screen.getByLabelText("Start date"), "2024-01-01");
    await user.type(screen.getByLabelText("End date"), "2024-01-31");
    await user.type(screen.getByLabelText("Event name"), "Market");
    await user.selectOptions(screen.getByLabelText("Event status"), "true");
    await user.type(screen.getByLabelText("Minimum footfall"), "50");
    await user.type(screen.getByLabelText("Maximum footfall"), "150");
    await user.click(screen.getByRole("button", { name: "Apply filters" }));

    await waitFor(() => {
      const url = fetchMock.mock.calls
        .map(([input]) => requestUrl(input))
        .find(
          (callUrl) =>
            callUrl.pathname === "/api/v1/records" &&
            callUrl.searchParams.get("dataset_id") === datasetId &&
            callUrl.searchParams.get("minimum_footfall") === "50",
        );
      expect(url?.searchParams.get("page")).toBe("1");
      expect(url?.searchParams.get("page_size")).toBe("25");
      expect(url?.searchParams.get("start_date")).toBe("2024-01-01");
      expect(url?.searchParams.get("end_date")).toBe("2024-01-31");
      expect(url?.searchParams.get("event_name")).toBe("Market");
      expect(url?.searchParams.get("event_status")).toBe("true");
      expect(url?.searchParams.get("maximum_footfall")).toBe("150");
    });
  });

  it("exports the current filtered result using the active filters", async () => {
    const fetchMock = installApiMock();
    const user = userEvent.setup();
    Object.defineProperty(URL, "createObjectURL", {
      configurable: true,
      value: vi.fn(() => "blob:bd25-export"),
    });
    Object.defineProperty(URL, "revokeObjectURL", {
      configurable: true,
      value: vi.fn(),
    });
    vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => undefined);

    renderApp(
      "/explore?interval=daily&search_term=Market&sort_by=total_footfall&sort_direction=desc",
    );
    await screen.findByText("1 records match the current filters.");

    await user.click(screen.getByRole("button", { name: "Export filtered CSV" }));

    await waitFor(() => {
      expect(
        fetchMock.mock.calls
          .map(([input]) => requestUrl(input))
          .some(
            (url) =>
              url.pathname === "/api/v1/records/export.csv" &&
              url.searchParams.get("search_term") === "Market" &&
              url.searchParams.get("sort_by") === "total_footfall" &&
              url.searchParams.get("sort_direction") === "desc" &&
              url.searchParams.get("page") === null,
          ),
      ).toBe(true);
    });
  });

  it("shows category labels distinctly from real dates", async () => {
    installApiMock();

    renderApp("/explore?interval=dayOfWeek");

    expect(await screen.findByText("Monday")).toBeInTheDocument();
    expect(screen.getByText("Category label")).toBeInTheDocument();
    expect(screen.queryByText("Real date")).not.toBeInTheDocument();
  });
});

describe("Event analysis", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  it("compares selected event records with the documented baseline without causal wording", async () => {
    const fetchMock = installApiMock();
    const user = userEvent.setup();

    renderApp("/events");
    expect(await screen.findByRole("heading", { name: "Event Analysis" })).toBeInTheDocument();
    await screen.findByRole("option", { name: "Market" });
    await user.selectOptions(screen.getByLabelText("Event"), "Market");
    await user.click(screen.getByRole("button", { name: "Run comparison" }));

    expect(
      await screen.findByText(
        "The selected Market records had a higher average footfall than the chosen baseline during this period.",
      ),
    ).toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Event comparison statistics" })).toBeInTheDocument();
    expect(screen.getByText(/Event comparisons are descriptive only/i)).toBeInTheDocument();
    expect(screen.queryByText(/caused footfall to increase/i)).not.toBeInTheDocument();
    expect(screen.getAllByTestId("event-chart-container")).toHaveLength(4);
    expect(screen.getByText("Records used in comparison")).toBeInTheDocument();

    await waitFor(() => {
      expect(
        fetchMock.mock.calls
          .map(([input]) => requestUrl(input))
          .some(
            (url) =>
              url.pathname === "/api/v1/analytics/event-vs-non-event" &&
              url.searchParams.get("event_name") === "Market" &&
              url.searchParams.get("interval") === "daily",
          ),
      ).toBe(true);
    });
  });

  it("requires an event before running a comparison", async () => {
    installApiMock();
    const user = userEvent.setup();

    renderApp("/events");
    await screen.findByRole("heading", { name: "Event Analysis" });
    await user.click(screen.getByRole("button", { name: "Run comparison" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Select an event before running the comparison.",
    );
  });

  it("handles a zero baseline without calculating a percentage difference", async () => {
    installApiMock({ comparisonMode: "zeroBaseline" });
    const user = userEvent.setup();

    renderApp("/events");
    await screen.findByRole("option", { name: "Market" });
    await user.selectOptions(screen.getByLabelText("Event"), "Market");
    await user.click(screen.getByRole("button", { name: "Run comparison" }));

    expect(
      await screen.findByText(
        "The baseline mean is zero, so the percentage difference is not calculated.",
      ),
    ).toBeInTheDocument();
    expect(screen.getByText("Percentage difference")).toBeInTheDocument();
    expect(screen.getByText("Not calculated")).toBeInTheDocument();
  });

  it("handles missing event records and no valid comparison data", async () => {
    installApiMock({ comparisonMode: "missingEvent" });
    const user = userEvent.setup();

    renderApp("/events");
    await screen.findByRole("option", { name: "Market" });
    await user.selectOptions(screen.getByLabelText("Event"), "Market");
    await user.click(screen.getByRole("button", { name: "Run comparison" }));

    expect(
      await screen.findByText("No valid event records were found for Market."),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "No valid comparison data is available for the selected event and baseline.",
      ),
    ).toBeInTheDocument();
  });

  it("sends dataset, interval and date range filters to event comparison requests", async () => {
    const fetchMock = installApiMock();
    const user = userEvent.setup();

    renderApp("/events");
    await screen.findByRole("option", { name: "city_centre_footfall.csv" });
    await user.selectOptions(screen.getByLabelText("Dataset"), datasetId);
    await user.selectOptions(screen.getByLabelText("Interval"), "weekly");
    await user.type(screen.getByLabelText("Start date"), "2024-01-01");
    await user.type(screen.getByLabelText("End date"), "2024-01-31");
    await screen.findByRole("option", { name: "Market" });
    await user.selectOptions(screen.getByLabelText("Event"), "Market");
    await user.click(screen.getByRole("button", { name: "Run comparison" }));

    await waitFor(() => {
      const comparisonCall = fetchMock.mock.calls
        .map(([input]) => requestUrl(input))
        .find((url) => url.pathname === "/api/v1/analytics/event-vs-non-event");
      expect(comparisonCall?.searchParams.get("dataset_id")).toBe(datasetId);
      expect(comparisonCall?.searchParams.get("interval")).toBe("weekly");
      expect(comparisonCall?.searchParams.get("start_date")).toBe("2024-01-01");
      expect(comparisonCall?.searchParams.get("end_date")).toBe("2024-01-31");
      expect(comparisonCall?.searchParams.get("event_name")).toBe("Market");
    });
  });
});

describe("Event analysis calculations", () => {
  it("matches the documented event mean minus baseline mean interpretation direction", () => {
    expect(compareMeanDirection({ mean: 300 }, { mean: 200 })).toBe("higher");
    expect(compareMeanDirection({ mean: 100 }, { mean: 200 })).toBe("lower");
    expect(compareMeanDirection({ mean: 200 }, { mean: 200 })).toBe("same");
    expect(compareMeanDirection({ mean: null }, { mean: 200 })).toBe("unavailable");
  });
});

describe("Reports and secure exports", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  it("lets analysts preview a professionally structured printable report", async () => {
    const user = userEvent.setup();
    installApiMock();

    renderApp("/reports");
    expect(await screen.findByRole("heading", { name: "Reports" })).toBeInTheDocument();
    await screen.findByRole("option", { name: "city_centre_footfall.csv" });
    await user.selectOptions(screen.getByLabelText("Dataset"), datasetId);
    await user.type(screen.getByLabelText("Event name"), "Market");
    await user.click(screen.getByLabelText("Event comparison"));
    await user.click(screen.getByRole("button", { name: "Preview report" }));

    expect(await screen.findByText("Summary Statistics")).toBeInTheDocument();
    expect(screen.getByText("Selected Charts")).toBeInTheDocument();
    expect(screen.getByText("Data-Quality Warnings")).toBeInTheDocument();
    expect(screen.getByText("Record Sample")).toBeInTheDocument();
    expect(screen.getByText("Methodology Note")).toBeInTheDocument();
    expect(screen.getByText(/Confidentiality notice/i)).toBeInTheDocument();
    expect(screen.getAllByTestId("report-chart-container")).toHaveLength(2);
  });

  it("applies the same filters to report analytics, record samples and CSV export", async () => {
    const fetchMock = installApiMock();
    const user = userEvent.setup();

    renderApp("/reports");
    await screen.findByRole("option", { name: "city_centre_footfall.csv" });
    await user.selectOptions(screen.getByLabelText("Dataset"), datasetId);
    await user.selectOptions(screen.getByLabelText("Interval"), "weekly");
    await user.selectOptions(screen.getByLabelText("Event status"), "true");
    await user.type(screen.getByLabelText("Start date"), "2024-01-01");
    await user.type(screen.getByLabelText("End date"), "2024-01-31");
    await user.type(screen.getByLabelText("Event name"), "Market");
    await user.click(screen.getByRole("button", { name: "Preview report" }));
    await user.click(screen.getByRole("button", { name: "Export filtered CSV" }));

    await waitFor(() => {
      const calls = fetchMock.mock.calls.map(([input]) => requestUrl(input));
      const summaryCall = calls.find((url) => url.pathname === "/api/v1/analytics/summary");
      const recordsCall = calls.find((url) => url.pathname === "/api/v1/records");
      const exportCall = calls.find((url) => url.pathname === "/api/v1/records/export.csv");
      for (const url of [summaryCall, recordsCall, exportCall]) {
        expect(url?.searchParams.get("dataset_id")).toBe(datasetId);
        expect(url?.searchParams.get("interval")).toBe("weekly");
        expect(url?.searchParams.get("start_date")).toBe("2024-01-01");
        expect(url?.searchParams.get("end_date")).toBe("2024-01-31");
        expect(url?.searchParams.get("event_name")).toBe("Market");
        expect(url?.searchParams.get("event_status")).toBe("true");
      }
    });
  });

  it("uses the server-provided meaningful CSV filename", async () => {
    installApiMock();
    const user = userEvent.setup();
    Object.defineProperty(URL, "createObjectURL", {
      configurable: true,
      value: vi.fn(() => "blob:bd25-report-export"),
    });
    Object.defineProperty(URL, "revokeObjectURL", {
      configurable: true,
      value: vi.fn(),
    });

    renderApp("/reports");
    await screen.findByRole("heading", { name: "Reports" });
    const anchor = document.createElement("a");
    const originalCreateElement = document.createElement.bind(document);
    vi.spyOn(document, "createElement").mockImplementation((tagName: string) => {
      if (tagName.toLowerCase() === "a") {
        return anchor;
      }
      return originalCreateElement(tagName);
    });
    vi.spyOn(anchor, "click").mockImplementation(() => undefined);
    await user.click(screen.getByRole("button", { name: "Export filtered CSV" }));

    await waitFor(() => {
      expect(anchor.download).toBe("bd25-footfall-daily-20260730.csv");
    });
  });

  it("generates the report through the print workflow", async () => {
    installApiMock();
    const printSpy = vi.spyOn(window, "print").mockImplementation(() => undefined);
    const user = userEvent.setup();

    renderApp("/reports");
    await screen.findByRole("heading", { name: "Reports" });
    await user.click(screen.getByRole("button", { name: "Generate / print report" }));

    expect(printSpy).toHaveBeenCalled();
    expect(await screen.findByText("Summary Statistics")).toBeInTheDocument();
  });

  it("shows empty-result evidence in the report preview", async () => {
    installApiMock({ empty: true });
    const user = userEvent.setup();

    renderApp("/reports");
    await screen.findByRole("heading", { name: "Reports" });
    await user.click(screen.getByRole("button", { name: "Preview report" }));

    expect(
      await screen.findAllByText(/Empty result: no records match the selected filters/i),
    ).not.toHaveLength(0);
  });

  it("restricts the reports page to analyst and administrator roles", async () => {
    installApiMock({ user: makeUser("viewer") });

    renderApp("/reports");

    expect(await screen.findByRole("heading", { name: "Access restricted" })).toBeInTheDocument();
  });
});
