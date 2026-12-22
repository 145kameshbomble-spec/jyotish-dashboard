const { chromium } = require("playwright");
const { AxeBuilder } = require("@axe-core/playwright");
const { ok, run, shotPath, BASE_URL } = require("./harness");

run("dashboard", async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1400, height: 1200 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  page.on("pageerror", (e) => errors.push("pageerror: " + e.message));

  await page.goto(`${BASE_URL}/`, { waitUntil: "networkidle" });

  // --- keyboard: skip link is the first stop -------------------------------
  await page.keyboard.press("Tab");
  const first = await page.evaluate(() => ({
    text: document.activeElement.textContent, href: document.activeElement.getAttribute("href"),
  }));
  ok("skip link is first keyboard stop", first.href === "#main-content");

  // --- signed-out: privacy page reachable ----------------------------------
  await page.getByRole("button", { name: "Privacy" }).click();
  const privacyShown = await page.waitForSelector("text=without an account", { timeout: 30000 })
    .then(() => true).catch(() => false);
  ok("privacy page without an account", privacyShown);

  // --- chart ----------------------------------------------------------------
  await page.getByLabel("Place").fill("Delhi");
  await page.waitForSelector("button:has-text('New Delhi')", { timeout: 30000 });
  await page.locator("button", { hasText: "New Delhi" }).first().click();
  await page.getByRole("button", { name: "Calculate chart" }).click();
  await page.waitForSelector("text=Life Areas", { timeout: 30000 });
  ok("chart renders", await page.locator("text=Life Areas").count() > 0);

  // --- every tab opens without crashing ------------------------------------
  // Planets, Strength, Panchang, Rectify, Numerology and KP live behind Detailed mode,
  // so switch to it before walking every tab.
  await page.getByRole("button", { name: "Detailed", exact: true }).click();
  await page.waitForTimeout(400);
  ok("Detailed mode reveals the expert tabs",
     await page.getByRole("button", { name: "Planets", exact: true }).count() === 1);

  const tabs = ["Overview", "Charts", "Planets", "Strength", "Dasha", "Panchang",
                "Life Areas", "Yogas & Doshas", "Remedies", "Today", "This Month",
                "Year Ahead", "Sade Sati", "Numerology", "Matching", "Rectify Time",
                "Report", "KP", "Ask Your Chart"];
  for (const name of tabs) {
    const before = errors.length;
    await page.getByRole("button", { name, exact: true }).click();
    await page.waitForTimeout(600);
    // forecast tabs fetch on open - wait for the loading state to clear
    for (let i = 0; i < 25; i++) {
      const txt = await page.locator("main").innerText();
      if (!/Loading|Calculating|waking up/i.test(txt)) break;
      await page.waitForTimeout(1000);
    }
    const bodyLen = (await page.locator("main").innerText()).length;
    ok(`tab "${name}" renders (${bodyLen} chars)`, bodyLen > 300 && errors.length === before);
  }

  // --- KP detail ------------------------------------------------------------
  await page.getByRole("button", { name: "KP", exact: true }).click();
  await page.waitForSelector("text=Cusps (Placidus)", { timeout: 25000 });
  ok("KP has 12 cusps", await page.locator("table").first().locator("tbody tr").count() === 12);
  ok("KP ruling planets shown", await page.locator("text=Ruling planets").count() > 0);

  // --- Ask: answer, refusal, out of scope -----------------------------------
  await page.getByRole("button", { name: "Ask Your Chart", exact: true }).click();
  await page.waitForSelector("#ask-input", { timeout: 20000 });
  const askCases = [
    ["What does my chart say about career?", "Based on"],
    ["How long will I live?", "I do not answer questions about lifespan"],
    ["Should I stop my medication?", "doctor"],
    ["What is the capital of France?", "Nothing in this chart"],
  ];
  for (const [q, expect] of askCases) {
    await page.fill("#ask-input", q);
    await page.getByRole("button", { name: "Ask", exact: true }).click();
    // the answer lands as a new card titled with the question; wait for it, not a timer
    await page.waitForSelector(`h3:text-is(${JSON.stringify(q)})`, { timeout: 60000 })
      .catch(() => page.waitForTimeout(20000));
    const text = await page.locator("main").innerText();
    ok(`ask "${q.slice(0, 32)}" -> ${expect}`, text.toLowerCase().includes(expect.toLowerCase()));
  }
  await page.screenshot({ path: shotPath("40_final_ask.png") });

  // --- accounts: only when this deployment serves them -----------------------
  // Accounts default to off (see backend/accounts/service.py). When they are off the
  // tab must not appear at all - offering a sign-in that cannot work is its own bug.
  const accountsOn = await page.getByRole("button", { name: "Account", exact: true }).count() > 0;
  if (!accountsOn) {
    ok("Account tab correctly absent while accounts are disabled", true);
  } else {
  await page.getByRole("button", { name: "Account", exact: true }).click();
  await page.getByLabel("Email address").fill("reviewer@example.com");
  await page.getByRole("button", { name: "Email me a sign-in link" }).click();
  await page.waitForSelector("text=Use it now", { timeout: 20000 });
  await page.getByRole("button", { name: "Use it now" }).click();
  await page.waitForSelector("text=Signed in as", { timeout: 20000 });
  ok("magic-link sign-in", true);
  await page.getByRole("button", { name: "Save current chart as a profile" }).click();
  await page.waitForTimeout(1500);
  ok("profile saved and listed", await page.locator("text=Saved profiles").count() > 0);
  // export is a client-side download of the JSON the API returns
  const exportResponse = page.waitForResponse((r) => r.url().includes("/api/account/export"), { timeout: 30000 });
  await page.getByRole("button", { name: "Export everything (JSON)" }).click();
  ok("export returns 200", (await exportResponse).status() === 200);

  // deletion is deliberately two-step: it must not be reachable by one stray click
  await page.getByRole("button", { name: "Delete everything", exact: true }).click();
  await page.waitForTimeout(300);
  ok("delete asks for confirmation first",
     await page.locator("text=removes your account and all profiles permanently").count() > 0);
  await page.getByRole("button", { name: "Yes, delete it all", exact: true }).click();
  await page.waitForSelector("text=Email me a sign-in link", { timeout: 30000 });
  ok("delete returns to signed out", true);
  await page.screenshot({ path: shotPath("41_final_account.png") });
  }

  // --- Hindi ----------------------------------------------------------------
  await page.getByRole("button", { name: "हिंदी" }).click();
  await page.waitForTimeout(600);
  await page.getByRole("button", { name: "जीवन-क्षेत्र", exact: true }).click();
  await page.waitForTimeout(1200);
  const hiText = await page.locator("main").innerText();
  ok("Hindi UI switches", /[\u0900-\u097F]/.test(hiText) && !/Life Areas/.test(hiText));
  await page.screenshot({ path: shotPath("42_final_hindi.png") });

  // --- accessibility --------------------------------------------------------
  await page.getByRole("button", { name: "English" }).click();
  await page.waitForTimeout(500);
  const axe = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
  ok(`axe: ${axe.violations.length} WCAG A/AA violations`, axe.violations.length === 0);
  for (const v of axe.violations) console.log(`   [${v.impact}] ${v.id}: ${v.help} (${v.nodes.length})`);

  console.log("\nconsole/page errors:", errors.length ? errors : "none");
  await browser.close();
});
