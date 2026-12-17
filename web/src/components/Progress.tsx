"use client";

import { type T, content } from "@/lib/content";

export type StepState = { done: string[]; active: string; searches: number; reads: number; cached: string; registry: boolean };

export const startSteps = (): StepState =>
  ({ done: [], active: "cache", searches: 0, reads: 0, cached: "", registry: false });

/** Same mapping from agent events to steps as app.py run_check. */
export function nextSteps(s: StepState, msg: string, t: T): StepState {
  const done = new Set(s.done);
  const n = { ...s };
  if (msg.startsWith("Reusing")) {
    n.cached = `${t("reused")} ${msg.split(":").slice(1).join(":").trim()}`;
  } else if (msg.toLowerCase().includes("registry")) {
    n.registry = true;
    done.add("cache"); done.add("registry");
  } else if (msg.startsWith("Searching")) {
    done.add("cache");
    n.active = "search"; n.searches += 1;
  } else if (msg.startsWith("Reading")) {
    done.add("cache"); done.add("search");
    n.active = "read"; n.reads += 1;
  } else if (msg.startsWith("Grounding")) {
    n.active = "verify";
  } else if (msg.startsWith("Report accepted") || msg.startsWith("All checks are fresh")) {
    content.steps.forEach((x) => done.add(x.key));
    n.active = "";
  }
  n.done = [...done];
  return n;
}

export default function Progress({ t, steps }: { t: T; steps: StepState }) {
  let counts = t("{n} searches · {m} pages read", { n: steps.searches, m: steps.reads });
  if (steps.cached) counts += ` · ${steps.cached}`;
  return (
    <div className="max-w-md rounded-xl border border-line bg-surface p-5" role="status" aria-live="polite">
      <ol className="space-y-3">
        {content.steps.filter((s) => s.key !== "registry" || steps.registry).map((s) => {
          const cls = steps.done.includes(s.key) ? "step-done" : s.key === steps.active ? "step-active" : "";
          return (
            <li key={s.key} className={`flex items-center gap-3 ${cls ? "text-ink" : "text-ink-3"} ${cls}`}>
              <span className="step-dot">
                {cls === "step-done" && (
                  <svg viewBox="0 0 12 12" className="h-2.5 w-2.5" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
                    <path d="m2.5 6.2 2.2 2.2 4.8-4.9" strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                )}
              </span>
              {t(s.label)}
            </li>
          );
        })}
      </ol>
      <p className="mt-4 border-t border-line-2 pt-3 t-small text-ink-3">{counts}</p>
    </div>
  );
}
