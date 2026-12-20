"use client";

import { useTranslations } from "next-intl";
import { Section, StandalonePage } from "../../components/SiteChrome";

export function PrivacyContent() {
  return (
    <StandalonePage>
      <Body />
    </StandalonePage>
  );
}

function Body() {
  const t = useTranslations();
  // The first six sections are the same copy the in-app Privacy tab shows, read from the
  // same keys rather than duplicated - two versions of a privacy notice would drift apart.
  const shared = [1, 2, 3, 4, 5, 6].map((n) => [t(`privacy.s${n}Title`), t(`privacy.s${n}Body`)]);
  return (
    <>
      <h1 className="mb-1 text-2xl font-semibold text-violet-100">{t("privacyPolicy.title")}</h1>
      <p className="mb-4 text-xs text-slate-500">{t("privacyPolicy.updated")}</p>
      <p className="mb-6 rounded-lg border border-emerald-400/20 bg-emerald-950/20 p-4 text-sm leading-relaxed text-emerald-50">
        {t("privacyPolicy.summary")}
      </p>

      {shared.map(([title, body]) => (
        <Section key={title} title={title}><p>{body}</p></Section>
      ))}

      <Section title={t("privacyPolicy.storageTitle")}><p>{t("privacyPolicy.storageBody")}</p></Section>
      <Section title={t("privacyPolicy.legalBasisTitle")}><p>{t("privacyPolicy.legalBasisBody")}</p></Section>
      <Section title={t("privacyPolicy.processorsTitle")}><p>{t("privacyPolicy.processorsBody")}</p></Section>
      <Section title={t("privacyPolicy.retentionTitle")}><p>{t("privacyPolicy.retentionBody")}</p></Section>
      <Section title={t("privacyPolicy.rightsTitle")}><p>{t("privacyPolicy.rightsBody")}</p></Section>
      <Section title={t("privacyPolicy.contactTitle")}><p>{t("privacyPolicy.contactBody")}</p></Section>
    </>
  );
}
