"use client";

import type { Meta } from "@/lib/api";
import type { T } from "@/lib/content";

const DOT = { green: "bg-ok", yellow: "bg-ask", red: "bg-bad" } as const;

/** Translations of these strings carry <b>/<span> markup (shared with app.py); the values are our own. */
function Html({ html, className }: { html: string; className?: string }) {
  return <span className={className} dangerouslySetInnerHTML={{ __html: html }} />;
}

export default function Landing({ t, meta, onReopen }: { t: T; meta: Meta | null; onReopen: (target: string, procedure: string) => void }) {
  const reg = meta?.registry;
  const regStat = reg?.moh_facilities
    ? t("<b>{n}</b><span>licensed facilities from the Turkish Ministry of Health{updated}</span>", {
        n: reg.moh_facilities.toLocaleString("en"),
        updated: reg.updated ? t(", updated {date}", { date: reg.updated }) : "",
      })
    : t("<b>🏛</b><span>Government licence registries checked first where available</span>");
  const facts = [
    regStat,
    t("<b>100%</b><span>of cited sources must be pages the agent actually read; others are removed</span>"),
    t("<b>Fixed rules</b><span>set the colour, not the AI, so every score is explainable</span>"),
    t("<b>Independent</b><span>No clinic commissions, no paid placements</span>"),
  ];
  const recent = (meta?.recent ?? []).filter((r) => r.target.includes(", "));

  return (
    <div className="space-y-16">
      <ul className="grid gap-px overflow-hidden rounded-xl border border-line bg-line sm:grid-cols-2 lg:grid-cols-4">
        {facts.map((f) => (
          <li key={f} className="bg-surface p-5 [&_b]:block [&_b]:text-[1.5625rem] [&_b]:font-semibold [&_b]:leading-tight [&_span]:mt-1 [&_span]:block [&_span]:text-[0.8125rem] [&_span]:text-ink-2">
            <Html html={f} />
          </li>
        ))}
      </ul>

      <section id="how-it-works" className="scroll-mt-6">
        <h2 className="t-h2">{t("How it works")}</h2>
        <p className="mt-2 measure text-ink-2">{t("Four steps, usually under three minutes. A clinic checked recently opens instantly.")}</p>
        <ol className="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {[
            ["1. Licence", "The government registry is checked first (Turkey and Poland today)."],
            ["2. Research", "Accreditation, surgeon credentials, malpractice news, complaints and price."],
            ["3. Verify", "Every claim must cite a page that was really read. Unsupported claims are dropped."],
            ["4. Score", "Fixed rules turn the evidence into green, yellow or red."],
          ].map(([b, s]) => (
            <li key={b} className="border-t-2 border-ink pt-3">
              <p className="font-semibold">{t(b)}</p>
              <p className="mt-1 text-ink-2">{t(s)}</p>
            </li>
          ))}
        </ol>
      </section>

      <section id="what-the-colours-mean" className="scroll-mt-6">
        <h2 className="t-h2">{t("What the colours mean")}</h2>
        <p className="mt-2 measure text-ink-2">{t("Missing evidence is not proof of wrongdoing; it is a question to ask the clinic.")}</p>
        <ul className="mt-6 grid gap-4 md:grid-cols-3">
          {([
            ["green", "🟢 Low risk", "Licence and surgeon verified, no serious concerns found.", "75–100"],
            ["yellow", "🟡 Ask before booking", "Key evidence missing or minor concerns. Ask the clinic the suggested questions.", "45–74"],
            ["red", "🔴 Serious concerns", "A serious, sourced concern or too little evidence to trust. Review the sources.", "0–44"],
          ] as const).map(([k, b, s, range]) => (
            <li key={k} className="rounded-xl border border-line bg-surface p-5">
              <p className="flex items-baseline justify-between gap-3">
                <span className="font-semibold">{t(b).replace(/^\S+\s/, "")}</span>
                <span className="t-small tabular-nums text-ink-3">{range}</span>
              </p>
              <span className={`mt-3 block h-1 rounded-full ${DOT[k]}`} aria-hidden="true" />
              <p className="mt-3 text-ink-2">{t(s)}</p>
            </li>
          ))}
        </ul>
      </section>

      {recent.length > 0 && (
        <section>
          <h2 className="t-h2">{t("Recently checked")}</h2>
          <p className="mt-2 text-ink-2">{t("Open instantly from saved evidence.")}</p>
          <ul className="mt-5 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {recent.map((r) => (
              <li key={r.target + r.procedure}>
                <button className="flex w-full items-center gap-3 rounded-lg border border-line bg-surface px-4 py-3 text-left hover:border-ink-3"
                        onClick={() => onReopen(r.target, r.procedure)}>
                  <span className={`h-2.5 w-2.5 flex-none rounded-full ${DOT[r.light] ?? "bg-line"}`} aria-hidden="true" />
                  <span className="min-w-0 flex-1 truncate">{r.target}<span className="block t-small text-ink-3">{t(r.procedure)}</span></span>
                  <span className="tabular-nums text-ink-2">{r.points}</span>
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}

      <section id="methodology" className="scroll-mt-6">
        <h2 className="t-h2">{t("Methodology")}</h2>
        <p className="mt-3 measure text-ink-2">
          {t("An AI agent plans the research and reads public sources; code rejects any citation it did not actually retrieve; a fixed scoring rule sets the colour. Findings are reused for 3 to 90 days depending on the check, then researched again. Accreditation bodies that block automated access (such as JCI) are checked through cited pages instead.")}
        </p>
      </section>
    </div>
  );
}
