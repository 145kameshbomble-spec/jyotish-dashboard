"use client";

import { useEffect, useMemo, useState } from "react";
import { NextIntlClientProvider, useTranslations } from "next-intl";
import en from "../messages/en.json";
import hi from "../messages/hi.json";
import { ChartGrid } from "../components/ChartGrid";

const API = "http://127.0.0.1:8000";

function Dashboard({ locale, setLocale }: { locale: "en" | "hi"; setLocale: (locale: "en" | "hi") => void }) {
  const t = useTranslations();
  const [tab, setTab] = useState("overview");
  const [chartStyle, setChartStyle] = useState<"north" | "south">("north");
  const [varga, setVarga] = useState("D1");
  const [places, setPlaces] = useState<any[]>([]);
  const [place, setPlace] = useState<any>(null);
  const [placeQuery, setPlaceQuery] = useState("Delhi");
  const [chart, setChart] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const timer = setTimeout(async () => {
      if (placeQuery.length < 2) return;
      const res = await fetch(`${API}/api/places?q=${encodeURIComponent(placeQuery)}&limit=8`);
      if (res.ok) setPlaces((await res.json()).places || []);
    }, 250);
    return () => clearTimeout(timer);
  }, [placeQuery]);

  async function calculate() {
    setLoading(true); setError("");
    try {
      const form = new FormData(document.querySelector("form") as HTMLFormElement);
      const lat = place?.latitude ?? 28.6139;
      const lon = place?.longitude ?? 77.209;
      const timezone = place?.timezone ?? "Asia/Kolkata";
      const res = await fetch(`${API}/api/chart`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: String(form.get("name") || "Birth Chart"),
          date_of_birth: String(form.get("date") || "2000-02-29"),
          time_of_birth: String(form.get("time") || "06:45"),
          time_uncertain_minutes: Number(form.get("uncertain") || 0),
          latitude: lat, longitude: lon, timezone, place_name: place?.name,
          ayanamsa: String(form.get("ayanamsa") || "lahiri"),
          node_type: String(form.get("node") || "mean"), chart_style: chartStyle,
          language: locale,
        }),
      });
      if (!res.ok) throw new Error((await res.json()).detail || "Unable to calculate chart");
      setChart(await res.json());
    } catch (e: any) { setError(e.message); }
    setLoading(false);
  }

  const tabs = ["overview", "charts", "planets", "strength", "dasha", "panchang"] as const;

  return (
    <main className="min-h-screen bg-[radial-gradient(circle_at_top,_#1e1b4b_0,_#080d1a_42%)]">
      <header className="border-b border-violet-300/10 px-4 py-5 sm:px-8">
        <div className="mx-auto flex max-w-7xl items-center justify-between">
          <div><h1 className="text-xl font-semibold text-violet-100">✦ {t("app.title")}</h1><p className="text-sm text-slate-400">{t("app.subtitle")}</p></div>
          <button onClick={() => setLocale(locale === "en" ? "hi" : "en")} className="rounded-full border border-violet-400/30 px-4 py-2 text-sm text-violet-100">{locale === "en" ? "हिंदी" : "English"}</button>
        </div>
      </header>

      <div className="mx-auto grid max-w-7xl gap-6 px-4 py-6 lg:grid-cols-[340px_1fr] sm:px-8">
        <aside className="h-fit rounded-2xl border border-violet-300/10 bg-slate-950/70 p-5 shadow-2xl">
          <form onSubmit={(e) => { e.preventDefault(); calculate(); }} className="space-y-4">
            <label className="block text-sm text-slate-300">{t("form.name")}<input name="name" defaultValue="Birth Chart" className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2" /></label>
            <div className="grid grid-cols-2 gap-3"><label className="text-sm text-slate-300">{t("form.date")}<input name="date" type="date" defaultValue="2000-02-29" className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2" /></label><label className="text-sm text-slate-300">{t("form.time")}<input name="time" type="time" defaultValue="06:45" className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2" /></label></div>
            <label className="block text-sm text-slate-300">{t("form.uncertain")}<input name="uncertain" type="number" min="0" max="180" defaultValue="0" className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2" /></label>
            <label className="block text-sm text-slate-300">{t("form.place")}<input value={placeQuery} onChange={(e) => setPlaceQuery(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2" />
              {places.length > 0 && <div className="mt-2 max-h-40 overflow-auto rounded-lg border border-slate-700 bg-slate-900">{places.map((p, i) => <button type="button" key={i} onClick={() => { setPlace(p); setPlaceQuery(p.name); setPlaces([]); }} className="block w-full px-3 py-2 text-left text-sm hover:bg-violet-500/10">{p.name}, {p.country_code} · {p.timezone}</button>)}</div>}</label>
            {place && <p className="text-xs text-emerald-300">{t("form.timezone")}: {place.timezone}</p>}
            <label className="block text-sm text-slate-300">{t("form.ayanamsa")}<select name="ayanamsa" className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2"><option value="lahiri">Lahiri</option><option value="raman">Raman</option><option value="kp">KP</option><option value="true_chitrapaksha">True Chitrapaksha</option></select></label>
            <label className="block text-sm text-slate-300">{t("form.node")}<select name="node" className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2"><option value="mean">Mean</option><option value="true">True</option></select></label>
            <button disabled={loading} className="w-full rounded-lg bg-violet-600 px-4 py-3 font-medium text-white hover:bg-violet-500 disabled:opacity-50">{loading ? "…" : t("form.calculate")}</button>
            {error && <p className="text-sm text-rose-300">{error}</p>}
          </form>
        </aside>

        <section className="min-w-0">
          {chart ? (
            <>
              <nav className="mb-4 flex gap-2 overflow-x-auto pb-2">{tabs.map((name) => <button key={name} onClick={() => setTab(name)} className={`whitespace-nowrap rounded-full px-4 py-2 text-sm ${tab === name ? "bg-violet-600 text-white" : "border border-slate-700 text-slate-300"}`}>{t(`tabs.${name}`)}</button>)}</nav>
              {tab === "overview" && <Overview chart={chart} />}
              {tab === "charts" && <div><div className="mb-4 flex flex-wrap gap-3"><select value={varga} onChange={(e) => setVarga(e.target.value)} className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2">{Object.keys(chart.divisional_charts).map((d) => <option key={d}>{d}</option>)}</select><button onClick={() => setChartStyle(chartStyle === "north" ? "south" : "north")} className="rounded-lg border border-slate-700 px-3 py-2">{chartStyle === "north" ? "South Indian" : "North Indian"}</button></div><ChartGrid chart={chart.divisional_charts[varga]} style={chartStyle} /></div>}
              {tab === "planets" && <Planets chart={chart} />}
              {tab === "strength" && <Strength chart={chart} />}
              {tab === "dasha" && <Dasha chart={chart} />}
              {tab === "panchang" && <Panchang chart={chart} />}
            </>
          ) : <div className="rounded-2xl border border-dashed border-violet-300/20 px-6 py-24 text-center text-slate-400">Enter a birth detail to calculate the kundli.</div>}
        </section>
      </div>
    </main>
  );
}

function Card({ title, children }: any) { return <div className="rounded-2xl border border-violet-300/10 bg-slate-950/70 p-5"><h3 className="mb-3 text-sm font-medium text-violet-300">{title}</h3>{children}</div>; }

function Overview({ chart }: any) { const first = chart.dasha.mahadashas[0]; const sensitivity = chart.birth_time_sensitivity?.length ? chart.birth_time_sensitivity[0] : null; return <div className="grid gap-4 sm:grid-cols-2"><Card title="Lagna"><p className="text-2xl">{chart.lagna.sign} · {chart.lagna.degree.toFixed(2)}°</p></Card><Card title="Rashi"><p className="text-2xl">{chart.planets.find((p:any) => p.name === "Moon")?.sign}</p></Card><Card title="Nakshatra"><p className="text-xl">{chart.panchang.nakshatra} pada {chart.panchang.pada}</p></Card><Card title="Current Dasha"><p className="text-xl">{first.lord} Mahadasha</p></Card>{sensitivity && <div className="sm:col-span-2 rounded-xl border border-amber-400/20 bg-amber-950/20 p-4 text-sm text-amber-100"><strong>Birth-time sensitivity:</strong> {chart.birth.uncertainity_minutes ?? chart.birth.uncertainty_minutes} minute uncertainty may change sensitivity-sensitive chart values.</div>}</div>; }

function Planets({ chart }: any) { return <div className="overflow-x-auto rounded-2xl border border-violet-300/10"><table className="w-full text-sm"><thead className="bg-slate-900 text-slate-400"><tr>{["Planet","Sign","Degree","Nakshatra","Pada","House","Dignity","Status"].map(h => <th key={h} className="px-3 py-3 text-left">{h}</th>)}</tr></thead><tbody>{chart.planets.map((p:any) => <tr key={p.name} className="border-t border-slate-800"><td className="px-3 py-3 font-medium">{p.name}</td><td className="px-3 py-3">{p.sign}</td><td className="px-3 py-3">{p.degree.toFixed(2)}°</td><td className="px-3 py-3">{p.nakshatra}</td><td className="px-3 py-3">{p.pada}</td><td className="px-3 py-3">{p.house}</td><td className="px-3 py-3">{p.dignity}</td><td className="px-3 py-3">{p.retrograde ? "Retrograde" : "Direct"}</td></tr>)}</tbody></table></div>; }

function Strength({ chart }: any) { return <div className="grid gap-5"><Card title="Shadbala"><div className="space-y-3">{Object.entries(chart.shadbala).map(([name, value]: [string, any]) => <div key={name}><div className="mb-1 flex justify-between text-sm"><span>{name}</span><span>{value.rupas} rupa</span></div><div className="h-2 rounded bg-slate-800"><div className="h-2 rounded bg-violet-500" style={{ width: `${Math.min(100, value.rupas * 10)}%` }} /></div></div>)}</div></Card><Card title="Ashtakavarga"><div className="overflow-x-auto"><table className="text-xs"><tbody>{Object.entries(chart.ashtakavarga.bav).map(([name, row]: [string, any]) => <tr key={name}><td className="pr-3 py-1 font-medium">{name}</td>{row.map((n:number,i:number) => <td key={i} className={`h-7 w-7 border border-slate-800 text-center ${n ? "bg-violet-600/60" : "bg-slate-900"}`}>{n}</td>)}</tr>)}</tbody></table></div></Card></div>; }

function Dasha({ chart }: any) { return <div className="space-y-3">{chart.dasha.mahadashas.map((m:any) => <details key={m.start} open={m === chart.dasha.mahadashas[0]} className="rounded-xl border border-violet-300/10 bg-slate-950/70 p-4"><summary className="cursor-pointer font-medium text-violet-200">{m.lord} · {m.start.slice(0,10)} – {m.end.slice(0,10)}</summary><div className="mt-3 grid gap-2 sm:grid-cols-3">{m.antardashas.map((a:any) => <div key={a.start} className="rounded-lg bg-slate-900 p-3 text-sm"><b>{a.lord}</b><div className="text-xs text-slate-400">{a.start.slice(0,10)} – {a.end.slice(0,10)}</div></div>)}</div></details>)}</div>; }

function Panchang({ chart }: any) { return <div className="grid gap-4 sm:grid-cols-2"><Card title="Panchang"><dl className="space-y-2 text-sm"><div className="flex justify-between"><dt>Tithi</dt><dd>{chart.panchang.tithi.name}</dd></div><div className="flex justify-between"><dt>Vara</dt><dd>{chart.panchang.vara}</dd></div><div className="flex justify-between"><dt>Nakshatra</dt><dd>{chart.panchang.nakshatra}</dd></div><div className="flex justify-between"><dt>Yoga</dt><dd>{chart.panchang.yoga}</dd></div><div className="flex justify-between"><dt>Karana</dt><dd>{chart.panchang.karana}</dd></div></dl></Card><Card title="Sun Times"><p>Sunrise: {chart.panchang.sunrise_utc}</p><p className="mt-2">Sunset: {chart.panchang.sunset_utc}</p><p className="mt-4 text-sm text-slate-400">UTC offset: {chart.birth.utc_offset}</p></Card></div>; }

export default function Page() {
  const [locale, setLocale] = useState<"en" | "hi">("en");
  return <LocaleShell locale={locale} setLocale={setLocale} />;
}

function LocaleShell({ locale, setLocale }: any) {
  return <NextIntlClientProvider locale={locale} messages={locale === "en" ? en : hi}><DashboardLocale locale={locale} setLocale={setLocale} /></NextIntlClientProvider>;
}

function DashboardLocale({ locale, setLocale }: any) {
  const t = useTranslations();
  return <Dashboard locale={locale} setLocale={setLocale} />;
}
