"use client";

import type { Candidate } from "@/lib/api";
import { type T, domain } from "@/lib/content";

export default function Picker({ t, candidates, surgeon, onPick }: {
  t: T; candidates: Candidate[]; surgeon: string; onPick: (c: Candidate | null, typed: string) => void;
}) {
  return (
    <section aria-labelledby="pick-title">
      <h2 id="pick-title" className="t-h3">
        {t("We found {n} doctors with this name. Which one do you mean?", { n: candidates.length })}
      </h2>
      <ul className="mt-4 grid gap-3 sm:grid-cols-2">
        {candidates.map((c, i) => (
          <li key={c.url + i} className="flex flex-col rounded-xl border border-line bg-surface p-5">
            <p className="text-[1.0625rem] font-semibold">{[c.title, c.name].filter(Boolean).join(" ")}</p>
            {[c.specialty, c.where].filter(Boolean).map((x) => <p key={x} className="text-ink-2">{x}</p>)}
            <a className="src mt-3 self-start" href={c.url} target="_blank" rel="noopener">{domain(c.url)} ↗</a>
            <button className="btn btn-primary mt-4" onClick={() => onPick(c, surgeon)}>{t("Check this surgeon")}</button>
          </li>
        ))}
      </ul>
      <button className="btn-link mt-4" onClick={() => onPick(null, surgeon)}>
        {t("None of these: check the name as I typed it")}
      </button>
    </section>
  );
}
