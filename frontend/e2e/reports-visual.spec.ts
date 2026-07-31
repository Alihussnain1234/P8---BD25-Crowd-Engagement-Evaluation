import { expect, test } from "@playwright/test";

const user = {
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
  record_count: 4,
  warnings: [],
};

function analyticsPayload(pathname: string) {
  if (pathname.endsWith("/summary")) {
    return {
      meta,
      total_footfall: { total: 1000, mean: 250, median: 250, minimum: 100, maximum: 400 },
      average_footfall: { total: 1000, mean: 250, median: 250, minimum: 100, maximum: 400 },
      total_visiting: { total: 600, mean: 150, median: 150, minimum: 60, maximum: 240 },
      total_passing_through: { total: 400, mean: 100, median: 100, minimum: 40, maximum: 160 },
      event_record_count: 2,
      non_event_record_count: 2,
    };
  }
  if (pathname.endsWith("/time-series")) {
    return {
      meta,
      total_items: 4,
      items: [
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
          total_footfall: 200,
          mean_footfall: 200,
          median_footfall: 200,
        },
        {
          period: "2024-01-03",
          record_count: 1,
          total_footfall: 300,
          mean_footfall: 300,
          median_footfall: 300,
        },
        {
          period: "2024-01-04",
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
      meta,
      total_items: 2,
      items: [
        { period: "2024-01-01", record_count: 1, total_visiting: 60, total_passing_through: 40 },
        { period: "2024-01-02", record_count: 1, total_visiting: 240, total_passing_through: 160 },
      ],
    };
  }
  if (pathname.endsWith("/data-quality-summary")) {
    return {
      meta,
      validation_status_counts: { accepted: 3, accepted_with_warnings: 1 },
      issue_severity_counts: { warning: 1 },
      issue_rule_counts: { "VAL-012": 1 },
      datasets_in_scope: 1,
    };
  }
  return { meta, items: [] };
}

function recordsPayload() {
  return {
    total_items: 2,
    total_pages: 1,
    page: 1,
    page_size: 10,
    applied_filters: meta.applied_filters,
    items: [
      {
        id: "33333333-3333-3333-3333-333333333331",
        dataset_id: "22222222-2222-2222-2222-222222222222",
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
        dataset_id: "22222222-2222-2222-2222-222222222222",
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
        import_issues: [],
      },
    ],
  };
}

test.beforeEach(async ({ page }) => {
  await page.route("http://127.0.0.1:8000/api/v1/**", async (route) => {
    const url = new URL(route.request().url());
    if (url.pathname === "/api/v1/auth/me") {
      await route.fulfill({ json: { user } });
      return;
    }
    if (url.pathname === "/api/v1/datasets") {
      await route.fulfill({ json: { items: [] } });
      return;
    }
    if (url.pathname === "/api/v1/records") {
      await route.fulfill({ json: recordsPayload() });
      return;
    }
    if (url.pathname.startsWith("/api/v1/analytics/")) {
      await route.fulfill({ json: analyticsPayload(url.pathname) });
      return;
    }
    await route.fulfill({ status: 404, json: { detail: "Not found" } });
  });
});

test("report preview and print layout avoid clipping", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 1200 });
  await page.goto("http://127.0.0.1:5173/reports");
  await page.getByRole("button", { name: "Preview report" }).click();
  await expect(page.getByRole("heading", { name: "Summary Statistics" })).toBeVisible();
  await expect(page.getByText("Confidentiality notice")).toBeVisible();

  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - window.innerWidth,
  );
  expect(overflow).toBeLessThanOrEqual(2);

  const chartBoxes = await page
    .locator("[data-testid='report-chart-container']")
    .evaluateAll((nodes) =>
      nodes.map((node) => {
        const box = node.getBoundingClientRect();
        return { height: box.height, width: box.width };
      }),
    );
  expect(chartBoxes).toHaveLength(2);
  for (const box of chartBoxes) {
    expect(box.width).toBeGreaterThan(250);
    expect(box.height).toBeGreaterThan(240);
  }

  await page.screenshot({ fullPage: true, path: "test-results/reports-preview-desktop.png" });
  await page.emulateMedia({ media: "print" });
  await expect(page.locator(".no-print")).toBeHidden();
  await expect(page.getByText("Methodology Note")).toBeVisible();
  await page.screenshot({ fullPage: true, path: "test-results/reports-print-desktop.png" });
});
