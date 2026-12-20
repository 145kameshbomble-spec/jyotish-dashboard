const { chromium } = require("playwright");
const { AxeBuilder } = require("@axe-core/playwright");
const { ok, run, shotPath, BASE_URL } = require("./harness");

run("legal-pages", async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 1400 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  page.on("pageerror", (e) => errors.push("pageerror: " + e.message));

  // --- footer present on the dashboard itself ------------------------------
  await page.goto(`${BASE_URL}/`, { waitUntil: "networkidle" });
  const footer = page.locator("footer");
  ok("footer on the dashboard", await footer.count() === 1);
  const footerText = await footer.innerText();
  ok("footer names the licence", /AGPL-3\.0/.test(footerText));
  ok("footer offers source code", /Source code/i.test(footerText));
  ok("footer links About/Privacy/Terms",
     /About/.test(footerText) && /Privacy Policy/.test(footerText) && /Terms/.test(footerText));

  // --- /about ---------------------------------------------------------------
  await page.getByRole("link", { name: "About", exact: true }).click();
  await page.waitForURL("**/about");
  const about = await page.locator("main").innerText();
  ok("/about states AGPL-3.0", /GNU Affero General Public License/.test(about));
  ok("/about credits Swiss Ephemeris under AGPL",
     /Swiss Ephemeris/.test(about) && /Astrodienst/.test(about) && /AGPL/.test(about));
  ok("/about states non-commercial", /no advertising/i.test(about) && /no paid tier/i.test(about));
  ok("/about flags the missing source URL", /repository URL/i.test(about));
  await page.screenshot({ path: shotPath("50_about.png"), fullPage: true });

  // --- /privacy -------------------------------------------------------------
  await page.getByRole("link", { name: "Privacy Policy" }).first().click();
  await page.waitForURL("**/privacy");
  const privacy = await page.locator("main").innerText();
  ok("/privacy: works without an account", /without an account/i.test(privacy));
  ok("/privacy: says what is stored", /What is stored if you do sign in/i.test(privacy));
  ok("/privacy: says what is never stored", /What is never stored/i.test(privacy));
  ok("/privacy: encryption stated", /encrypt/i.test(privacy));
  ok("/privacy: no trackers stated", /no third-party analytics|No trackers/i.test(privacy));
  ok("/privacy: export and delete", /export/i.test(privacy) && /delete/i.test(privacy));
  ok("/privacy: browser storage explained", /local storage/i.test(privacy));
  await page.screenshot({ path: shotPath("51_privacy.png"), fullPage: true });

  // --- /terms ---------------------------------------------------------------
  await page.getByRole("link", { name: "Terms & Disclaimer" }).first().click();
  await page.waitForURL("**/terms");
  const terms = await page.locator("main").innerText();
  ok("/terms: guidance not certainty", /guidance, not certainty/i.test(terms));
  ok("/terms: not a prediction of fact", /not a prediction of fact/i.test(terms));
  ok("/terms: health -> doctor", /qualified doctor/i.test(terms));
  ok("/terms: legal -> lawyer", /lawyer/i.test(terms));
  ok("/terms: money -> financial professional", /financial professional/i.test(terms));
  ok("/terms: no warranty", /without warranty/i.test(terms));
  await page.screenshot({ path: shotPath("52_terms.png"), fullPage: true });

  // --- language carries across pages ----------------------------------------
  await page.getByRole("button", { name: "हिंदी" }).click();
  await page.waitForTimeout(500);
  const hiTerms = await page.locator("main").innerText();
  ok("/terms switches to Hindi", /[\u0900-\u097F]/.test(hiTerms) && !/guidance, not certainty/i.test(hiTerms));
  await page.goto(`${BASE_URL}/about`, { waitUntil: "networkidle" });
  await page.waitForTimeout(600);
  const hiAbout = await page.locator("main").innerText();
  ok("language persists to /about", /[\u0900-\u097F]/.test(hiAbout));
  await page.goto(`${BASE_URL}/`, { waitUntil: "networkidle" });
  await page.waitForTimeout(600);
  ok("language persists to the dashboard",
     /[\u0900-\u097F]/.test(await page.locator("header").innerText()));
  await page.screenshot({ path: shotPath("53_hindi_about.png"), fullPage: true });

  // back to English for the audit
  await page.getByRole("button", { name: "English" }).first().click();
  await page.waitForTimeout(500);

  // --- accessibility on each new page ---------------------------------------
  for (const path of ["/about", "/privacy", "/terms"]) {
    await page.goto(`${BASE_URL}${path}`, { waitUntil: "networkidle" });
    const axe = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
    ok(`axe ${path}: ${axe.violations.length} violations`, axe.violations.length === 0);
    for (const v of axe.violations) console.log(`     [${v.impact}] ${v.id}: ${v.help}`);
  }

  console.log("\nconsole/page errors:", errors.length ? errors : "none");
  await browser.close();
});
