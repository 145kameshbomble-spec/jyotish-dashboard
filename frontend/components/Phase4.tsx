"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";

import { pick, pickList } from "./bilingual";

function Card({ title, children }: any) {
  return (
    <div className="rounded-2xl border border-violet-300/10 bg-slate-950/70 p-5">
      <h3 className="mb-3 text-sm font-medium text-violet-300">{title}</h3>
      {children}
    </div>
  );
}

const RATING_LABEL_KEY: Record<string, string> = { strong: "ratingStrong", moderate: "ratingModerate", weak: "ratingWeak" };
const STATUS_LABEL_KEY: Record<string, string> = { present: "statusPresent", cancelled: "statusCancelled", absent: "statusAbsent" };
const ACTION_LABEL_KEY: Record<string, string> = { strengthen: "actionStrengthen", pacify: "actionPacify" };

const CONFIDENCE_COLOR: Record<string, string> = {
  moderate: "bg-emerald-600/70", low: "bg-amber-600/70", none: "bg-slate-700",
};

// ---------------------------------------------------------------- Rectification

export function RectificationPanel({ birthRequest, eventTypes, onRun, result, loading, locale }: any) {
  const t = useTranslations();
  const [windowStart, setWindowStart] = useState("10:00");
  const [windowEnd, setWindowEnd] = useState("11:00");
  const [events, setEvents] = useState<{ type: string; date: string }[]>([
    { type: "marriage", date: "" },
  ]);

  const usable = events.filter((e) => e.type && e.date);

  function updateEvent(index: number, patch: Partial<{ type: string; date: string }>) {
    setEvents((current) => current.map((e, i) => (i === index ? { ...e, ...patch } : e)));
  }

  return (
    <div className="grid gap-4">
      <Card title={t("tabs.rectify")}>
        <p className="mb-3 text-xs text-slate-400">{t("labels.rectifyIntro")}</p>
        <div className="mb-4 grid grid-cols-2 gap-3">
          <label className="text-sm text-slate-300">{t("labels.windowStart")}
            <input type="time" value={windowStart} onChange={(e) => setWindowStart(e.target.value)}
                   className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2" />
          </label>
          <label className="text-sm text-slate-300">{t("labels.windowEnd")}
            <input type="time" value={windowEnd} onChange={(e) => setWindowEnd(e.target.value)}
                   className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2" />
          </label>
        </div>

        <p className="mb-2 text-xs text-slate-500">{t("labels.lifeEvents")}</p>
        <div className="space-y-2">
          {events.map((event, index) => (
            <div key={index} className="flex gap-2">
              <select value={event.type} onChange={(e) => updateEvent(index, { type: e.target.value })}
                      className="flex-1 rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm">
                {(eventTypes || []).map((option: any) => (
                  <option key={option.type} value={option.type}>{pick(option, "label", locale)}</option>
                ))}
              </select>
              <input type="date" value={event.date} onChange={(e) => updateEvent(index, { date: e.target.value })}
                     className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm" />
              <button onClick={() => setEvents((c) => c.filter((_, i) => i !== index))}
                      className="rounded-lg border border-slate-700 px-3 text-sm text-slate-400">x</button>
            </div>
          ))}
        </div>

        <div className="mt-3 flex gap-2">
          <button onClick={() => setEvents((c) => [...c, { type: eventTypes?.[0]?.type || "marriage", date: "" }])}
                  className="rounded-lg border border-slate-700 px-3 py-2 text-sm text-slate-300">
            {t("labels.addEvent")}
          </button>
          <button
            disabled={!birthRequest || usable.length === 0 || loading}
            onClick={() => onRun({ window_start: windowStart, window_end: windowEnd, life_events: usable })}
            className="rounded-lg bg-violet-600 px-4 py-2 text-sm font-medium text-white disabled:bg-violet-900 disabled:text-violet-200 disabled:cursor-not-allowed">
            {loading ? "..." : t("labels.runRectification")}
          </button>
        </div>
        {usable.length === 0 && <p className="mt-2 text-xs text-amber-300">{t("labels.needOneEvent")}</p>}
      </Card>

      {result && (
        <>
          <Card title={t("labels.confidence")}>
            <span className={`inline-block rounded-full px-3 py-1 text-xs font-medium text-white ${CONFIDENCE_COLOR[result.confidence.level]}`}>
              {t(`labels.confidence_${result.confidence.level}`)}
            </span>
            <p className="mt-2 text-sm text-slate-300">{pick(result.confidence, "note", locale)}</p>
            <p className="mt-3 rounded-lg border border-sky-400/20 bg-sky-950/30 p-2 text-xs text-sky-200">{pick(result, "note", locale)}</p>
          </Card>

          <Card title={t("labels.topCandidates")}>
            <div className="space-y-3">
              {result.top_candidates.map((candidate: any, index: number) => (
                <div key={index} className="rounded-xl border border-violet-300/10 bg-slate-900/50 p-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-medium text-violet-200">
                      {candidate.time_range.from} - {candidate.time_range.to}
                      <span className="ml-2 text-xs text-slate-500">({candidate.time_range.minutes} min)</span>
                    </span>
                    <span className="text-xs text-slate-400">score {candidate.score}</span>
                  </div>
                  <p className="mt-1 text-xs text-slate-400">
                    Lagna {candidate.lagna_sign} · D9 {candidate.d9_lagna} · D10 {candidate.d10_lagna} · {candidate.moon_nakshatra}
                  </p>
                  <details className="mt-2 text-xs text-slate-400">
                    <summary className="cursor-pointer text-violet-300">{t("labels.why")}</summary>
                    <ul className="mt-2 space-y-1">
                      {candidate.events.map((event: any, i: number) => (
                        <li key={i}>
                          <b>{pick(event, "label", locale)}</b> ({event.date}) - {event.score}
                          {pickList(event, "reasons", locale).length > 0 && `: ${pickList(event, "reasons", locale).join("; ")}`}
                        </li>
                      ))}
                    </ul>
                  </details>
                </div>
              ))}
            </div>
          </Card>

          <Card title={t("labels.readingsThatDiffer")}>
            <table className="w-full text-xs">
              <tbody>
                {result.readings_that_differ.map((row: any) => (
                  <tr key={row.field} className="border-t border-slate-800">
                    <td className="py-2 pr-3 text-slate-300">{pick(row, "label", locale)}</td>
                    {Object.entries(row.values).map(([time, value]: any) => (
                      <td key={time} className={`py-2 pr-3 ${row.differs ? "text-amber-300" : "text-slate-500"}`}>{value}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
        </>
      )}
    </div>
  );
}

// ---------------------------------------------------------------- Kundli Milan

export function MatchingPanel({ birthRequest, onRun, result, loading, locale }: any) {
  const t = useTranslations();
  const [partner, setPartner] = useState({
    name: "Partner", date_of_birth: "1992-05-14", time_of_birth: "09:20",
    latitude: 19.076, longitude: 72.8777, timezone: "Asia/Kolkata",
  });

  return (
    <div className="grid gap-4">
      <Card title={t("tabs.matching")}>
        <p className="mb-3 text-xs text-slate-400">{t("labels.matchingIntro")}</p>
        <div className="grid gap-3 sm:grid-cols-2">
          <label className="text-sm text-slate-300">{t("form.name")}
            <input value={partner.name} onChange={(e) => setPartner({ ...partner, name: e.target.value })}
                   className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2" />
          </label>
          <label className="text-sm text-slate-300">{t("form.date")}
            <input type="date" value={partner.date_of_birth} onChange={(e) => setPartner({ ...partner, date_of_birth: e.target.value })}
                   className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2" />
          </label>
          <label className="text-sm text-slate-300">{t("form.time")}
            <input type="time" value={partner.time_of_birth} onChange={(e) => setPartner({ ...partner, time_of_birth: e.target.value })}
                   className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2" />
          </label>
          <label className="text-sm text-slate-300">{t("form.timezone")}
            <input value={partner.timezone} onChange={(e) => setPartner({ ...partner, timezone: e.target.value })}
                   className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2" />
          </label>
          <label className="text-sm text-slate-300">Latitude
            <input type="number" step="0.0001" value={partner.latitude} onChange={(e) => setPartner({ ...partner, latitude: Number(e.target.value) })}
                   className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2" />
          </label>
          <label className="text-sm text-slate-300">Longitude
            <input type="number" step="0.0001" value={partner.longitude} onChange={(e) => setPartner({ ...partner, longitude: Number(e.target.value) })}
                   className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2" />
          </label>
        </div>
        <button disabled={!birthRequest || loading} onClick={() => onRun(partner)}
                className="mt-3 rounded-lg bg-violet-600 px-4 py-2 text-sm font-medium text-white disabled:bg-violet-900 disabled:text-violet-200 disabled:cursor-not-allowed">
          {loading ? "..." : t("labels.runMatching")}
        </button>
      </Card>

      {result && (
        <>
          <Card title={t("labels.gunaTotal")}>
            <p className="text-3xl font-semibold text-violet-100">
              {result.ashtakoota.total_points} <span className="text-base text-slate-400">/ {result.ashtakoota.max_points}</span>
            </p>
            <p className="mt-2 text-sm text-slate-300">{pick(result, "summary", locale)}</p>
            <p className="mt-3 rounded-lg border border-sky-400/20 bg-sky-950/30 p-2 text-xs text-sky-200">{pick(result, "disclaimer", locale)}</p>
          </Card>

          <Card title="Ashtakoota">
            <table className="w-full text-sm">
              <tbody>
                {result.ashtakoota.kootas.map((koota: any) => (
                  <tr key={koota.koota} className="border-t border-slate-800">
                    <td className="py-2 capitalize text-slate-300">{koota.koota.replace(/_/g, " ")}</td>
                    <td className="py-2 text-right text-violet-200">{koota.points}/{koota.max_points}</td>
                    <td className="py-2 pl-3 text-xs text-slate-500">
                      {pick(koota, "detail", locale)}
                      {koota.simplified && <span className="ml-2 rounded-full border border-amber-500/40 px-2 py-0.5 text-[10px] text-amber-300">{t("labels.simplified")}</span>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {result.ashtakoota.exceptions_applied.length > 0 && (
              <div className="mt-3">
                <p className="mb-1 text-xs text-slate-500">{t("labels.classicalExceptions")}</p>
                <ul className="space-y-1 text-xs text-emerald-300">
                  {result.ashtakoota.exceptions_applied.map((e: any, i: number) => <li key={i}>- {pick(e, "detail", locale)}</li>)}
                </ul>
              </div>
            )}
          </Card>

          <Card title="Manglik">
            <p className="text-sm text-slate-300">{pick(result.manglik, "summary", locale)}</p>
            <p className="mt-2 text-xs text-slate-500">
              {t("labels.bride")}: {t(`labels.${STATUS_LABEL_KEY[result.manglik.bride.status]}`)} · {t("labels.groom")}: {t(`labels.${STATUS_LABEL_KEY[result.manglik.groom.status]}`)}
            </p>
          </Card>

          <Card title={t("labels.beyondGunas")}>
            {pickList(result.beyond_gunas, "supporting_factors", locale).length > 0 && (
              <>
                <p className="mb-1 text-xs text-slate-500">{t("labels.whatSupports")}</p>
                <ul className="mb-3 space-y-1 text-xs text-emerald-300">
                  {pickList(result.beyond_gunas, "supporting_factors", locale).map((s: string, i: number) => <li key={i}>+ {s}</li>)}
                </ul>
              </>
            )}
            {pickList(result.beyond_gunas, "areas_to_work_on", locale).length > 0 && (
              <>
                <p className="mb-1 text-xs text-slate-500">{t("labels.whatToWorkOn")}</p>
                <ul className="space-y-1 text-xs text-amber-300">
                  {pickList(result.beyond_gunas, "areas_to_work_on", locale).map((s: string, i: number) => <li key={i}>~ {s}</li>)}
                </ul>
              </>
            )}
            <p className="mt-3 text-xs text-slate-500">
              D9: {result.beyond_gunas.navamsha_lagna.bride} / {result.beyond_gunas.navamsha_lagna.groom}
            </p>
          </Card>
        </>
      )}
    </div>
  );
}

// ---------------------------------------------------------------- Numerology

export function NumerologyPanel({ result, loading, locale }: any) {
  const t = useTranslations();
  if (!result) return <p className="text-sm text-slate-400">{loading ? t("labels.loadingForecast") : ""}</p>;

  const entries = [
    ["nameNumber", result.name_number],
    ["birthNumber", result.birth_number],
    ["destinyNumber", result.destiny_number],
  ] as const;

  return (
    <div className="grid gap-4">
      <div className="rounded-xl border border-sky-400/20 bg-sky-950/30 p-3 text-xs text-sky-200">
        {pick(result, "note", locale)}
      </div>
      <div className="grid gap-4 sm:grid-cols-3">
        {entries.map(([key, value]: any) => (
          <Card key={key} title={t(`labels.${key}`)}>
            <p className="text-3xl font-semibold text-violet-100">{value.single_digit ?? "-"}</p>
            {value.compound_number && (
              <p className="mt-1 text-xs text-slate-500">{t("labels.compound")}: {value.compound_number}</p>
            )}
            <p className="mt-2 text-sm text-slate-300">{pick(value, "single_digit_meaning", locale)}</p>
            {value.compound_number && !pick(value, "compound_meaning", locale) && (
              <p className="mt-2 text-xs text-amber-300">{t("labels.compoundPending")}</p>
            )}
          </Card>
        ))}
      </div>
      <p className="text-xs text-slate-500">
        {t("labels.source")}: {result.source.text} · {result.source_status}
      </p>
    </div>
  );
}

// ---------------------------------------------------------------- Printable report

export function ReportView({ chart, monthlyForecast, locale }: any) {
  const t = useTranslations();
  if (!chart) return null;

  const planets = chart.planets || [];
  const areas = Object.values(chart.life_areas || {});
  const activeYogas = (chart.yogas || []).filter((y: any) => y.status !== "absent");
  const activeDoshas = (chart.doshas || []).filter((d: any) => d.status !== "absent");

  return (
    <div className="grid gap-4">
      <div className="no-print">
        <button onClick={() => window.print()} className="rounded-lg bg-violet-600 px-4 py-2 text-sm font-medium text-white">
          {t("labels.downloadPdf")}
        </button>
        <p className="mt-2 text-xs text-slate-500">{t("labels.pdfHint")}</p>
      </div>

      <div id="printable-report" className="space-y-5 rounded-2xl border border-violet-300/10 bg-slate-950/70 p-6 print:border-0 print:bg-white print:p-0 print:text-black">
        <header className="border-b border-slate-700 pb-3 print:border-slate-300">
          <h1 className="text-2xl font-semibold text-violet-100 print:text-black">{chart.name}</h1>
          <p className="text-sm text-slate-400 print:text-slate-700">
            {chart.birth.datetime_local} · {chart.birth.timezone} (UTC {chart.birth.utc_offset})
          </p>
          <p className="text-sm text-slate-400 print:text-slate-700">
            {t("labels.lagna")}: {chart.lagna.sign} {chart.lagna.degree.toFixed(2)}° · {t("labels.moonNakshatra")}: {chart.panchang.nakshatra}
          </p>
        </header>

        <section>
          <h2 className="mb-2 text-sm font-medium text-violet-300 print:text-black">{t("tabs.planets")}</h2>
          <table className="w-full text-xs">
            <thead><tr className="text-slate-400 print:text-slate-700">
              {["Planet", "Sign", "Deg", "Nakshatra", "House", "Dignity"].map((h) => <th key={h} className="py-1 text-left">{h}</th>)}
            </tr></thead>
            <tbody>
              {planets.map((p: any) => (
                <tr key={p.name} className="border-t border-slate-800 print:border-slate-300">
                  <td className="py-1">{p.name}</td><td>{p.sign}</td><td>{p.degree.toFixed(2)}</td>
                  <td>{p.nakshatra}</td><td>{p.house}</td><td>{p.dignity}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>

        <section>
          <h2 className="mb-2 text-sm font-medium text-violet-300 print:text-black">{t("tabs.dasha")}</h2>
          <ul className="text-xs">
            {(chart.dasha?.mahadashas || []).slice(0, 5).map((m: any) => (
              <li key={m.start}>{m.lord}: {m.start.slice(0, 10)} - {m.end.slice(0, 10)}</li>
            ))}
          </ul>
        </section>

        <section>
          <h2 className="mb-2 text-sm font-medium text-violet-300 print:text-black">{t("tabs.life_areas")}</h2>
          {areas.map((area: any) => (
            <div key={area.area} className="mb-2">
              <p className="text-sm"><b>{locale === "hi" ? area.title_hi : area.title_en}</b> - {t(`labels.${RATING_LABEL_KEY[area.strength_rating]}`)}</p>
              <p className="text-xs text-slate-400 print:text-slate-700">{pick(area, "summary", locale)}</p>
              {pick(area, "professional_advice", locale) && (
                <p className="text-xs italic text-sky-300 print:text-slate-600">{pick(area, "professional_advice", locale)}</p>
              )}
            </div>
          ))}
        </section>

        <section>
          <h2 className="mb-2 text-sm font-medium text-violet-300 print:text-black">{t("tabs.yogas")}</h2>
          <ul className="space-y-1 text-xs">
            {[...activeYogas, ...activeDoshas].map((rule: any) => (
              <li key={rule.id}>
                <b>{rule.id.replace(/_/g, " ")}</b> ({t(`labels.${STATUS_LABEL_KEY[rule.status]}`)}) - {pick(rule, "result", locale)}
              </li>
            ))}
          </ul>
        </section>

        {monthlyForecast && (
          <section>
            <h2 className="mb-2 text-sm font-medium text-violet-300 print:text-black">{t("tabs.year_ahead")}</h2>
            <table className="w-full text-[10px]">
              <thead><tr><th className="text-left"> </th>{monthlyForecast.months.map((m: any) => <th key={m.month}>{m.month.slice(5)}</th>)}</tr></thead>
              <tbody>
                {Object.entries(monthlyForecast.areas).map(([area, months]: [string, any]) => (
                  <tr key={area}>
                    <td className="pr-2 text-left">{chart.life_areas[area].title_en}</td>
                    {months.map((m: any, i: number) => <td key={i} className="text-center">{m.score > 0 ? "+" : ""}{m.score}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        )}

        <section>
          <h2 className="mb-2 text-sm font-medium text-violet-300 print:text-black">{t("tabs.remedies")}</h2>
          {(chart.remedies?.planets || []).map((r: any) => (
            <div key={r.planet} className="mb-2 text-xs">
              <p><b>{r.planet}</b> ({t(`labels.${ACTION_LABEL_KEY[r.action]}`)}) - {pick(r, "reason", locale)}</p>
              <ul className="ml-3">
                {r.tiers.map((tier: any) => <li key={tier.tier}>- {pick(tier, "remedy", locale)}</li>)}
              </ul>
            </div>
          ))}
        </section>

        <footer className="border-t border-slate-700 pt-3 text-[10px] text-slate-500 print:border-slate-300 print:text-slate-600">
          {t("labels.reportFooter")}
        </footer>
      </div>
    </div>
  );
}
