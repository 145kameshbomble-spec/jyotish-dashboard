"use client";

import { useEffect, useMemo, useState } from "react";
import { NextIntlClientProvider, useTranslations } from "next-intl";
import en from "../messages/en.json";
import hi from "../messages/hi.json";
import { ChartGrid } from "../components/ChartGrid";
import { MatchingPanel, NumerologyPanel, RectificationPanel, ReportView } from "../components/Phase4";
import { AccountPanel, AskPanel, KpPanel, PrivacyPage } from "../components/Phase5";
import { pick, pickList } from "../components/bilingual";
import { SiteFooter, readStoredLocale, storeLocale } from "../components/SiteChrome";
import { PlainOverview } from "../components/PlainLanguage";

const API = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

// Render's free plan spins the backend down after inactivity; the first request can
// take 30-60s to get a response while it wakes up. Rather than surface that as an
// error, keep retrying quietly and let the caller show a friendly "waking up" message.
async function fetchWithWakeRetry(url: string, options: RequestInit, onWaking: () => void): Promise<Response> {
  const start = Date.now();
  const maxWaitMs = 90000;
  const perAttemptTimeoutMs = 10000;
  const retryDelayMs = 3000;
  let wakingShown = false;

  for (;;) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), perAttemptTimeoutMs);
    try {
      const res = await fetch(url, { ...options, signal: controller.signal });
      clearTimeout(timer);
      if (res.status >= 500 && Date.now() - start < maxWaitMs) {
        if (!wakingShown) { onWaking(); wakingShown = true; }
        await new Promise((resolve) => setTimeout(resolve, retryDelayMs));
        continue;
      }
      return res;
    } catch (err) {
      clearTimeout(timer);
      if (Date.now() - start >= maxWaitMs) throw err;
      if (!wakingShown) { onWaking(); wakingShown = true; }
      await new Promise((resolve) => setTimeout(resolve, retryDelayMs));
    }
  }
}

