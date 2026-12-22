/**
 * Changing the birth details must never leave the previous chart on screen.
 *
 * Reported from the live site: the form read 26-01-2002 while the cards still showed
 * the Capricorn/Dhanishtha result from a 2001 calculation, because the new request was
 * still in flight behind a cold Render instance. Nothing on screen said the two
 * disagreed, so the app looked like it was giving a wrong answer for the details the
 * user was looking at.
 *
 * The API is deliberately slowed here to hold the page in that window long enough to
 * inspect it.
 */

const { chromium } = require("playwright");
const { ok, run, shotPath, BASE_URL } = require("./harness");

run("stale-results", async () => {
  const browser = await chromium.launch();
  const page = await (await browser.newContext({ viewport: { width: 1400, height: 1000 } })).newPage();

  // First chart: 2001, which gives a Capricorn moon in Dhanishtha.
  await page.goto(`${BASE_URL}/`, { waitUntil: "networkidle" });
  await page.locator('input[name="date"]').fill("2001-01-26");
  await page.locator('input[name="time"]').fill("05:05");
  await page.getByLabel("Place").fill("Nagpur");
  await page.waitForSelector("button:has-text('Nagpur')", { timeout: 30000 });
  await page.locator("button", { hasText: "Nagpur" }).first().click();
  await page.getByRole("button", { name: "Calculate chart" }).click();
  await page.waitForSelector("text=Capricorn", { timeout: 60000 });
  ok("first chart (2001) shows Capricorn", true);

  // Now make the API slow, so the next calculation stays pending and we can look.
  await page.route("**/api/chart", async (route) => {
    await new Promise((r) => setTimeout(r, 6000));
    await route.continue();
  });

  // Second chart: 2002, which gives a Gemini moon.
  await page.locator('input[name="date"]').fill("2002-01-26");
  await page.getByRole("button", { name: "Calculate chart" }).click();
  await page.waitForTimeout(2000); // mid-flight: the old result must already be gone

  const midFlight = await page.locator("#main-content").innerText();
  ok("the previous chart is cleared while recalculating", !/Capricorn|Dhanishtha/.test(midFlight));
  ok("and it says what it is doing", /Calculating your chart/i.test(midFlight));
  await page.screenshot({ path: shotPath("80_recalculating.png") });

  // And the finished result is the new one.
  await page.waitForSelector("text=Gemini", { timeout: 60000 });
  const settled = await page.locator("#main-content").innerText();
  ok("the new chart (2002) shows Gemini", /Gemini/.test(settled));
  ok("no trace of the old chart remains", !/Capricorn|Dhanishtha/.test(settled));

  await browser.close();
});
