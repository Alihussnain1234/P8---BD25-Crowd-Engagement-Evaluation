import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

const analystUser = {
  id: "11111111-1111-1111-1111-111111111111",
  email: "analyst@example.test",
  display_name: "Analyst User",
  role: "analyst",
  status: "active",
  last_login_at: null,
  disabled_at: null,
  created_at: "2026-07-30T09:00:00Z",
  updated_at: "2026-07-30T09:00:00Z",
  permissions: [],
};

const meta = {
  applied_filters: {
    dataset_id: null,
    aggregation_interval: "daily",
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
  record_count: 2,
  warnings: [],
};

function analyticsPayload(pathname: string) {
  if (pathname.endsWith("/summary")) {
    return {
      meta,
      total_footfall: { total: 300, mean: 150, median: 150, minimum: 100, maximum: 200 },
      average_footfall: { total: 300, mean: 150, median: 150, minimum: 100, maximum: 200 },
      total_visiting: { total: 180, mean: 90, median: 90, minimum: 60, maximum: 120 },
      total_passing_through: { total: 120, mean: 60, median: 60, minimum: 40, maximum: 80 },
      event_record_count: 1,
      non_event_record_count: 1,
    };
  }
  if (pathname.endsWith("/time-series")) {
    return {
      meta,
      total_items: 2,
      items: [
        { period: "2024-01-01", record_count: 1, total_footfall: 100, mean_footfall: 100 },
        { period: "2024-01-02", record_count: 1, total_footfall: 200, mean_footfall: 200 },
      ],
    };
  }
  if (pathname.endsWith("/visiting-vs-passing-through")) {
    return {
      meta,
      total_items: 2,
      items: [
        { period: "2024-01-01", record_count: 1, total_visiting: 60, total_passing_through: 40 },
        { period: "2024-01-02", record_count: 1, total_visiting: 120, total_passing_through: 80 },
      ],
    };
  }
  if (pathname.endsWith("/day-of-week")) {
    return {
      meta,
      items: [{ day: "Monday", record_count: 2, total_footfall: 300, mean_footfall: 150 }],
    };
  }
  if (pathname.endsWith("/event-vs-non-event")) {
    return {
      meta,
      event: {
        record_count: 1,
        mean: 100,
        median: 100,
        total_visiting_mean: 60,
        total_visiting_median: 60,
        total_passing_through_mean: 40,
        total_passing_through_median: 40,
      },
      baseline: {
        record_count: 1,
        mean: 200,
        median: 200,
        total_visiting_mean: 120,
        total_visiting_median: 120,
        total_passing_through_mean: 80,
        total_passing_through_median: 80,
      },
      absolute_difference: -100,
      percentage_difference: -50,
      visiting_mean_difference: -60,
      passing_through_mean_difference: -40,
      baseline_method: "Event records are compared with non-event records from the same interval.",
      methodological_warning:
        "Event comparisons are descriptive only. Differences are not evidence that an event caused a change in footfall.",
    };
  }
  if (pathname.endsWith("/event-name-comparison")) {
    return {
      meta,
      methodological_warning:
        "Event comparisons are descriptive only. Differences are not evidence that an event caused a change in footfall.",
      items: [{ event_name: "Market", record_count: 1, total_footfall: 100 }],
    };
  }
  return {
    meta,
    highest: [{ period: "2024-01-02", record_count: 1, total_footfall: 200 }],
    lowest: [],
  };
}

async function installApiMock(page: Page, { authenticated }: { authenticated: boolean }) {
  await page.route("http://127.0.0.1:8000/api/v1/**", async (route) => {
    const url = new URL(route.request().url());
    if (url.pathname === "/api/v1/auth/me") {
      await route.fulfill({
        status: authenticated ? 200 : 401,
        json: authenticated ? { user: analystUser } : { detail: "Missing authentication" },
      });
      return;
    }
    if (url.pathname === "/api/v1/datasets") {
      await route.fulfill({ json: { items: [] } });
      return;
    }
    if (url.pathname.startsWith("/api/v1/analytics/")) {
      await route.fulfill({ json: analyticsPayload(url.pathname) });
      return;
    }
    await route.fulfill({ status: 404, json: { detail: "Not found" } });
  });
}

test("login page has no critical automated accessibility violations", async ({ page }) => {
  await installApiMock(page, { authenticated: false });
  await page.goto("/login");
  await expect(page.getByRole("heading", { name: "BD25 Crowd Insights" })).toBeVisible();

  const results = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();

  expect(results.violations).toEqual([]);
});

test("dashboard has no critical automated accessibility violations and supports keyboard filters", async ({
  page,
}) => {
  await installApiMock(page, { authenticated: true });
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Dashboard" })).toBeVisible();

  await page.getByRole("combobox", { name: "Interval" }).focus();
  await page.keyboard.press("ArrowDown");
  await page.keyboard.press("Enter");
  await page.getByRole("button", { name: "Apply filters" }).focus();
  await page.keyboard.press("Enter");
  await expect(page.getByText("Interval: Weekly")).toBeVisible();

  const results = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();

  expect(results.violations).toEqual([]);
});