function Dashboard({ locale, setLocale }: { locale: "en" | "hi"; setLocale: (locale: "en" | "hi") => void }) {
  const t = useTranslations();
  const [tab, setTab] = useState("overview");
  const [detailed, setDetailed] = useState(false);
  const [chartStyle, setChartStyle] = useState<"north" | "south">("north");
  const [varga, setVarga] = useState("D1");
  const [places, setPlaces] = useState<any[]>([]);
  const [place, setPlace] = useState<any>(null);
  const [placeQuery, setPlaceQuery] = useState("Delhi");
  const [chart, setChart] = useState<any>(null);
  const [birthRequest, setBirthRequest] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [waking, setWaking] = useState(false);
  const [showHowWeWork, setShowHowWeWork] = useState(false);
  const [monthlyForecast, setMonthlyForecast] = useState<any>(null);
  const [dailyForecast, setDailyForecast] = useState<any>(null);
  const [sadeSati, setSadeSati] = useState<any>(null);
  const [forecastLoading, setForecastLoading] = useState(false);
  const [rectification, setRectification] = useState<any>(null);
  const [eventTypes, setEventTypes] = useState<any[]>([]);
  const [matching, setMatching] = useState<any>(null);
  const [numerology, setNumerology] = useState<any>(null);
  const [kpReport, setKpReport] = useState<any>(null);

  useEffect(() => {
    const timer = setTimeout(async () => {
      if (placeQuery.length < 2) return;
      try {
        const res = await fetchWithWakeRetry(`${API}/api/places?q=${encodeURIComponent(placeQuery)}&limit=8`, {}, () => setWaking(true));
        setWaking(false);
        if (res.ok) setPlaces((await res.json()).places || []);
      } catch {
        setWaking(false); // background search; fail silently rather than blocking the form
      }
    }, 250);
    return () => clearTimeout(timer);
  }, [placeQuery]);

  async function calculate() {
    setLoading(true); setError(""); setWaking(false);
    // Clear the previous chart before fetching the new one. Leaving it on screen meant
    // that changing the birth date and pressing Calculate kept showing the OLD chart,
    // with nothing saying so, for as long as the request took - and on a cold Render
    // instance that is 30-60 seconds. It reads as the app giving a wrong answer for the
    // details currently on screen, which is worse than showing nothing at all.
    setChart(null); setBirthRequest(null);
    setMonthlyForecast(null); setDailyForecast(null); setSadeSati(null);
    setRectification(null); setMatching(null); setNumerology(null); setKpReport(null);
    try {
      const form = new FormData(document.querySelector("form") as HTMLFormElement);
      const lat = place?.latitude ?? 28.6139;
      const lon = place?.longitude ?? 77.209;
      const timezone = place?.timezone ?? "Asia/Kolkata";
      const body = {
        name: String(form.get("name") || "Birth Chart"),
        date_of_birth: String(form.get("date") || "2000-02-29"),
        time_of_birth: String(form.get("time") || "06:45"),
        time_uncertain_minutes: Number(form.get("uncertain") || 0),
        latitude: lat, longitude: lon, timezone, place_name: place?.name,
        ayanamsa: String(form.get("ayanamsa") || "lahiri"),
        node_type: String(form.get("node") || "mean"), chart_style: chartStyle,
        language: locale,
      };
      const res = await fetchWithWakeRetry(`${API}/api/chart`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      }, () => setWaking(true));
      setWaking(false);
      if (!res.ok) throw new Error((await res.json()).detail || "Unable to calculate chart");
      setChart(await res.json());
      setBirthRequest(body);
      setMonthlyForecast(null); setDailyForecast(null); setSadeSati(null);
      setRectification(null); setMatching(null); setNumerology(null); setKpReport(null);
    } catch (e: any) { setError(e.message); }
    setWaking(false);
    setLoading(false);
  }

  async function loadForecast(kind: "monthly" | "daily" | "sade-sati", extra: Record<string, any>, setter: (v: any) => void) {
    if (!birthRequest) return;
    setForecastLoading(true);
    try {
      const res = await fetchWithWakeRetry(`${API}/api/forecast/${kind}`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...birthRequest, ...extra }),
      }, () => setWaking(true));
      setWaking(false);
      if (res.ok) setter(await res.json());
    } catch { /* surfaced implicitly: the relevant tab just stays in its loading state */ }
    setForecastLoading(false);
  }

  async function postJson(path: string, body: any, setter: (v: any) => void) {
    setForecastLoading(true);
    try {
      const res = await fetchWithWakeRetry(`${API}${path}`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
      }, () => setWaking(true));
      setWaking(false);
      if (res.ok) setter(await res.json());
      else setError((await res.json()).detail || "Request failed");
    } catch (e: any) { setError(e.message); }
    setForecastLoading(false);
  }

  useEffect(() => {
    if (!birthRequest) return;
    if (tab === "rectify" && eventTypes.length === 0) {
      fetchWithWakeRetry(`${API}/api/rectify/event-types`, {}, () => setWaking(true))
        .then(async (res) => { if (res.ok) setEventTypes((await res.json()).event_types); })
        .catch(() => { /* the panel falls back to an empty picker */ });
    }
    if (tab === "numerology" && !numerology) {
      postJson("/api/numerology", { name: birthRequest.name, date_of_birth: birthRequest.date_of_birth }, setNumerology);
    }
    if (tab === "report" && !monthlyForecast) loadForecast("monthly", { months: 12 }, setMonthlyForecast);
    if (tab === "kp" && !kpReport) postJson("/api/kp/chart", birthRequest, setKpReport);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tab, birthRequest]);

  useEffect(() => {
    if (!birthRequest) return;
    // "This Month" and "Year Ahead" share one 12-month fetch: the forecast starts at the
    // first of the current month, so this month is simply its first entry. Fetching
    // different month counts per tab meant whichever tab opened first won, leaving the
    // other with the wrong range.
    if ((tab === "year_ahead" || tab === "this_month") && !monthlyForecast) loadForecast("monthly", { months: 12 }, setMonthlyForecast);
    if (tab === "today" && !dailyForecast) loadForecast("daily", {}, setDailyForecast);
    if (tab === "sade_sati" && !sadeSati) loadForecast("sade-sati", { horizon_years: 100 }, setSadeSati);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tab, birthRequest]);

  // Warm the forecast while the reader is still on the Overview. It is the slowest
  // endpoint and four tabs want it, so fetching it on tab-open meant every one of them
  // paid the full wait. Deliberately not shown as loading: nothing on screen is
  // waiting for it, and if it fails the tab that needs it will simply fetch again.
  useEffect(() => {
    if (!birthRequest || monthlyForecast) return;
    const timer = setTimeout(() => {
      fetchWithWakeRetry(`${API}/api/forecast/monthly`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...birthRequest, months: 12 }),
      }, () => {})
        .then(async (res) => { if (res.ok) setMonthlyForecast(await res.json()); })
        .catch(() => { /* the tab will fetch it itself */ });
    }, 400);  // let the chart render first
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [birthRequest]);

  // Accounts are optional and off unless the deployment enables them. The backend is
  // authoritative (its account routes 404 when disabled); this just avoids offering a
  // sign-in that cannot work. Defaults to off so a deployment that sets nothing shows
  // no account surface at all.
  const accountsEnabled = process.env.NEXT_PUBLIC_ACCOUNTS_ENABLED === "true";

  // Ordered by what someone actually came for. The technical pages used to come first,
  // so the seventh tab was the only one answering "what does my chart say about my life".
  const SIMPLE_TABS = ["overview", "life_areas", "today", "this_month", "year_ahead",
                       "charts", "dasha", "sade_sati", "remedies", "yogas", "matching",
                       "report", "ask"] as const;
  // Everything above plus the pages that assume the vocabulary.
  const EXPERT_TABS = ["planets", "strength", "panchang", "rectify", "numerology", "kp"] as const;

  const tabs = ([...SIMPLE_TABS, ...(detailed ? EXPERT_TABS : []), "account", "privacy"] as const)
    .filter((name) => accountsEnabled || name !== "account");

  // Switching to Simple while on an expert tab would leave the page blank.
  useEffect(() => {
    if (!detailed && (EXPERT_TABS as readonly string[]).includes(tab)) setTab("overview");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [detailed]);

  return (
    <main className="min-h-screen bg-[radial-gradient(circle_at_top,_#1e1b4b_0,_#080d1a_42%)]">
      {/* First focusable element on the page, so keyboard users can jump past the
          birth form straight to whichever tab they opened. Lives here rather than in
          layout.tsx so it follows the language toggle. */}
      <a href="#main-content" className="skip-link">{t("labels.skipToContent")}</a>
      <header className="no-print border-b border-violet-300/10 px-4 py-5 sm:px-8">
        <div className="mx-auto flex max-w-7xl items-center justify-between">
          <div><h1 className="text-xl font-semibold text-violet-100">✦ {t("app.title")}</h1><p className="text-sm text-slate-400">{t("app.subtitle")}</p></div>
          <div className="flex items-center gap-2">
            <button onClick={() => setShowHowWeWork((v) => !v)} className="rounded-full border border-violet-400/30 px-4 py-2 text-sm text-violet-100">{showHowWeWork ? t("nav.back") : t("nav.howWeWork")}</button>
            <button onClick={() => setLocale(locale === "en" ? "hi" : "en")} className="rounded-full border border-violet-400/30 px-4 py-2 text-sm text-violet-100">{locale === "en" ? "हिंदी" : "English"}</button>
          </div>
        </div>
      </header>

      {showHowWeWork ? <div className="mx-auto max-w-4xl px-4 py-6 sm:px-8"><HowWeWork locale={locale} /></div> : <div className="mx-auto grid max-w-7xl gap-6 px-4 py-6 lg:grid-cols-[340px_1fr] sm:px-8">
        <aside className="no-print h-fit rounded-2xl border border-violet-300/10 bg-slate-950/70 p-5 shadow-2xl">
          <form onSubmit={(e) => { e.preventDefault(); calculate(); }} className="space-y-4">
            <label className="block text-sm text-slate-300">{t("form.name")}<input name="name" defaultValue="Birth Chart" className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2" /></label>
            <div className="grid grid-cols-2 gap-3"><label className="text-sm text-slate-300">{t("form.date")}<input name="date" type="date" defaultValue="2000-02-29" className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2" /></label><label className="text-sm text-slate-300">{t("form.time")}<input name="time" type="time" defaultValue="06:45" className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2" /></label></div>
            <label className="block text-sm text-slate-300">{t("form.place")}<input value={placeQuery} onChange={(e) => setPlaceQuery(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2" />
              {places.length > 0 && <div className="mt-2 max-h-40 overflow-auto rounded-lg border border-slate-700 bg-slate-900">{places.map((p, i) => <button type="button" key={i} onClick={() => { setPlace(p); setPlaceQuery(p.name); setPlaces([]); }} className="block w-full px-3 py-2 text-left text-sm hover:bg-violet-500/10">{p.name}, {p.country_code} · {p.timezone}</button>)}</div>}</label>
            {place && <p className="text-xs text-emerald-300">{t("form.timezone")}: {place.timezone}</p>}

            {/* Ayanamsa, node type and time uncertainty are real settings a jyotishi may
                want, but they are jargon to everyone else and their defaults are already
                the standard answer. Collapsed rather than removed: the inputs stay in the
                form (and so stay in FormData) whether or not this is open. */}
            <details className="rounded-lg border border-slate-800 bg-slate-900/40 px-3 py-2">
              <summary className="cursor-pointer text-sm text-slate-400">{t("form.advanced")}</summary>
              <div className="mt-3 space-y-3">
                <p className="text-xs text-slate-500">{t("form.advancedHint")}</p>
                <label className="block text-sm text-slate-300">{t("form.uncertain")}
                  <input name="uncertain" type="number" min="0" max="180" defaultValue="0" className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2" />
                  <span className="mt-1 block text-xs text-slate-500">{t("form.uncertainHelp")}</span></label>
                <label className="block text-sm text-slate-300">{t("form.ayanamsa")}
                  <select name="ayanamsa" className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2"><option value="lahiri">Lahiri</option><option value="raman">Raman</option><option value="kp">KP</option><option value="true_chitrapaksha">True Chitrapaksha</option></select>
                  <span className="mt-1 block text-xs text-slate-500">{t("form.ayanamsaHelp")}</span></label>
                <label className="block text-sm text-slate-300">{t("form.node")}
                  <select name="node" className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2"><option value="mean">Mean</option><option value="true">True</option></select>
                  <span className="mt-1 block text-xs text-slate-500">{t("form.nodeHelp")}</span></label>
              </div>
            </details>

            <button disabled={loading} className="w-full rounded-lg bg-violet-600 px-4 py-3 font-medium text-white hover:bg-violet-500 disabled:bg-violet-900 disabled:text-violet-200 disabled:cursor-not-allowed">{loading ? "…" : t("form.calculate")}</button>
            {waking && <p className="text-sm text-sky-300">{t("form.waking")}</p>}
            {error && <p className="text-sm text-rose-300">{error}</p>}
          </form>
        </aside>

        <section id="main-content" className="min-w-0" aria-label="Chart results">
          {chart ? (
            <>
              <div className="no-print mb-3 flex flex-wrap items-center justify-between gap-3">
                <div role="group" aria-label={t("modes.simple") + " / " + t("modes.detailed")} className="inline-flex rounded-full border border-slate-700 p-0.5">
                  <button onClick={() => setDetailed(false)} aria-pressed={!detailed}
                          className={`rounded-full px-3 py-1 text-xs ${!detailed ? "bg-violet-600 text-white" : "text-slate-400"}`}>
                    {t("modes.simple")}
                  </button>
                  <button onClick={() => setDetailed(true)} aria-pressed={detailed}
                          className={`rounded-full px-3 py-1 text-xs ${detailed ? "bg-violet-600 text-white" : "text-slate-400"}`}>
                    {t("modes.detailed")}
                  </button>
                </div>
                <p className="text-xs text-slate-500">{detailed ? t("modes.detailedHint") : t("modes.simpleHint")}</p>
              </div>
              <nav className="no-print mb-4 flex gap-2 overflow-x-auto pb-2">{tabs.map((name) => <button key={name} onClick={() => setTab(name)} aria-current={tab === name ? "page" : undefined} className={`whitespace-nowrap rounded-full px-4 py-2 text-sm ${tab === name ? "bg-violet-600 text-white" : "border border-slate-700 text-slate-300"}`}>{t(`tabs.${name}`)}</button>)}</nav>
              {tab === "overview" && <PlainOverview chart={chart} locale={locale} />}
              {tab === "charts" && <div><div className="mb-4 flex flex-wrap gap-3"><select value={varga} onChange={(e) => setVarga(e.target.value)} className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2">{Object.keys(chart.divisional_charts).map((d) => <option key={d}>{d}</option>)}</select><button onClick={() => setChartStyle(chartStyle === "north" ? "south" : "north")} className="rounded-lg border border-slate-700 px-3 py-2">{chartStyle === "north" ? "South Indian" : "North Indian"}</button></div><ChartGrid chart={chart.divisional_charts[varga]} style={chartStyle} /></div>}
              {tab === "planets" && <Planets chart={chart} />}
              {tab === "strength" && <Strength chart={chart} />}
              {tab === "dasha" && <Dasha chart={chart} />}
              {tab === "panchang" && <Panchang chart={chart} />}
              {tab === "life_areas" && <LifeAreas chart={chart} locale={locale} />}
              {tab === "yogas" && <YogasDoshas chart={chart} locale={locale} />}
              {tab === "remedies" && <Remedies chart={chart} locale={locale} />}
              {tab === "today" && <TodayWidget report={dailyForecast} loading={forecastLoading} locale={locale} />}
              {tab === "this_month" && <ThisMonth forecast={monthlyForecast} chart={chart} loading={forecastLoading} locale={locale} />}
              {tab === "year_ahead" && <YearAhead forecast={monthlyForecast} chart={chart} loading={forecastLoading} locale={locale} />}
              {tab === "sade_sati" && <SadeSatiPage report={sadeSati} loading={forecastLoading} locale={locale} />}
              {tab === "rectify" && <RectificationPanel birthRequest={birthRequest} eventTypes={eventTypes} loading={forecastLoading} result={rectification} locale={locale}
                onRun={(extra: any) => postJson("/api/rectify", { ...birthRequest, ...extra }, setRectification)} />}
              {tab === "matching" && <MatchingPanel birthRequest={birthRequest} loading={forecastLoading} result={matching} locale={locale}
                onRun={(partner: any) => postJson("/api/match", { bride: { ...birthRequest, ...partner }, groom: birthRequest }, setMatching)} />}
              {tab === "numerology" && <NumerologyPanel result={numerology} loading={forecastLoading} locale={locale} />}
              {tab === "report" && <ReportView chart={chart} monthlyForecast={monthlyForecast} locale={locale} />}
              {tab === "kp" && <KpPanel report={kpReport} loading={forecastLoading} locale={locale} />}
              {tab === "ask" && <AskPanel locale={locale} onAsk={async (question: string) => {
                const res = await fetchWithWakeRetry(`${API}/api/ask`, {
                  method: "POST", headers: { "Content-Type": "application/json" },
                  body: JSON.stringify({ ...birthRequest, question, language: locale }),
                }, () => setWaking(true));
                setWaking(false);
                if (!res.ok) throw new Error(`ask failed: ${res.status}`);
                return res.json();
              }} />}
              {tab === "account" && accountsEnabled && <AccountPanel api={API} birthRequest={birthRequest} locale={locale} />}
              {tab === "privacy" && <PrivacyPage locale={locale} />}
            </>
          ) : (
            <>
              <nav className="no-print mb-4 flex gap-2 overflow-x-auto pb-2" aria-label="Sections available without a chart">
                {(["account", "privacy"] as const).filter((name) => accountsEnabled || name !== "account").map((name) => (
                  <button key={name} onClick={() => setTab(name)}
                    aria-current={tab === name ? "page" : undefined}
                    className={`whitespace-nowrap rounded-full px-4 py-2 text-sm ${tab === name ? "bg-violet-600 text-white" : "border border-slate-700 text-slate-300"}`}>
                    {t(`tabs.${name}`)}
                  </button>
                ))}
              </nav>
              {tab === "account" && accountsEnabled ? <AccountPanel api={API} birthRequest={birthRequest} locale={locale} />
                : tab === "privacy" ? <PrivacyPage locale={locale} />
                : loading
                  ? <div className="rounded-2xl border border-dashed border-violet-300/20 px-6 py-24 text-center text-slate-300">
                      <p className="text-lg">{t("form.calculating")}</p>
                      {waking && <p className="mt-2 text-sm text-sky-300">{t("form.waking")}</p>}
                    </div>
                  : <div className="rounded-2xl border border-dashed border-violet-300/20 px-6 py-24 text-center text-slate-400">{t("form.emptyState")}</div>}
            </>
          )}
        </section>
      </div>}
      <SiteFooter />
    </main>
  );
}

function Card({ title, children }: any) { return <div className="rounded-2xl border border-violet-300/10 bg-slate-950/70 p-5"><h3 className="mb-3 text-sm font-medium text-violet-300">{title}</h3>{children}</div>; }

function Planets({ chart }: any) { return <div className="overflow-x-auto rounded-2xl border border-violet-300/10"><table className="w-full text-sm"><thead className="bg-slate-900 text-slate-400"><tr>{["Planet","Sign","Degree","Nakshatra","Pada","House","Dignity","Status"].map(h => <th key={h} className="px-3 py-3 text-left">{h}</th>)}</tr></thead><tbody>{chart.planets.map((p:any) => <tr key={p.name} className="border-t border-slate-800"><td className="px-3 py-3 font-medium">{p.name}</td><td className="px-3 py-3">{p.sign}</td><td className="px-3 py-3">{p.degree.toFixed(2)}°</td><td className="px-3 py-3">{p.nakshatra}</td><td className="px-3 py-3">{p.pada}</td><td className="px-3 py-3">{p.house}</td><td className="px-3 py-3">{p.dignity}</td><td className="px-3 py-3">{p.retrograde ? "Retrograde" : "Direct"}</td></tr>)}</tbody></table></div>; }

function Strength({ chart }: any) { return <div className="grid gap-5"><Card title="Shadbala"><div className="space-y-3">{Object.entries(chart.shadbala).map(([name, value]: [string, any]) => <div key={name}><div className="mb-1 flex justify-between text-sm"><span>{name}</span><span>{value.rupas} rupa</span></div><div className="h-2 rounded bg-slate-800"><div className="h-2 rounded bg-violet-500" style={{ width: `${Math.min(100, value.rupas * 10)}%` }} /></div></div>)}</div></Card><Card title="Ashtakavarga"><div className="overflow-x-auto"><table className="text-xs"><tbody>{Object.entries(chart.ashtakavarga.bav).map(([name, row]: [string, any]) => <tr key={name}><td className="pr-3 py-1 font-medium">{name}</td>{row.map((n:number,i:number) => <td key={i} className={`h-7 w-7 border border-slate-800 text-center ${n ? "bg-violet-600/60" : "bg-slate-900"}`}>{n}</td>)}</tr>)}</tbody></table></div></Card></div>; }

function Dasha({ chart }: any) { return <div className="space-y-3">{chart.dasha.mahadashas.map((m:any) => <details key={m.start} open={m === chart.dasha.mahadashas[0]} className="rounded-xl border border-violet-300/10 bg-slate-950/70 p-4"><summary className="cursor-pointer font-medium text-violet-200">{m.lord} · {m.start.slice(0,10)} – {m.end.slice(0,10)}</summary><div className="mt-3 grid gap-2 sm:grid-cols-3">{m.antardashas.map((a:any) => <div key={a.start} className="rounded-lg bg-slate-900 p-3 text-sm"><b>{a.lord}</b><div className="text-xs text-slate-400">{a.start.slice(0,10)} – {a.end.slice(0,10)}</div></div>)}</div></details>)}</div>; }

function Panchang({ chart }: any) { return <div className="grid gap-4 sm:grid-cols-2"><Card title="Panchang"><dl className="space-y-2 text-sm"><div className="flex justify-between"><dt>Tithi</dt><dd>{chart.panchang.tithi.name}</dd></div><div className="flex justify-between"><dt>Vara</dt><dd>{chart.panchang.vara}</dd></div><div className="flex justify-between"><dt>Nakshatra</dt><dd>{chart.panchang.nakshatra}</dd></div><div className="flex justify-between"><dt>Yoga</dt><dd>{chart.panchang.yoga}</dd></div><div className="flex justify-between"><dt>Karana</dt><dd>{chart.panchang.karana}</dd></div></dl></Card><Card title="Sun Times"><p>Sunrise: {chart.panchang.sunrise_utc}</p><p className="mt-2">Sunset: {chart.panchang.sunset_utc}</p><p className="mt-4 text-sm text-slate-400">UTC offset: {chart.birth.utc_offset}</p></Card></div>; }

const RATING_COLOR: Record<string, string> = { strong: "bg-emerald-600/70", moderate: "bg-amber-600/70", weak: "bg-slate-700" };
const RATING_LABEL_KEY: Record<string, string> = { strong: "ratingStrong", moderate: "ratingModerate", weak: "ratingWeak" };
const STATUS_LABEL_KEY: Record<string, string> = { present: "statusPresent", cancelled: "statusCancelled", absent: "statusAbsent" };
const ACTION_LABEL_KEY: Record<string, string> = { strengthen: "actionStrengthen", pacify: "actionPacify" };

function strengthBarPercent(score: number) {
  // scores observed in practice roughly span -2.5..+2.5; map to a 5-100% bar width.
  return Math.max(5, Math.min(100, ((score + 2.5) / 5) * 100));
}

function LifeAreas({ chart, locale }: any) {
  const t = useTranslations();
  return (
    <div className="grid gap-4 sm:grid-cols-2">
      {Object.values(chart.life_areas).map((area: any) => (
        <Card key={area.area} title={locale === "hi" ? area.title_hi : area.title_en}>
          <span className={`inline-block rounded-full px-3 py-1 text-xs font-medium text-white ${RATING_COLOR[area.strength_rating]}`}>{t(`labels.${RATING_LABEL_KEY[area.strength_rating]}`)}</span>
          <div className="mt-2 h-2 rounded bg-slate-800"><div className={`h-2 rounded ${RATING_COLOR[area.strength_rating]}`} style={{ width: `${strengthBarPercent(area.strength_score)}%` }} /></div>
          <p className="mt-3 text-sm text-slate-300">{locale === "hi" ? area.summary_hi : area.summary_en}</p>
          {pickList(area, "supporting_factors", locale).length > 0 && <p className="mt-3 text-xs text-emerald-300">+ {pickList(area, "supporting_factors", locale).join("; ")}</p>}
          {pickList(area, "challenging_factors", locale).length > 0 && <p className="mt-2 text-xs text-amber-300">~ {pickList(area, "challenging_factors", locale).join("; ")}</p>}
          {pick(area, "professional_advice", locale) && <p className="mt-3 rounded-lg border border-sky-400/20 bg-sky-950/30 p-2 text-xs text-sky-200">{pick(area, "professional_advice", locale)}</p>}
          <details className="mt-3 text-xs text-slate-400">
            <summary className="cursor-pointer text-violet-300">{t("labels.why")}</summary>
            <div className="mt-2 space-y-2">
              <p>{t("labels.ashtakavargaBindus")}: {area.ashtakavarga_sav_bindus.join(", ")}</p>
              {area.related_rules.length === 0 && <p>{t("labels.noneFound")}</p>}
              {area.related_rules.map((r: any) => (
                <div key={r.id} className="rounded-lg border border-slate-800 bg-slate-900/60 p-2">
                  <p className="font-medium text-slate-300">{r.id.replace(/_/g, " ")} ({r.status})</p>
                  <p className="mt-1">{locale === "hi" ? r.result_hi : r.result_en}</p>
                  <p className="mt-1 text-slate-500">{t("labels.source")}: {r.source.text}</p>
                </div>
              ))}
            </div>
          </details>
        </Card>
      ))}
    </div>
  );
}

function RuleList({ rules, locale }: any) {
  const t = useTranslations();
  const [showAbsent, setShowAbsent] = useState(false);
  const active = rules.filter((r: any) => r.status !== "absent");
  const absent = rules.filter((r: any) => r.status === "absent");

  function RuleCard(r: any) {
    return (
      <div key={r.id} className="rounded-xl border border-violet-300/10 bg-slate-950/70 p-4">
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-medium text-violet-200">{r.id.replace(/_/g, " ")}</span>
          <span className={`rounded-full px-2 py-0.5 text-[10px] uppercase ${r.status === "cancelled" ? "bg-slate-700 text-slate-300" : "bg-violet-600/60 text-white"}`}>{t(`labels.${STATUS_LABEL_KEY[r.status]}`)}</span>
          <span className="rounded-full border border-slate-700 px-2 py-0.5 text-[10px] text-slate-400">{r.source_status}</span>
        </div>
        <p className="mt-2 text-sm text-slate-300">{(locale === "hi" ? r.result_hi : r.result_en) || t("labels.notPresent")}</p>
        <p className="mt-2 text-xs text-slate-500">{t("labels.source")}: {r.source.text}{r.source.chapter ? `, ch. ${r.source.chapter}` : ""}{r.source.verse ? `, v. ${r.source.verse}` : ""}</p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {active.length === 0 && <p className="text-sm text-slate-400">{t("labels.noneFound")}</p>}
      {active.map((r: any) => RuleCard(r))}
      {absent.length > 0 && (
        <div>
          <button onClick={() => setShowAbsent((v) => !v)} className="text-xs text-slate-500 underline decoration-dotted">
            {showAbsent ? t("labels.hideAbsent") : `${t("labels.showAbsent")} (${absent.length})`}
          </button>
          {showAbsent && <div className="mt-3 space-y-3 opacity-60">{absent.map((r: any) => RuleCard(r))}</div>}
        </div>
      )}
    </div>
  );
}

function YogasDoshas({ chart, locale }: any) {
  const t = useTranslations();
  return (
    <div className="grid gap-6">
      <Card title={t("labels.yogas")}><RuleList rules={chart.yogas} locale={locale} /></Card>
      <Card title={t("labels.doshas")}><RuleList rules={chart.doshas} locale={locale} /></Card>
    </div>
  );
}

function todayKey() {
  return new Date().toISOString().slice(0, 10);
}

function computeStreak(days: string[]): number {
  let count = 0;
  const cursor = new Date();
  for (let i = 0; i < 60; i++) {
    const key = cursor.toISOString().slice(0, 10);
    if (!days.includes(key)) break;
    count += 1;
    cursor.setDate(cursor.getDate() - 1);
  }
  return count;
}

// A personal practice checklist, stored only in this browser (no server round-trip) -
// one checkbox per remedy tier, with a simple day-streak so daily practice is visible.
function useChecklist(id: string) {
  const storageKey = `jyotish_checklist_${id}`;
  const [days, setDays] = useState<string[]>([]);

  useEffect(() => {
    try {
      const raw = localStorage.getItem(storageKey);
      setDays(raw ? JSON.parse(raw) : []);
    } catch {
      setDays([]);
    }
  }, [storageKey]);

  function toggle() {
    const today = todayKey();
    const next = days.includes(today) ? days.filter((d) => d !== today) : [...days, today];
    setDays(next);
    try { localStorage.setItem(storageKey, JSON.stringify(next)); } catch { /* private browsing, etc. */ }
  }

  return { checked: days.includes(todayKey()), streak: computeStreak(days), toggle };
}

function ChecklistItem({ id, text }: { id: string; text: string }) {
  const { checked, streak, toggle } = useChecklist(id);
  return (
    <li className="flex items-start gap-2">
      <input type="checkbox" checked={checked} onChange={toggle} className="mt-1 accent-violet-500" />
      <span className="flex-1">
        {text}
        {streak > 0 && <span className="ml-2 text-xs text-emerald-400">{streak}d streak</span>}
      </span>
    </li>
  );
}

function RemedyTiers({ tiers, idPrefix, locale }: any) {
  return (
    <ul className="mt-2 space-y-2 text-sm text-slate-300">
      {tiers.map((t: any) => <ChecklistItem key={t.tier} id={`${idPrefix}_${t.tier}`} text={locale === "hi" ? t.remedy_hi : t.remedy_en} />)}
    </ul>
  );
}

function Remedies({ chart, locale }: any) {
  const t = useTranslations();
  return (
    <div className="grid gap-6">
      <Card title={t("labels.byPlanet")}>
        <div className="grid gap-4 sm:grid-cols-2">
          {chart.remedies.planets.map((r: any) => (
            <div key={r.planet} className="rounded-xl border border-violet-300/10 bg-slate-950/70 p-4">
              <div className="flex items-center gap-2"><span className="font-medium text-violet-200">{r.planet}</span><span className="rounded-full bg-violet-600/60 px-2 py-0.5 text-[10px] uppercase text-white">{t(`labels.${ACTION_LABEL_KEY[r.action]}`)}</span></div>
              <p className="mt-2 text-xs text-slate-400">{pick(r, "reason", locale)}</p>
              <p className="mt-1 text-xs text-slate-500">{pick(r, "duration", locale)}</p>
              <RemedyTiers tiers={r.tiers} idPrefix={r.planet} locale={locale} />
            </div>
          ))}
          {chart.remedies.planets.length === 0 && <p className="text-sm text-slate-400">{t("labels.noRemedies")}</p>}
        </div>
      </Card>
      {chart.remedies.doshas.length > 0 && (
        <Card title={t("labels.forActiveDoshas")}>
          <div className="space-y-3">
            {chart.remedies.doshas.map((r: any) => (
              <div key={r.dosha_id} className="rounded-xl border border-violet-300/10 bg-slate-950/70 p-4">
                <p className="font-medium text-violet-200">{r.dosha_id.replace(/_/g, " ")}</p>
                <ul className="mt-2"><ChecklistItem id={`dosha_${r.dosha_id}`} text={locale === "hi" ? r.remedy_hi : r.remedy_en} /></ul>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}

function HowWeWork({ locale }: any) {
  const en = [
    ["Accuracy, honestly labelled", "Calculations use the full Swiss Ephemeris. Yogas, doshas, and readings are evaluated from classical, well-known definitions, but every one is marked \"needs_review\" until it has been checked against a printed source text - see docs/RULES.md. We never invent a chapter or verse number."],
    ["No fear language", "Difficult placements are described calmly, in terms of what to focus on, never as a punishment or a fixed fate."],
    ["Free remedies come first", "Every remedy card leads with free behavioural and mantra suggestions, then a low-cost daan option. A gemstone is suggested only to strengthen a planet that is a functional benefic for your chart, never to pacify a functional malefic."],
    ["Doshas, with their cancellations", "Mangal, Kaal Sarp, Pitra, Guru Chandal, Grahan, and Kemadruma doshas are always checked against their classical cancellation conditions before being shown as present."],
    ["Non-commercial", "No shop, no upsells, no paid consultations, no ads."],
  ];
  const hi = [
    ["सटीकता, ईमानदारी से चिह्नित", "गणनाएं पूर्ण स्विस एफिमेरिस का उपयोग करती हैं। योग, दोष और फलादेश प्रसिद्ध शास्त्रीय परिभाषाओं से निकाले जाते हैं, परंतु प्रत्येक को \"needs_review\" चिह्नित किया गया है जब तक कि इसे किसी मुद्रित स्रोत ग्रंथ से मिलाकर जांचा न जाए - docs/RULES.md देखें। हम कभी भी अध्याय या श्लोक संख्या गढ़ते नहीं हैं।"],
    ["भय-भाषा नहीं", "कठिन स्थितियों का वर्णन शांत भाव से, ध्यान केंद्रित करने योग्य बिंदुओं के रूप में किया जाता है, न कि दंड या निश्चित भाग्य के रूप में।"],
    ["निःशुल्क उपाय पहले", "प्रत्येक उपाय कार्ड निःशुल्क आचरण और मंत्र सुझावों से शुरू होता है, फिर एक कम लागत वाला दान विकल्प। रत्न केवल उस ग्रह को बलवान बनाने हेतु सुझाया जाता है जो आपकी कुंडली के लिए कार्यात्मक शुभ ग्रह है, कभी भी कार्यात्मक अशुभ ग्रह को शांत करने हेतु नहीं।"],
    ["दोष, उनके निवारण सहित", "मांगलिक, कालसर्प, पितृ, गुरु-चांडाल, ग्रहण और केमद्रुम दोषों को उपस्थित दिखाने से पहले हमेशा उनकी शास्त्रीय निवारण स्थितियों के विरुद्ध जांचा जाता है।"],
    ["गैर-व्यावसायिक", "कोई दुकान नहीं, कोई अपसेल नहीं, कोई सशुल्क परामर्श नहीं, कोई विज्ञापन नहीं।"],
  ];
  const items = locale === "hi" ? hi : en;
  return (
    <div className="space-y-4">
      {items.map(([title, body]) => (
        <Card key={title} title={title}><p className="text-sm text-slate-300">{body}</p></Card>
      ))}
    </div>
  );
}

function timeOnly(iso: string) {
  return iso ? iso.slice(11, 16) + " UTC" : "-";
}

const FORECAST_LABEL_COLOR: Record<string, string> = {
  supportive: "bg-emerald-600/70", mixed: "bg-amber-600/70", challenging: "bg-rose-700/70", neutral: "bg-slate-700",
};
const FORECAST_LABEL_KEY: Record<string, string> = {
  supportive: "labelSupportive", mixed: "labelMixed", challenging: "labelChallenging", neutral: "labelNeutral",
};
const QUALITY_LABEL_KEY: Record<string, string> = { good: "qualityGood", caution: "qualityCaution", avoid: "qualityAvoid" };

function ForecastLoading({ loading, locale }: { loading: boolean; locale: string }) {
  const t = useTranslations();
  if (!loading) return null;
  return <p className="text-sm text-slate-400">{t("labels.loadingForecast")}</p>;
}

function TodayWidget({ report, loading, locale }: any) {
  const t = useTranslations();
  if (!report) return <ForecastLoading loading={loading} locale={locale} />;
  const p = report.panchang;
  const q = report.day_quality_periods;
  return (
    <div className="grid gap-4 sm:grid-cols-2">
      <Card title={t("tabs.panchang")}>
        <dl className="space-y-2 text-sm">
          <div className="flex justify-between"><dt>Tithi</dt><dd>{p.tithi.name}</dd></div>
          <div className="flex justify-between"><dt>Vara</dt><dd>{p.vara}</dd></div>
          <div className="flex justify-between"><dt>Nakshatra</dt><dd>{p.nakshatra}</dd></div>
          <div className="flex justify-between"><dt>Yoga</dt><dd>{p.yoga}</dd></div>
          <div className="flex justify-between"><dt>Karana</dt><dd>{p.karana}</dd></div>
          <div className="flex justify-between"><dt>{t("labels.sunrise")}</dt><dd>{timeOnly(p.sunrise_utc)}</dd></div>
          <div className="flex justify-between"><dt>{t("labels.sunset")}</dt><dd>{timeOnly(p.sunset_utc)}</dd></div>
        </dl>
      </Card>
      <Card title="Day quality periods">
        <dl className="space-y-2 text-sm">
          <div className="flex justify-between"><dt>{t("labels.rahuKaal")}</dt><dd>{timeOnly(q.rahu_kaal.start_utc)} - {timeOnly(q.rahu_kaal.end_utc)}</dd></div>
          <div className="flex justify-between"><dt>{t("labels.yamaganda")}</dt><dd>{timeOnly(q.yamaganda.start_utc)} - {timeOnly(q.yamaganda.end_utc)}</dd></div>
          <div className="flex justify-between"><dt>{t("labels.gulikaKaal")}</dt><dd>{timeOnly(q.gulika_kaal.start_utc)} - {timeOnly(q.gulika_kaal.end_utc)}</dd></div>
          <div className="flex justify-between"><dt>{t("labels.abhijitMuhurta")}</dt><dd>{timeOnly(q.abhijit_muhurta.start_utc)} - {timeOnly(q.abhijit_muhurta.end_utc)}</dd></div>
        </dl>
      </Card>
      <Card title={t("labels.taraBala")}>
        <p className="text-lg">{report.tara_bala.tara} <span className={`ml-2 rounded-full px-2 py-0.5 text-xs text-white ${report.tara_bala.quality === "good" ? "bg-emerald-600/70" : report.tara_bala.quality === "avoid" ? "bg-rose-700/70" : "bg-amber-600/70"}`}>{t(`labels.${QUALITY_LABEL_KEY[report.tara_bala.quality]}`)}</span></p>
        <p className="mt-1 text-xs text-slate-500">Count {report.tara_bala.count_from_natal_nakshatra} from your natal nakshatra</p>
      </Card>
      <Card title={t("labels.chandraBala")}>
        <p className="text-lg">House {report.chandra_bala.house_from_natal_moon} <span className={`ml-2 rounded-full px-2 py-0.5 text-xs text-white ${report.chandra_bala.quality === "good" ? "bg-emerald-600/70" : "bg-amber-600/70"}`}>{t(`labels.${QUALITY_LABEL_KEY[report.chandra_bala.quality]}`)}</span></p>
        <p className="mt-1 text-xs text-slate-500">Transiting Moon's house from your natal Moon</p>
      </Card>
    </div>
  );
}

function KeyDatesList({ events }: { events: any[] }) {
  if (!events || events.length === 0) return null;
  return (
    <ul className="space-y-1 text-xs text-slate-400">
      {events.map((e, i) => (
        <li key={i}>
          {e.date}: {e.planet ? `${e.planet} ` : ""}
          {e.to_sign ? `enters ${e.to_sign}` : e.type === "retrograde_station" ? "turns retrograde" : e.type === "direct_station" ? "turns direct" : e.to_nakshatra ? `enters ${e.to_nakshatra}` : e.type === "mahadasha_change" ? `${e.lord} Mahadasha begins` : e.type === "antardasha_change" ? `${e.lord} Antardasha begins` : ""}
        </li>
      ))}
    </ul>
  );
}

function linkedRemedyCards(chart: any, areas: string[]) {
  const planets = new Set<string>();
  areas.forEach((area) => (chart.life_areas[area]?.related_planets || []).forEach((p: string) => planets.add(p)));
  return (chart.remedies.planets || []).filter((r: any) => planets.has(r.planet));
}

function LinkedRemedies({ chart, areas, locale }: { chart: any; areas: string[]; locale: string }) {
  const t = useTranslations();
  const cards = linkedRemedyCards(chart, areas);
  if (cards.length === 0) return null;
  return (
    <div className="mt-3">
      <p className="mb-1 text-xs text-slate-500">{t("labels.linkedRemedies")}</p>
      <div className="grid gap-2 sm:grid-cols-2">
        {cards.map((r: any) => <div key={r.planet} className="rounded-lg border border-slate-800 bg-slate-900/60 p-2 text-xs"><b className="text-violet-200">{r.planet}</b> - {pick(r, "reason", locale)}</div>)}
      </div>
    </div>
  );
}

function ThisMonth({ forecast, chart, loading, locale }: any) {
  const t = useTranslations();
  if (!forecast) return <ForecastLoading loading={loading} locale={locale} />;
  const month = forecast.months[0];
  const areaEntries = Object.entries(forecast.areas).map(([area, months]: [string, any]) => ({ area, ...months[0] }));
  const focusOn = areaEntries.filter((e) => e.label === "supportive").map((e) => chart.life_areas[e.area].title_en);
  const beCareful = areaEntries.filter((e) => e.label === "challenging").map((e) => e.area);

  return (
    <div className="grid gap-4">
      <Card title={month.month}>
        {focusOn.length > 0 && <p className="text-sm text-emerald-300">{t("labels.focusOn")}: {focusOn.join(", ")}</p>}
        {beCareful.length > 0 && <p className="mt-2 text-sm text-amber-300">{t("labels.beCareful")}: {beCareful.map((a) => chart.life_areas[a].title_en).join(", ")}</p>}
        <div className="mt-3"><p className="mb-1 text-xs text-slate-500">{t("labels.keyDates")}</p><KeyDatesList events={month.key_dates} /></div>
        <LinkedRemedies chart={chart} areas={beCareful.length ? beCareful : areaEntries.map((e) => e.area)} locale={locale} />
      </Card>
      <div className="grid gap-3 sm:grid-cols-2">
        {areaEntries.map((e) => (
          <div key={e.area} className="rounded-xl border border-violet-300/10 bg-slate-950/70 p-4">
            <div className="flex items-center justify-between"><span className="font-medium text-violet-200">{chart.life_areas[e.area].title_en}</span><span className={`rounded-full px-2 py-0.5 text-[10px] uppercase text-white ${FORECAST_LABEL_COLOR[e.label]}`}>{t(`labels.${FORECAST_LABEL_KEY[e.label]}`)}</span></div>
            <ul className="mt-2 space-y-1 text-xs text-slate-400">{pickList(e, "reasons", locale).map((r: string, i: number) => <li key={i}>- {r}</li>)}</ul>
          </div>
        ))}
      </div>
    </div>
  );
}

function YearAhead({ forecast, chart, loading, locale }: any) {
  const t = useTranslations();
  const [selected, setSelected] = useState<{ area: string; index: number } | null>(null);
  if (!forecast) return <ForecastLoading loading={loading} locale={locale} />;
  const areaKeys = Object.keys(forecast.areas);
  const selectedEntry = selected ? forecast.areas[selected.area][selected.index] : null;

  return (
    <div className="grid gap-4">
      <Card title={t("tabs.year_ahead")}>
        <p className="mb-3 text-xs text-slate-500">{t("labels.clickCellHint")}</p>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead><tr><th className="p-1 text-left"> </th>{forecast.months.map((m: any) => <th key={m.month} className="p-1 text-center text-slate-400">{m.month.slice(5)}</th>)}</tr></thead>
            <tbody>
              {areaKeys.map((area) => (
                <tr key={area}>
                  <td className="whitespace-nowrap p-1 text-slate-300">{chart.life_areas[area].title_en}</td>
                  {forecast.areas[area].map((entry: any, i: number) => (
                    <td key={i} className="p-0.5">
                      <button
                        onClick={() => setSelected({ area, index: i })}
                        className={`h-6 w-full rounded ${FORECAST_LABEL_COLOR[entry.label]} ${selected?.area === area && selected?.index === i ? "ring-2 ring-white" : ""}`}
                        title={`${chart.life_areas[area].title_en} - ${entry.month}`}
                      />
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
      {selectedEntry && (
        <Card title={`${chart.life_areas[selected!.area].title_en} - ${selectedEntry.month}`}>
          <span className={`inline-block rounded-full px-3 py-1 text-xs font-medium text-white ${FORECAST_LABEL_COLOR[selectedEntry.label]}`}>{t(`labels.${FORECAST_LABEL_KEY[selectedEntry.label]}`)}</span>
          <ul className="mt-3 space-y-1 text-sm text-slate-300">{pickList(selectedEntry, "reasons", locale).map((r: string, i: number) => <li key={i}>- {r}</li>)}</ul>
          <div className="mt-3"><p className="mb-1 text-xs text-slate-500">{t("labels.keyDates")}</p><KeyDatesList events={selectedEntry.key_dates} /></div>
          <LinkedRemedies chart={chart} areas={[selected!.area]} locale={locale} />
        </Card>
      )}
    </div>
  );
}

function SadeSatiPage({ report, loading, locale }: any) {
  const t = useTranslations();
  if (!report) return <ForecastLoading loading={loading} locale={locale} />;
  const timeline = [...report.sade_sati_periods, ...report.dhaiya_periods].sort((a, b) => a.start.localeCompare(b.start));
  const current = report.current_sade_sati_phase || report.current_dhaiya;

  return (
    <div className="grid gap-4">
      <Card title={t("labels.currentPhase")}>
        {current ? (
          <p className="text-sm text-slate-200">{t(`labels.${current.label}`)} ({current.start} - {current.end})</p>
        ) : <p className="text-sm text-slate-400">{t("labels.noActivePhase")}</p>}
      </Card>
      <Card title={t("labels.lifetimeTimeline")}>
        <div className="max-h-[32rem] space-y-2 overflow-y-auto text-sm">
          {timeline.map((p, i) => (
            <div key={i} className={`flex justify-between rounded-lg border border-slate-800 p-2 ${current && current.start === p.start ? "bg-violet-900/30" : "bg-slate-900/40"}`}>
              <span>{t(`labels.${p.label}`)}</span>
              <span className="text-slate-400">{p.start} - {p.end}</span>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}

export default function Page() {
  const [locale, setLocaleState] = useState<"en" | "hi">("en");

  // Read after mount rather than during render: the page is prerendered as static HTML,
  // and reading storage during render would make server and client markup disagree.
  useEffect(() => setLocaleState(readStoredLocale()), []);

  function setLocale(next: "en" | "hi") {
    setLocaleState(next);
    storeLocale(next);  // so /about, /privacy and /terms open in the same language
  }

  return <LocaleShell locale={locale} setLocale={setLocale} />;
}

function LocaleShell({ locale, setLocale }: any) {
  // timeZone is set explicitly because there is no next-intl request config: without it
  // next-intl logs ENVIRONMENT_FALLBACK during the static prerender. Nothing here uses
  // next-intl's date/number formatters, so the value only has to be deterministic.
  return (
    <NextIntlClientProvider locale={locale} timeZone="UTC" messages={locale === "en" ? en : hi}>
      <Dashboard locale={locale} setLocale={setLocale} />
    </NextIntlClientProvider>
  );
}
