"use client";

import { useTranslations } from "next-intl";
import { Section, StandalonePage } from "../../components/SiteChrome";

export function TermsContent() {
  return (
    <StandalonePage>
      <Body />
    </StandalonePage>
  );
}

const SECTIONS = ["nature", "decisions", "remedies", "accuracy", "use", "age", "changes"] as const;

function Body() {
  const t = useTranslations();
  return (
    <>
      <h1 className="mb-1 text-2xl font-semibold text-violet-100">{t("terms.title")}</h1>
      <p className="mb-6 text-xs text-slate-500">{t("terms.updated")}</p>

      {/* The two that matter most are first and highlighted: what this is, and when not
          to rely on it. Everything else is ordinary terms. */}
      <div className="mb-6 rounded-lg border border-amber-400/20 bg-amber-950/20 p-4 text-sm leading-relaxed text-amber-50">
        <p className="mb-2 font-medium">{t("terms.natureTitle")}</p>
        <p>{t("terms.natureBody")}</p>
      </div>
      <div className="mb-6 rounded-lg border border-amber-400/20 bg-amber-950/20 p-4 text-sm leading-relaxed text-amber-50">
        <p className="mb-2 font-medium">{t("terms.decisionsTitle")}</p>
        <p>{t("terms.decisionsBody")}</p>
      </div>

      {SECTIONS.filter((key) => key !== "nature" && key !== "decisions").map((key) => (
        <Section key={key} title={t(`terms.${key}Title`)}>
          <p>{t(`terms.${key}Body`)}</p>
        </Section>
      ))}
    </>
  );
}
