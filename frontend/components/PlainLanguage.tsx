"use client";

/**
 * The plain-language layer.
 *
 * The rest of the app is written for someone who already knows the vocabulary. These
 * pieces are for someone who does not: everyday words first, the Sanskrit term kept
 * alongside rather than dropped, and an explanation one tap away instead of assumed.
 */

import { useTranslations } from "next-intl";
import { useState } from "react";
import { pickList } from "./bilingual";

/** A label with its technical name and a tap-to-open explanation. */
export function Term({ label, term, glossaryKey }: { label: string; term?: string; glossaryKey: string }) {
  const t = useTranslations();
  const [open, setOpen] = useState(false);
  return (
    <span className="inline-flex flex-wrap items-baseline gap-x-1.5">
      <span>{label}</span>
      {term && <span className="text-xs font-normal text-slate-500">({term})</span>}
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        aria-label={`${t("glossary.whatIsThis")} ${label}`}
        className="rounded-full border border-slate-600 px-1.5 text-[10px] leading-4 text-slate-400 hover:border-violet-400 hover:text-violet-300"
      >
        ?
      </button>
      {open && (
        <span className="mt-2 block w-full rounded-lg border border-slate-700 bg-slate-900/80 p-3 text-xs font-normal leading-relaxed text-slate-300">
          {t(`glossary.${glossaryKey}`)}
        </span>
      )}
    </span>
  );
}

/**
 * The period running now, computed in the browser.
 *
 * The backend sends this in `plain_summary`, but during a deploy the frontend can be
 * newer than the API. Falling back to `mahadashas[0]` would show the period the person
 * was BORN into - the exact wrong answer this was just fixed for - so the fallback does
 * the same lookup locally rather than reaching for the first element.
 */
export function currentMahadasha(chart: any) {
  const periods = chart?.dasha?.mahadashas ?? [];
  if (periods.length === 0) return null;
  const now = Date.now();
  const found = periods.find((p: any) => Date.parse(p.start) <= now && now < Date.parse(p.end));
  if (found) return found;
  return now < Date.parse(periods[0].start) ? periods[0] : periods[periods.length - 1];
}

function Card({ title, children }: { title: React.ReactNode; children: React.ReactNode }) {
  return (
    <div className="rounded-2xl border border-violet-300/10 bg-slate-950/70 p-5">
      <h3 className="mb-3 text-sm font-medium text-violet-300">{title}</h3>
      {children}
    </div>
  );
}

export function PlainOverview({ chart, locale }: any) {
  const t = useTranslations();
  const summary = chart.plain_summary;
  const sensitivity = chart.birth_time_sensitivity?.length ? chart.birth_time_sensitivity : null;
  const uncertainty = chart.birth?.uncertainty_minutes ?? 0;
  const localPeriod = currentMahadasha(chart);

  return (
    <div className="grid gap-4">
      {/* Prose before data: the first thing a reader meets should be sentences they can
          understand, not four labels they have to look up. */}
      {summary && (
        <section className="rounded-2xl border border-violet-300/20 bg-violet-950/20 p-5">
          <h3 className="mb-3 text-sm font-medium text-violet-200">{t("overview.summaryTitle")}</h3>
          <div className="space-y-3 text-sm leading-relaxed text-slate-200">
            {pickList(summary, "paragraphs", locale).map((para: string, i: number) => (
              <p key={i}>{para}</p>
            ))}
          </div>
        </section>
      )}

      {/* The single most common confusion there is, answered before it happens. */}
      {summary?.star_sign_note_en && (
        <section className="rounded-2xl border border-sky-400/20 bg-sky-950/20 p-5">
          <h3 className="mb-2 text-sm font-medium text-sky-200">{t("overview.starSignTitle")}</h3>
          <p className="text-sm leading-relaxed text-sky-50">
            {locale === "hi" ? summary.star_sign_note_hi : summary.star_sign_note_en}
          </p>
        </section>
      )}

      <div className="grid gap-4 sm:grid-cols-2">
        <Card title={<Term label={t("overview.risingSign")} term={t("overview.risingSignShort")} glossaryKey="lagna" />}>
          <p className="text-2xl text-slate-100">{chart.lagna.sign}</p>
          <p className="text-xs text-slate-500">{chart.lagna.degree.toFixed(2)}°</p>
        </Card>

        <Card title={<Term label={t("overview.moonSign")} term={t("overview.moonSignShort")} glossaryKey="rashi" />}>
          <p className="text-2xl text-slate-100">{chart.planets.find((p: any) => p.name === "Moon")?.sign}</p>
        </Card>

        <Card title={<Term label={t("overview.nakshatra")} term={t("overview.nakshatraShort")} glossaryKey="nakshatra" />}>
          <p className="text-xl text-slate-100">{chart.panchang.nakshatra}</p>
          <p className="text-xs text-slate-500">{t("overview.pada")} {chart.panchang.pada}</p>
        </Card>

        {/* Never mahadashas[0] - that is the period the person was BORN into, which for
            anyone past infancy ended years ago. */}
        <Card title={<Term label={t("overview.currentPeriod")} term={t("overview.currentPeriodShort")} glossaryKey="mahadasha" />}>
          <p className="text-xl text-slate-100">{summary?.mahadasha_lord ?? localPeriod?.lord ?? "-"}</p>
          {(summary?.mahadasha_until || localPeriod?.end) && (
            <p className="text-xs text-slate-500">
              {t("overview.until")} {summary?.mahadasha_until ?? localPeriod.end.slice(0, 10)}
            </p>
          )}
        </Card>

        {summary?.tropical_sun_sign && (
          <Card title={<Term label={t("overview.sunSign")} glossaryKey="sunSign" />}>
            <p className="text-xl text-slate-100">{summary.tropical_sun_sign}</p>
          </Card>
        )}
      </div>

      {sensitivity && uncertainty > 0 && (
        <section className="rounded-xl border border-amber-400/20 bg-amber-950/20 p-4 text-sm text-amber-100">
          <p className="mb-1 font-medium">{t("overview.sensitivityTitle")}</p>
          <p>{t("overview.sensitivityBody", { minutes: uncertainty })}</p>
        </section>
      )}
    </div>
  );
}
