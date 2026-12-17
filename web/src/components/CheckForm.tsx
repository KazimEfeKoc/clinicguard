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

  return (
    <div className="mt-8">
      <form
        className="rounded-2xl border border-white/70 bg-surface/85 p-5 shadow-[0_20px_50px_-30px_#0b1d1f66] backdrop-blur-md sm:p-6"
        onSubmit={(e) => { e.preventDefault(); if (!busy) onSubmit(); }}
      >
        <div className="grid gap-4 sm:grid-cols-[5fr_2fr_4fr]">
          <div className="field">
            <label htmlFor="f-clinic">{t("Clinic")}</label>
            <input id="f-clinic" value={form.clinic} onChange={(e) => set({ clinic: e.target.value })}
                   placeholder={t("e.g. Acibadem Maslak Hospital")} autoComplete="off" />
          </div>
          <div className="field">
            <label htmlFor="f-title">{t("Title")}</label>
            <select id="f-title" value={form.title} onChange={(e) => set({ title: e.target.value })}
                    title={t("Pick the surgeon's title as the clinic writes it.")}>
              {Object.entries(content.titles).map(([v, label]) => <option key={v} value={v}>{t(label)}</option>)}
            </select>
          </div>
          <div className="field">
            <label htmlFor="f-surgeon">{t("Surgeon")}</label>
            <input id="f-surgeon" value={form.surgeon} onChange={(e) => set({ surgeon: e.target.value })}
                   placeholder={t("e.g. Jane Doe")} autoComplete="off" />
          </div>
        </div>
        <p className="mt-2 t-small text-ink-3">
          {t("Enter both. Many surgeons share a name, so the clinic tells us which one you mean.")}
        </p>

        <div className="mt-4 grid gap-4 sm:grid-cols-3">
          <div className="field">
            <label htmlFor="f-city">{t("City")}</label>
            <input id="f-city" value={form.city} placeholder="Istanbul" autoComplete="off"
                   onChange={(e) => {
                     const city = e.target.value;
                     const c = countryFor(city);
                     set(c ? { city, country: c } : { city });
                   }} />
          </div>
          <div className="field">
            <label htmlFor="f-country">{t("Country")}</label>
            <select id="f-country" value={form.country} onChange={(e) => set({ country: e.target.value })}>
              {content.countries.map((c) => <option key={c.name} value={c.name}>{c.flag} {t(c.name)}</option>)}
            </select>
          </div>
          <div className="field">
            <label htmlFor="f-procedure">{t("Procedure")}</label>
            <select id="f-procedure" value={form.procedure} onChange={(e) => set({ procedure: e.target.value })}>
              {content.procedures.map((p) => <option key={p} value={p}>{t(p)}</option>)}
            </select>
          </div>
        </div>
        {note && <p className="mt-3 t-small text-ink-2">{flag} {note}</p>}

        {notice && (
          <div className="mt-4 rounded-md border border-ask/30 bg-ask-bg px-4 py-3 text-[0.9375rem]" role="alert">
            {notice.text}
            {notice.sample && onSample && (
              <button type="button" className="btn-link ml-2" onClick={onSample}>{t("📄 See a sample report")}</button>
            )}
          </div>
        )}

        <button type="submit" className="btn btn-primary mt-5 w-full text-[1.0625rem]" disabled={busy}>
          {t("Run safety check")}
        </button>

        {needsSignIn && (
          <div className="mt-5 border-t border-line-2 pt-4">
            <p className="t-small text-ink-2">
              {t("🔒 New checks are invite-only during the beta. The sample report and clinics checked recently stay open to everyone.")}
            </p>
            <div className="mt-3 flex flex-wrap items-end gap-3">
              <div className="field w-64">
                <label htmlFor="f-pw">{t("Access password")}</label>
                <input id="f-pw" type="password" value={pw} onChange={(e) => setPw(e.target.value)} autoComplete="current-password"
                       onKeyDown={async (e) => {
                         if (e.key === "Enter") { e.preventDefault(); setPwError(await onSignIn(pw)); }
                       }} />
              </div>
              <button type="button" className="btn btn-quiet" onClick={async () => setPwError(await onSignIn(pw))}>
                {t("Sign in")}
              </button>
              {pwError && <span className="t-small text-bad" role="alert">{pwError}</span>}
            </div>
          </div>
        )}
      </form>

      {showExamples && (
        <div className="mt-4 flex flex-wrap items-center gap-2">
          <span className="mr-1 t-small text-ink-3">{t("Try an example")}</span>
          {content.examples.map((e) => (
            <button key={e.clinic} type="button" className="btn btn-quiet !min-h-9 t-small"
                    title={`${e.clinic}, ${e.city} · ${t(e.procedure)}`}
                    onClick={() => set({ clinic: e.clinic, city: e.city, country: e.country, procedure: e.procedure })}>
              {e.clinic.replace(" Hospital", "")}
            </button>
          ))}
          {onSample && (
            <button type="button" className="btn btn-quiet !min-h-9 t-small" onClick={onSample}
                    title={t("A real recorded check. No API key needed.")}>
              {t("📄 See a sample report")}
            </button>
          )}
        </div>
      )}
    </div>
  );
}
