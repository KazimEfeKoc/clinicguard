"use client";

import { useState } from "react";

import { type T, content, countryFor } from "@/lib/content";

export type FormState = { clinic: string; title: string; surgeon: string; city: string; country: string; procedure: string };

export default function CheckForm({ t, form, setForm, busy, onSubmit, needsSignIn, onSignIn, notice, onSample, showExamples }: {
  t: T; form: FormState; setForm: (f: FormState) => void; busy: boolean; onSubmit: () => void;
  needsSignIn: boolean; onSignIn: (pw: string) => Promise<string | null>;
  notice: { text: string; sample?: boolean } | null; onSample?: () => void; showExamples: boolean;
}) {
  const [pw, setPw] = useState("");
  const [pwError, setPwError] = useState<string | null>(null);
  const set = (patch: Partial<FormState>) => setForm({ ...form, ...patch });
  const flag = content.countries.find((c) => c.name === form.country)?.flag ?? "";
  const note = content.registryNotes[form.country]
    ? t(content.registryNotes[form.country])
    : form.country !== "Other"
      ? t("No government registry connected for {country} yet: licences are checked through official websites and other public sources found in search.", { country: t(form.country) })
      : "";

  const [where, setWhere] = useState(false);
  const signIn = async () => setPwError(await onSignIn(pw));

  return (
    <div className="mt-8">
      <form className="capsule-wrap" onSubmit={(e) => { e.preventDefault(); if (!busy) onSubmit(); }}>
        <div className={`capsule ${busy ? "is-busy" : ""}`}>
          <div className="seg">
            <label htmlFor="f-clinic">{t("Clinic")}</label>
            <input id="f-clinic" value={form.clinic} onChange={(e) => set({ clinic: e.target.value })}
                   placeholder={t("e.g. Acibadem Maslak Hospital")} autoComplete="off" />
          </div>
          <div className="seg" title={t("Enter both. Many surgeons share a name, so the clinic tells us which one you mean.")}>
            <label htmlFor="f-surgeon">{t("Surgeon")}</label>
            <div className="flex items-center gap-2">
              <select id="f-title" aria-label={t("Title")} value={form.title} className="seg-title"
                      onChange={(e) => set({ title: e.target.value })}>
                {Object.entries(content.titles).map(([v, label]) => <option key={v} value={v}>{t(label)}</option>)}
              </select>
              <input id="f-surgeon" value={form.surgeon} onChange={(e) => set({ surgeon: e.target.value })}
                     placeholder={t("e.g. Jane Doe")} autoComplete="off" />
            </div>
          </div>
          <div className="seg">
            <label htmlFor="f-procedure">{t("Procedure")}</label>
            <select id="f-procedure" value={form.procedure} onChange={(e) => set({ procedure: e.target.value })}>
              {content.procedures.map((p) => <option key={p} value={p}>{t(p)}</option>)}
            </select>
          </div>
          <button type="submit" className="capsule-go" disabled={busy}>
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
              <path d="M12 2.8 4.5 5.6v5.9c0 4.6 3.1 8.4 7.5 9.7 4.4-1.3 7.5-5.1 7.5-9.7V5.6L12 2.8Z" strokeLinejoin="round" />
              <path d="M7 12.2h2.4l1.3-2.6 2.1 5 1.4-2.4H17" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
            <span>{t("Check")}</span>
          </button>
        </div>

        <div className="mt-3 flex flex-wrap items-center gap-2 px-1">
          <button type="button" className="chip" aria-expanded={where} onClick={() => setWhere(!where)} title={note}>
            {flag} {form.city || t("City")}, {t(form.country)}
            {content.registryNotes[form.country] && <span className="chip-dot" aria-label={t("Government registry")} />}
          </button>
          {where && (
            <span className="flex flex-wrap items-center gap-2">
              <input aria-label={t("City")} value={form.city} placeholder="Istanbul" autoComplete="off" className="chip-input"
                     onChange={(e) => { const city = e.target.value; const c = countryFor(city); set(c ? { city, country: c } : { city }); }} />
              <select aria-label={t("Country")} value={form.country} className="chip-input" onChange={(e) => set({ country: e.target.value })}>
                {content.countries.map((c) => <option key={c.name} value={c.name}>{c.flag} {t(c.name)}</option>)}
              </select>
            </span>
          )}
          {needsSignIn && (
            <span className="ml-auto flex items-center gap-2" title={t("🔒 New checks are invite-only during the beta. The sample report and clinics checked recently stay open to everyone.")}>
              <span aria-hidden="true">🔒</span>
              <input type="password" aria-label={t("Access password")} placeholder={t("Access password")} value={pw}
                     className="chip-input w-40" autoComplete="current-password" onChange={(e) => setPw(e.target.value)}
                     onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); signIn(); } }} />
              <button type="button" className="chip" onClick={signIn}>{t("Sign in")}</button>
              {pwError && <span className="t-small text-bad" role="alert">{pwError}</span>}
            </span>
          )}
        </div>

        {notice && (
          <div className="mt-3 rounded-xl border border-ask/30 bg-ask-bg px-4 py-2.5 text-[0.9375rem]" role="alert">
            {notice.text}
            {notice.sample && onSample && (
              <button type="button" className="btn-link ml-2" onClick={onSample}>{t("📄 See a sample report")}</button>
            )}
          </div>
        )}
      </form>

      {showExamples && (
        <div className="mt-4 flex flex-wrap items-center gap-2 px-1">
          {content.examples.map((e) => (
            <button key={e.clinic} type="button" className="chip"
                    title={`${e.clinic}, ${e.city} · ${t(e.procedure)}`}
                    onClick={() => set({ clinic: e.clinic, city: e.city, country: e.country, procedure: e.procedure })}>
              {e.clinic.replace(" Hospital", "")}
            </button>
          ))}
          {onSample && (
            <button type="button" className="chip" onClick={onSample}
                    title={t("A real recorded check. No API key needed.")}>
              {t("📄 See a sample report")}
            </button>
          )}
        </div>
      )}
    </div>
  );
}
