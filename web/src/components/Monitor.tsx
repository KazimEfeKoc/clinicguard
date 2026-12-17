"use client";

import type { ReactNode } from "react";

export type MonitorTone = "idle" | "green" | "yellow" | "red";

/** One heartbeat: baseline, P wave, QRS spike, T wave. Repeated to fill the trace. */
export function beats(count: number, w: number, h: number, spike = 1): string {
  const mid = h * 0.62;
  let d = `M0 ${mid}`;
  for (let i = 0; i < count; i++) {
    const x = i * w;
    d += ` L${x + w * 0.18} ${mid}`
      + ` Q${x + w * 0.23} ${mid - h * 0.1} ${x + w * 0.28} ${mid}`
      + ` L${x + w * 0.38} ${mid}`
      + ` L${x + w * 0.41} ${mid + h * 0.08}`
      + ` L${x + w * 0.45} ${mid - (mid - h * 0.06) * spike}`
      + ` L${x + w * 0.49} ${mid + h * 0.22}`
      + ` L${x + w * 0.52} ${mid}`
      + ` L${x + w * 0.64} ${mid}`
      + ` Q${x + w * 0.71} ${mid - h * 0.17} ${x + w * 0.78} ${mid}`
      + ` L${x + w} ${mid}`;
  }
  return d;
}

const TRACE = beats(4, 150, 120);

/**
 * The patient monitor: ClinicGuard's one bold element. A trace sweeps while evidence is gathered and takes
 * the verdict's colour when the fixed rule has scored it. Readouts underneath are the evidence counts.
 */
export default function Monitor({ tone = "idle", busy = false, caption, big, readouts, children, className = "" }: {
  tone?: MonitorTone;
  busy?: boolean;
  caption?: ReactNode;
  big?: ReactNode;
  readouts?: { label: string; value: ReactNode }[];
  children?: ReactNode;
  className?: string;
}) {
  return (
    <div className={`monitor tone-${tone} ${busy ? "is-busy" : ""} ${className}`}>
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">{caption}</div>
        <span className="monitor-live" aria-hidden="true" />
      </div>

      <div className="mt-3 grid items-center gap-4 sm:grid-cols-[1fr_auto]">
        <div className="monitor-screen">
          <svg viewBox="0 0 600 120" preserveAspectRatio="none" aria-hidden="true" className="block h-24 w-full sm:h-28">
            <path d={TRACE} pathLength={1} className="trace-base" />
            <path d={TRACE} pathLength={1} className="trace-comet" />
          </svg>
        </div>
        {big && <div className="monitor-big">{big}</div>}
      </div>

      {readouts?.length ? (
        <dl className="monitor-readouts">
          {readouts.map((r) => (
            <div key={r.label}>
              <dt>{r.label}</dt>
              <dd>{r.value}</dd>
            </div>
          ))}
        </dl>
      ) : null}
      {children}
    </div>
  );
}
