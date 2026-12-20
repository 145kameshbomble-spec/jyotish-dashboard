"use client";

import { useEffect, useRef, useState } from "react";
import { useTranslations } from "next-intl";

import { pick } from "./bilingual";

function Card({ title, children }: any) {
  return (
    <section className="rounded-2xl border border-violet-300/10 bg-slate-950/70 p-5">
      <h3 className="mb-3 text-sm font-medium text-violet-300">{title}</h3>
      {children}
    </section>
  );
}

// ------------------------------------------------------------------- KP mode

export function KpPanel({ report, loading, locale }: any) {
  const t = useTranslations();
  const [house, setHouse] = useState(1);
  if (!report) return <p className="text-sm text-slate-400">{loading ? t("labels.loadingForecast") : ""}</p>;

  const significators = report.significators[String(house)] ?? report.significators[house];

  return (
    <div className="grid gap-4">
      <div className="rounded-xl border border-sky-400/20 bg-sky-950/30 p-3 text-xs text-sky-200">
        {pick(report, "note", locale)}
      </div>

      <Card title={t("labels.kpCusps")}>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <caption className="sr-only">{t("labels.kpCusps")}</caption>
            <thead>
              <tr className="text-slate-400">
                {[t("labels.house"), t("labels.sign"), t("labels.starLord"), t("labels.subLord"), t("labels.subSubLord")].map((h) => (
                  <th key={h} scope="col" className="py-1 text-left">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {report.cusps.map((cusp: any) => (
                <tr key={cusp.house} className="border-t border-slate-800">
                  <th scope="row" className="py-1 text-left font-normal text-slate-300">{cusp.house}</th>
                  <td>{cusp.sign} {(cusp.longitude % 30).toFixed(2)}°</td>
                  <td>{cusp.star_lord}</td>
                  <td className="text-violet-200">{cusp.sub_lord}</td>
                  <td>{cusp.sub_sub_lord}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <Card title={t("tabs.planets")}>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="text-slate-400">
                {[t("tabs.planets"), t("labels.sign"), t("labels.house"), t("labels.starLord"), t("labels.subLord"), t("labels.subSubLord")].map((h) => (
                  <th key={h} scope="col" className="py-1 text-left">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {report.planets.map((planet: any) => (
                <tr key={planet.planet} className="border-t border-slate-800">
                  <th scope="row" className="py-1 text-left font-normal text-slate-300">
                    {planet.planet}{planet.retrograde ? " (R)" : ""}
                  </th>
                  <td>{planet.sign}</td>
                  <td>{planet.house}</td>
                  <td>{planet.star_lord}</td>
                  <td className="text-violet-200">{planet.sub_lord}</td>
                  <td>{planet.sub_sub_lord}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <Card title={t("labels.significators")}>
        <label className="text-sm text-slate-300">
          {t("labels.house")}
          <select value={house} onChange={(e) => setHouse(Number(e.target.value))}
                  className="ml-2 rounded-lg border border-slate-700 bg-slate-900 px-3 py-1">
            {Array.from({ length: 12 }, (_, i) => i + 1).map((h) => <option key={h} value={h}>{h}</option>)}
          </select>
        </label>
        {significators && (
          <dl className="mt-3 space-y-1 text-xs">
            <div className="flex gap-2"><dt className="w-64 text-slate-500">A - {t("labels.levelA")}</dt><dd>{significators.level_a_in_star_of_occupants.join(", ") || "-"}</dd></div>
            <div className="flex gap-2"><dt className="w-64 text-slate-500">B - {t("labels.levelB")}</dt><dd>{significators.level_b_occupants.join(", ") || "-"}</dd></div>
            <div className="flex gap-2"><dt className="w-64 text-slate-500">C - {t("labels.levelC")}</dt><dd>{significators.level_c_in_star_of_house_lord.join(", ") || "-"}</dd></div>
            <div className="flex gap-2"><dt className="w-64 text-slate-500">D - {t("labels.levelD")}</dt><dd>{significators.level_d_house_lord}</dd></div>
          </dl>
        )}
      </Card>

      <Card title={t("labels.rulingPlanets")}>
        <p className="text-sm text-violet-100">{report.ruling_planets.unique.join(" · ")}</p>
        <dl className="mt-2 space-y-1 text-xs text-slate-400">
          {Object.entries(report.ruling_planets.planets).map(([key, value]: any) => (
            <div key={key} className="flex gap-2">
              <dt className="w-48 text-slate-500">{key.replace(/_/g, " ")}</dt><dd>{value}</dd>
            </div>
          ))}
        </dl>
      </Card>
    </div>
  );
}

// ------------------------------------------------------------- Ask your chart

export function AskPanel({ onAsk, locale }: any) {
  const t = useTranslations();
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const [history, setHistory] = useState<any[]>([]);
  const [failed, setFailed] = useState(false);
  const liveRegion = useRef<HTMLDivElement>(null);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    const asked = question.trim();
    if (!asked || busy) return;
    setBusy(true);
    setFailed(false);
    try {
      const result = await onAsk(asked);
      // A non-answer from the engine still has `answered`; anything else is a transport
      // or server failure and must not be rendered as if it were a reading.
      if (!result || typeof result.answered !== "boolean") throw new Error("bad response");
      setHistory((current) => [...current, { question: asked, result }]);
      setQuestion("");
    } catch {
      // Without this the button would stay disabled on "..." forever and the question
      // would look like it had simply been swallowed.
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="grid gap-4">
      <Card title={t("tabs.ask")}>
        <p className="mb-3 text-xs text-slate-400">{t("labels.askIntro")}</p>
        <form onSubmit={submit} className="flex gap-2">
          <label htmlFor="ask-input" className="sr-only">{t("labels.askPlaceholder")}</label>
          <input id="ask-input" value={question} onChange={(e) => setQuestion(e.target.value)}
                 placeholder={t("labels.askPlaceholder")} maxLength={500}
                 className="flex-1 rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm" />
          <button type="submit" disabled={busy || !question.trim()}
                  className="rounded-lg bg-violet-600 px-4 py-2 text-sm font-medium text-white disabled:bg-violet-900 disabled:text-violet-200 disabled:cursor-not-allowed">
            {busy ? "..." : t("labels.askButton")}
          </button>
        </form>
        {failed && <p role="alert" className="mt-2 text-sm text-rose-300">{t("labels.askFailed")}</p>}
        <div className="mt-2 flex flex-wrap gap-2">
          {[t("labels.askExample1"), t("labels.askExample2"), t("labels.askExample3")].map((example) => (
            <button key={example} type="button" onClick={() => setQuestion(example)}
                    className="rounded-full border border-slate-700 px-3 py-1 text-xs text-slate-400">
              {example}
            </button>
          ))}
        </div>
      </Card>

      <div ref={liveRegion} aria-live="polite" className="grid gap-3">
        {history.map((entry, index) => (
          <Card key={index} title={entry.question}>
            <p className="text-sm text-slate-200">{pick(entry.result, "answer", locale)}</p>
            {entry.result.answered ? (
              <details className="mt-3 text-xs text-slate-400">
                <summary className="cursor-pointer text-violet-300">
                  {t("labels.basedOn")} ({entry.result.citations.length})
                </summary>
                <ul className="mt-2 space-y-1">
                  {entry.result.citations.map((citation: any) => (
                    <li key={citation.id}>
                      <code className="text-slate-300">{citation.id}</code> - {citation.source?.text}
                      <span className="ml-2 rounded-full border border-slate-700 px-2 py-0.5 text-[10px]">{citation.source_status}</span>
                    </li>
                  ))}
                </ul>
              </details>
            ) : (
              <p className="mt-2 text-xs text-amber-300">{t("labels.noAnswerFromChart")}</p>
            )}
          </Card>
        ))}
      </div>
    </div>
  );
}

// --------------------------------------------------------- Account & privacy

export function AccountPanel({ api, birthRequest, locale }: any) {
  const t = useTranslations();
  const [email, setEmail] = useState("");
  const [sessionToken, setSessionToken] = useState<string | null>(null);
  const [accountEmail, setAccountEmail] = useState<string | null>(null);
  const [profiles, setProfiles] = useState<any[]>([]);
  const [status, setStatus] = useState<string>("");
  const [devLink, setDevLink] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);

  useEffect(() => {
    try {
      const stored = localStorage.getItem("jyotish_session");
      if (stored) {
        const parsed = JSON.parse(stored);
        setSessionToken(parsed.token);
        setAccountEmail(parsed.email);
      }
    } catch { /* private browsing */ }
  }, []);

  useEffect(() => {
    const token = new URLSearchParams(window.location.search).get("magic_token");
    if (token) verify(token);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => { if (sessionToken) refreshProfiles(sessionToken); }, [sessionToken]);

  async function call(path: string, options: RequestInit = {}) {
    const headers: Record<string, string> = { "Content-Type": "application/json", ...(options.headers as any) };
    if (sessionToken) headers.Authorization = `Bearer ${sessionToken}`;
    const res = await fetch(`${api}${path}`, { ...options, headers });
    if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || "Request failed");
    return res.json();
  }

  async function requestLink(event: React.FormEvent) {
    event.preventDefault();
    setStatus(""); setDevLink(null);
    try {
      const result = await call("/api/auth/magic-link", { method: "POST", body: JSON.stringify({ email }) });
      setStatus(pick(result, "message", locale));
      if (result.development_link) setDevLink(result.development_link);
    } catch (e: any) { setStatus(e.message); }
  }

  async function verify(token: string) {
    try {
      const res = await fetch(`${api}/api/auth/verify`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ token }),
      });
      if (!res.ok) throw new Error((await res.json()).detail);
      const result = await res.json();
      setSessionToken(result.session_token);
      setAccountEmail(result.email);
      try { localStorage.setItem("jyotish_session", JSON.stringify({ token: result.session_token, email: result.email })); } catch {}
      setStatus("");
      window.history.replaceState({}, "", window.location.pathname);
    } catch (e: any) { setStatus(e.message); }
  }

  async function refreshProfiles(token: string) {
    try {
      const res = await fetch(`${api}/api/account/profiles`, { headers: { Authorization: `Bearer ${token}` } });
      if (res.ok) setProfiles((await res.json()).profiles);
    } catch { /* offline */ }
  }

  async function saveCurrent() {
    if (!birthRequest) return;
    try {
      await call("/api/account/profiles", {
        method: "POST",
        body: JSON.stringify({ label: birthRequest.name || "Profile", relationship: null, birth_data: birthRequest }),
      });
      await refreshProfiles(sessionToken!);
      setStatus(t("labels.profileSaved"));
    } catch (e: any) { setStatus(e.message); }
  }

  async function removeProfile(id: number) {
    try {
      await call(`/api/account/profiles/${id}`, { method: "DELETE" });
      await refreshProfiles(sessionToken!);
    } catch (e: any) { setStatus(e.message); }
  }

  async function exportData() {
    try {
      const data = await call("/api/account/export");
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = "jyotish-dashboard-export.json";
      anchor.click();
      URL.revokeObjectURL(url);
    } catch (e: any) { setStatus(e.message); }
  }

  async function deleteEverything() {
    try {
      const result = await call("/api/account", { method: "DELETE" });
      setStatus(pick(result, "message", locale));
      signOutLocal();
    } catch (e: any) { setStatus(e.message); }
  }

  function signOutLocal() {
    setSessionToken(null); setAccountEmail(null); setProfiles([]); setConfirmDelete(false);
    try { localStorage.removeItem("jyotish_session"); } catch {}
  }

  return (
    <div className="grid gap-4">
      <div className="rounded-xl border border-sky-400/20 bg-sky-950/30 p-3 text-xs text-sky-200">
        {t("labels.accountOptional")}
      </div>

      {!sessionToken ? (
        <Card title={t("labels.signIn")}>
          <form onSubmit={requestLink} className="flex flex-wrap gap-2">
            <label htmlFor="account-email" className="sr-only">{t("labels.emailAddress")}</label>
            <input id="account-email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)}
                   placeholder={t("labels.emailAddress")}
                   className="flex-1 rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm" />
            <button type="submit" className="rounded-lg bg-violet-600 px-4 py-2 text-sm font-medium text-white">
              {t("labels.sendMagicLink")}
            </button>
          </form>
          {status && <p className="mt-2 text-xs text-slate-300">{status}</p>}
          {devLink && (
            <p className="mt-2 break-all text-xs text-amber-300">
              {t("labels.devLinkNotice")} <button onClick={() => verify(devLink.split("magic_token=")[1])}
                className="underline">{t("labels.useDevLink")}</button>
            </p>
          )}
        </Card>
      ) : (
        <>
          <Card title={t("labels.signedInAs")}>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="text-sm text-slate-200">{accountEmail}</p>
              <button onClick={signOutLocal} className="rounded-lg border border-slate-700 px-3 py-1 text-xs text-slate-300">
                {t("labels.signOut")}
              </button>
            </div>
            {status && <p className="mt-2 text-xs text-slate-300">{status}</p>}
          </Card>

          <Card title={t("labels.savedProfiles")}>
            <p className="mb-2 text-xs text-slate-500">{t("labels.profilesEncrypted")}</p>
            <button onClick={saveCurrent} disabled={!birthRequest}
                    className="mb-3 rounded-lg bg-violet-600 px-4 py-2 text-sm font-medium text-white disabled:bg-violet-900 disabled:text-violet-200 disabled:cursor-not-allowed">
              {t("labels.saveCurrentChart")}
            </button>
            {profiles.length === 0 ? (
              <p className="text-xs text-slate-500">{t("labels.noProfiles")}</p>
            ) : (
              <ul className="space-y-2">
                {profiles.map((profile) => (
                  <li key={profile.id} className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-900/50 p-2 text-xs">
                    <span>
                      <b className="text-violet-200">{profile.label}</b>
                      <span className="ml-2 text-slate-500">
                        {profile.birth_data.date_of_birth} {profile.birth_data.time_of_birth}
                      </span>
                    </span>
                    <button onClick={() => removeProfile(profile.id)}
                            aria-label={`${t("labels.deleteProfile")}: ${profile.label}`}
                            className="rounded border border-slate-700 px-2 py-1 text-slate-400">
                      {t("labels.deleteProfile")}
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </Card>

          <Card title={t("labels.yourData")}>
            <div className="flex flex-wrap gap-2">
              <button onClick={exportData} className="rounded-lg border border-slate-700 px-4 py-2 text-sm text-slate-200">
                {t("labels.exportJson")}
              </button>
              {!confirmDelete ? (
                <button onClick={() => setConfirmDelete(true)}
                        className="rounded-lg border border-rose-500/40 px-4 py-2 text-sm text-rose-300">
                  {t("labels.deleteEverything")}
                </button>
              ) : (
                <span className="flex items-center gap-2">
                  <span className="text-xs text-rose-300">{t("labels.deleteConfirm")}</span>
                  <button onClick={deleteEverything} className="rounded-lg bg-rose-700 px-3 py-2 text-sm text-white">
                    {t("labels.deleteYes")}
                  </button>
                  <button onClick={() => setConfirmDelete(false)} className="rounded-lg border border-slate-700 px-3 py-2 text-sm text-slate-300">
                    {t("labels.cancel")}
                  </button>
                </span>
              )}
            </div>
          </Card>
        </>
      )}
    </div>
  );
}

// ------------------------------------------------------------- Privacy page

export function PrivacyPage({ locale }: any) {
  const t = useTranslations();
  const sections: [string, string][] = [
    [t("privacy.s1Title"), t("privacy.s1Body")],
    [t("privacy.s2Title"), t("privacy.s2Body")],
    [t("privacy.s3Title"), t("privacy.s3Body")],
    [t("privacy.s4Title"), t("privacy.s4Body")],
    [t("privacy.s5Title"), t("privacy.s5Body")],
    [t("privacy.s6Title"), t("privacy.s6Body")],
  ];
  return (
    <div className="grid gap-4">
      {sections.map(([title, body]) => (
        <Card key={title} title={title}><p className="text-sm text-slate-300">{body}</p></Card>
      ))}
    </div>
  );
}
