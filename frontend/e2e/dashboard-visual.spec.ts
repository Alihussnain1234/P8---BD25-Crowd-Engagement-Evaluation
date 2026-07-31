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
      total_footfall: {
        total: 1000,
        mean: 250,
        median: 250,
        minimum: 100,
        maximum: 400,
      },
      average_footfall: {
        total: 1000,
        mean: 250,
        median: 250,
        minimum: 100,
        maximum: 400,
      },
      total_visiting: {
        total: 600,
        mean: 150,
        median: 150,
        minimum: 60,
        maximum: 240,
      },
      total_passing_through: {
        total: 400,
        mean: 100,
        median: 100,
        minimum: 40,
        maximum: 160,
      },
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
      meta,
      items: [
        {
          day: "Monday",
          record_count: 2,
          total_footfall: 500,
          mean_footfall: 250,
          median_footfall: 250,
        },
        {
          day: "Tuesday",
          record_count: 2,
          total_footfall: 500,
          mean_footfall: 250,
          median_footfall: 250,
        },
      ],
    };
  }
  if (pathname.endsWith("/event-vs-non-event")) {
    return {
      meta,
      event: {
        record_count: 2,
        mean: 200,
        median: 200,
        total_visiting_mean: 120,
        total_visiting_median: 120,
        total_passing_through_mean: 80,
        total_passing_through_median: 80,
      },
      baseline: {
        record_count: 2,
        mean: 300,
        median: 300,
        total_visiting_mean: 180,
        total_visiting_median: 180,
        total_passing_through_mean: 120,
        total_passing_through_median: 120,
      },
      absolute_difference: -100,
      percentage_difference: -33.3333,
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
      items: [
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
  return {
    meta,
    highest: [
      {
        period: "2024-01-04",
        record_count: 1,
        total_footfall: 400,
        mean_footfall: 400,
        median_footfall: 400,
      },
    ],
    lowest: [],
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
    if (url.pathname.startsWith("/api/v1/analytics/")) {
      await route.fulfill({ json: analyticsPayload(url.pathname) });
      return;
    }
    await route.fulfill({ status: 404, json: { detail: "Not found" } });
  });
});

for (const viewport of [
  { name: "desktop", width: 1440, height: 900 },
  { name: "tablet", width: 1024, height: 768 },
  { name: "mobile", width: 390, height: 844 },
]) {
  test(`dashboard fits ${viewport.name}`, async ({ page }) => {
    await page.setViewportSize({
      width: viewport.width,
      height: viewport.height,
    });
    await page.goto("http://127.0.0.1:5173/");
    await expect(page.getByRole("heading", { name: "Dashboard" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Footfall over time" })).toBeVisible();

    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth - window.innerWidth,
    );
    expect(overflow).toBeLessThanOrEqual(2);

    const chartBoxes = await page
      .locator("[data-testid='responsive-chart-container']")
      .evaluateAll((nodes) =>
        nodes.map((node) => {
          const box = node.getBoundingClientRect();
          return { height: box.height, width: box.width };
        }),
      );
    expect(chartBoxes.length).toBe(5);
    for (const box of chartBoxes) {
      expect(box.width).toBeGreaterThan(250);
      expect(box.height).toBeGreaterThan(250);
    }

    await page.screenshot({
      fullPage: true,
      path: `test-results/dashboard-${viewport.name}.png`,
    });
  });
}
