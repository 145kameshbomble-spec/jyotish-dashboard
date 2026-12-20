"use client";

import Link from "next/link";
import { useTranslations } from "next-intl";
import { SOURCE_URL, Section, StandalonePage } from "../../components/SiteChrome";

export function AboutContent() {
  return (
    <StandalonePage>
      <Body />
    </StandalonePage>
  );
}

function Body() {
  const t = useTranslations();
  return (
    <>
      <h1 className="mb-4 text-2xl font-semibold text-violet-100">{t("about.title")}</h1>
      <p className="mb-6 text-sm leading-relaxed text-slate-300">{t("about.intro")}</p>

      <Section title={t("about.nonCommercialTitle")}>
        <p>{t("about.nonCommercialBody")}</p>
      </Section>

      <Section title={t("about.licenceTitle")}>
        <p>{t("about.licenceBody")}</p>
      </Section>

      {/* The AGPL section 13 source offer. Linked from the footer of every page. */}
      <Section id="source" title={t("about.sourceTitle")}>
        {SOURCE_URL ? (
          <>
            <p>{t("about.sourceBody")}</p>
            <p>
              <a href={SOURCE_URL} target="_blank" rel="noreferrer noopener"
                 className="break-all text-violet-300 underline underline-offset-4">
                {SOURCE_URL}
              </a>
            </p>
          </>
        ) : (
          <p className="rounded-lg border border-amber-400/20 bg-amber-950/20 p-3 text-amber-100">
            {t("about.sourceMissing")}
          </p>
        )}
      </Section>

      <Section title={t("about.ephemerisTitle")}>
        <p>{t("about.ephemerisBody")}</p>
      </Section>

      <Section title={t("about.accuracyTitle")}>
        <p>{t("about.accuracyBody")}</p>
      </Section>

      <Section title={t("about.dataTitle")}>
        <p>{t("about.dataBody")}</p>
        <p>
          <Link href="/privacy" className="text-violet-300 underline underline-offset-4">
            {t("footer.privacy")}
          </Link>
          {" · "}
          <Link href="/terms" className="text-violet-300 underline underline-offset-4">
            {t("footer.terms")}
          </Link>
        </p>
      </Section>
    </>
  );
}
