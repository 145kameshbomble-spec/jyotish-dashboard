"use client";

/**
 * Shared shell for the standalone pages (/about, /privacy, /terms).
 *
 * These are real routes rather than tabs inside the dashboard for three reasons: the
 * AGPL's source offer has to be reachable without running any of the app, search
 * engines should be able to index them, and a legal page that only exists as client
 * state cannot be linked to. They carry their own locale state because the dashboard's
 * language toggle lives in React state, not in the URL - both read and write the same
 * localStorage key so the choice follows you between them.
 */

import Link from "next/link";
import { NextIntlClientProvider, useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import en from "../messages/en.json";
import hi from "../messages/hi.json";

export type Locale = "en" | "hi";

export const LOCALE_STORAGE_KEY = "jyotish.locale";

export function readStoredLocale(): Locale {
  // Storage can throw outright in a private window or when site data is blocked, so a
  // failure here must leave the page rendering in English rather than breaking it.
  try {
    return window.localStorage.getItem(LOCALE_STORAGE_KEY) === "hi" ? "hi" : "en";
  } catch {
    return "en";
  }
}

export function storeLocale(locale: Locale) {
  try {
    window.localStorage.setItem(LOCALE_STORAGE_KEY, locale);
  } catch {
    /* nothing to do: the preference simply will not survive a reload */
  }
}

/** The repository URL the AGPL source offer points at. Empty until it is configured. */
export const SOURCE_URL = process.env.NEXT_PUBLIC_SOURCE_URL || "";

export function SiteFooter() {
  const t = useTranslations();
  return (
    <footer className="no-print mt-10 border-t border-violet-300/10 px-4 py-6 text-sm sm:px-8">
      <div className="mx-auto flex max-w-7xl flex-col gap-3 text-slate-400">
        <nav className="flex flex-wrap items-center gap-x-5 gap-y-2">
          {SOURCE_URL ? (
            <a href={SOURCE_URL} target="_blank" rel="noreferrer noopener"
               className="text-violet-300 underline underline-offset-4">
              {t("footer.sourceCode")}
            </a>
          ) : (
            // The offer still has to be visible; /about explains how to obtain the source.
            <Link href="/about#source" className="text-violet-300 underline underline-offset-4">
              {t("footer.sourceCodeNotConfigured")}
            </Link>
          )}
          <Link href="/about" className="hover:text-violet-200">{t("footer.about")}</Link>
          <Link href="/privacy" className="hover:text-violet-200">{t("footer.privacy")}</Link>
          <Link href="/terms" className="hover:text-violet-200">{t("footer.terms")}</Link>
        </nav>
        <p className="text-xs text-slate-500">{t("footer.licence")}</p>
      </div>
    </footer>
  );
}

/** Header + footer + language toggle for a standalone page. */
export function StandalonePage({ children }: { children: React.ReactNode }) {
  const [locale, setLocale] = useState<Locale>("en");

  // Read after mount, not during render: the page is prerendered as static HTML and
  // reading storage during render would make the server and client markup disagree.
  useEffect(() => setLocale(readStoredLocale()), []);

  function toggle() {
    const next: Locale = locale === "en" ? "hi" : "en";
    setLocale(next);
    storeLocale(next);
  }

  return (
    <NextIntlClientProvider locale={locale} timeZone="UTC" messages={locale === "en" ? en : hi}>
      <div className="min-h-screen bg-[radial-gradient(circle_at_top,_#1e1b4b_0,_#080d1a_42%)]">
        <StandaloneHeader locale={locale} onToggle={toggle} />
        <main id="main-content" className="mx-auto max-w-3xl px-4 py-8 sm:px-8">{children}</main>
        <SiteFooter />
      </div>
    </NextIntlClientProvider>
  );
}

function StandaloneHeader({ locale, onToggle }: { locale: Locale; onToggle: () => void }) {
  const t = useTranslations();
  return (
    <header className="no-print border-b border-violet-300/10 px-4 py-5 sm:px-8">
      <div className="mx-auto flex max-w-3xl items-center justify-between gap-4">
        <Link href="/" className="text-lg font-semibold text-violet-100">✦ {t("app.title")}</Link>
        <div className="flex items-center gap-2">
          <Link href="/" className="rounded-full border border-violet-400/30 px-4 py-2 text-sm text-violet-100">
            {t("footer.backToDashboard")}
          </Link>
          <button onClick={onToggle} className="rounded-full border border-violet-400/30 px-4 py-2 text-sm text-violet-100">
            {locale === "en" ? "हिंदी" : "English"}
          </button>
        </div>
      </div>
    </header>
  );
}

/** One titled block of prose. */
export function Section({ id, title, children }: { id?: string; title: string; children: React.ReactNode }) {
  return (
    <section id={id} className="mb-6 rounded-2xl border border-violet-300/10 bg-slate-950/70 p-5">
      <h2 className="mb-2 text-base font-medium text-violet-200">{title}</h2>
      <div className="space-y-3 text-sm leading-relaxed text-slate-300">{children}</div>
    </section>
  );
}
