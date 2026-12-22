/**
 * What happens when the frontend is newer than the backend.
 *
 * The two halves deploy independently, so after every release there is a window where
 * the live page is talking to an API that has not caught up. This happened for real:
 * the frontend shipped expecting `plain_summary` while the backend was still two
 * commits behind. It degraded only because that one read happened to be guarded.
 *
 * Here the API response is intercepted and fields are deleted before the page sees
 * them, simulating an older backend. The page must still render - degraded is fine,
 * blank is not.
 */

const { chromium } = require("playwright");
const { ok, run, shotPath, BASE_URL } = require("./harness");

const API = process.env.E2E_API_URL || "http://127.0.0.1:8010";

/** Fields a newer frontend might read before an older backend serves them. */
const OPTIONAL = [
  "plain_summary",
  "birth_time_sensitivity",
  "life_areas",
  "remedies",
  "yogas",
  "doshas",
];

function strip(payload, field) {
  const copy = JSON.parse(JSON.stringify(payload));
  delete copy[field];
  return copy;
}

run("degradation", async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 1000 } });

  for (const field of [null, ...OPTIONAL]) {
    const page = await ctx.newPage();
    const crashes = [];
    page.on("pageerror", (e) => crashes.push(e.message));

    // Intercept the chart response and remove the field, as an older backend would.
    await page.route("**/api/chart", async (route) => {
      const response = await route.fetch();
      let body = await response.json();
      if (field) body = strip(body, field);
      await route.fulfill({ response, body: JSON.stringify(body) });
    });

    await page.goto(`${BASE_URL}/`, { waitUntil: "networkidle" });
    await page.getByLabel("Place").fill("Nagpur");
    await page.waitForSelector("button:has-text('Nagpur')", { timeout: 30000 });
    await page.locator("button", { hasText: "Nagpur" }).first().click();
    await page.getByRole("button", { name: "Calculate chart" }).click();

    // Something must render - the tab bar is the minimum sign of life.
    const rendered = await page
      .waitForSelector("nav button", { timeout: 45000 })
      .then(() => true)
      .catch(() => false);

    const label = field ? `without "${field}"` : "with the full response";
    ok(`page renders ${label}`, rendered);
    ok(`no uncaught crash ${label}${crashes.length ? ": " + crashes[0].slice(0, 90) : ""}`,
       crashes.length === 0);

    if (rendered && field === "plain_summary") {
      // the specific case that nearly shipped broken
      // wait for the cards rather than racing the render
      const cardsShown = await page.waitForSelector("text=Rising sign", { timeout: 20000 })
        .then(() => true).catch(() => false);
      ok("falls back to the cards when the summary is absent", cardsShown);
      const main = await page.locator("#main-content").innerText();
      ok("the fallback period is not the birth period",
         !/Current period[\s\S]{0,80}Ketu/.test(main) || /until/.test(main));
      await page.screenshot({ path: shotPath("70_no_summary.png") });
    }
    await page.close();
  }

  await browser.close();
});
