"use client";

import { useEffect, useRef, useState } from "react";

import { type T, content } from "@/lib/content";

import Monitor from "./Monitor";

const CHECKS = ["clinic_license", "accreditation", "surgeon_credentials", "malpractice_news", "reviews"];
const SCORE = 90;
const STEP_MS = 700;

type Phase = "idle" | "running" | "done";

/**
 * The landing demo: example data, not a real clinic. Press the button, the checks tick one by one while the
 * pulse races, then the monitor settles on a green 90. The real recorded report stays one click away.
 */
export default function Demo({ t, onSample }: { t: T; onSample?: () => void }) {
  const [phase, setPhase] = useState<Phase>("idle");
  const [ticked, setTicked] = useState(0);
  const [score, setScore] = useState(0);
  const timers = useRef<number[]>([]);

  useEffect(() => () => timers.current.forEach(clearTimeout), []);

  function run() {
    timers.current.forEach(clearTimeout);
    timers.current = [];
    setPhase("running"); setTicked(0); setScore(0);
    CHECKS.forEach((_, i) => timers.current.push(window.setTimeout(() => setTicked(i + 1), STEP_MS * (i + 1))));
    const total = STEP_MS * (CHECKS.length + 1);
    const start = performance.now();
    const count = () => {
      const k = Math.min(1, (performance.now() - start) / total);
      setScore(Math.round(SCORE * (1 - (1 - k) ** 3)));
      if (k < 1) timers.current.push(window.setTimeout(count, 40));
      else setPhase("done");
    };
    count();
  }

  const done = phase === "done";
  return (
    <Monitor
      tone={done ? "green" : "idle"}
      busy={phase === "running"}
      caption={<>
        <p className="text-[1.0625rem] font-semibold text-white">{t("Demo clinic")}</p>
        <p className="t-small muted">{t("Demo with example data")}</p>
      </>}
      big={phase === "idle" ? (
        <button type="button" className="demo-go" onClick={run}>
          <svg viewBox="0 0 24 24" className="h-4 w-4" fill="currentColor" aria-hidden="true"><path d="M8 5.5v13l10.5-6.5z" /></svg>
          {t("Run the demo")}
        </button>
      ) : (
        <p aria-live="polite" className={done ? "demo-settle" : ""}>
          <span className="text-[3.25rem] font-bold">{score}</span>
          <span className="ml-1 text-lg muted">/ 100</span>
        </p>
      )}
    >
      <ul className="demo-checks">
        {CHECKS.map((c, i) => (
          <li key={c} className={i < ticked ? "is-on" : phase === "running" && i === ticked ? "is-now" : ""}>
            <span className="demo-tick" aria-hidden="true">
              <svg viewBox="0 0 12 12" fill="none" stroke="currentColor" strokeWidth="2.2"><path d="m2.5 6.2 2.2 2.2 4.8-4.9" strokeLinecap="round" strokeLinejoin="round" /></svg>
            </span>
            {t(content.checkLabels[c])}
          </li>
        ))}
      </ul>
      <div className="mt-3 flex min-h-6 flex-wrap items-center justify-between gap-3 t-small">
        {done ? <span className="font-semibold text-[#4fe39b]">{t(content.lights.green.title)}</span> : <span />}
        <span className="flex gap-4">
          {done && <button type="button" className="muted underline-offset-4 hover:underline" onClick={run}>↻ {t("Run again")}</button>}
          {onSample && <button type="button" className="muted underline-offset-4 hover:underline" onClick={onSample}>{t("📄 See a sample report")}</button>}
        </span>
      </div>
    </Monitor>
  );
}
