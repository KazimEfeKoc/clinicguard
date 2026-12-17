"use client";

import { useEffect, useRef, useState } from "react";

import type { T } from "@/lib/content";

import { beats } from "./Monitor";

export type IconName = "registry" | "research" | "verify" | "score" | "shield";

const PATHS: Record<IconName, string[]> = {
  registry: ["M3 9.5 12 4l9 5.5", "M5 10v8M9.7 10v8M14.3 10v8M19 10v8", "M3 20h18"],
  research: ["M10.5 17a6.5 6.5 0 1 0 0-13 6.5 6.5 0 0 0 0 13Z", "m20 20-4.8-4.8"],
  verify: ["M7 3h7l4 4v14H7Z", "M14 3v4h4", "m9.6 14.2 2 2 3.9-4.4"],
  score: ["M4 17a8 8 0 1 1 16 0", "m12 17 3.6-4.6", "M4 17h16"],
  shield: ["M12 2.8 4.5 5.6v5.9c0 4.6 3.1 8.4 7.5 9.7 4.4-1.3 7.5-5.1 7.5-9.7V5.6L12 2.8Z", "m8.8 12 2.3 2.3 4.2-4.5"],
};

export function Icon({ name, className = "h-5 w-5" }: { name: IconName; className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={className} fill="none" stroke="currentColor" strokeWidth="1.8"
         strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {PATHS[name].map((d) => <path key={d} d={d} />)}
    </svg>
  );
}

const STEPS: [IconName, string, string][] = [
  ["registry", "1. Licence", "The government registry is checked first (Turkey and Poland today)."],
  ["research", "2. Research", "Accreditation, surgeon credentials, malpractice news, complaints and price."],
  ["verify", "3. Verify", "Every claim must cite a page that was really read. Unsupported claims are dropped."],
  ["score", "4. Score", "Fixed rules turn the evidence into green, yellow or red."],
];

const LINE = beats(4, 300, 80);

/** The four steps on one pulse line. The pulse runs through the steps once the section scrolls into view. */
export default function Pathway({ t }: { t: T }) {
  const ref = useRef<HTMLDivElement>(null);
  const [seen, setSeen] = useState(false);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { setSeen(true); io.disconnect(); } }, { threshold: 0.12 });
    io.observe(el);
    return () => io.disconnect();
  }, []);

  return (
    <div ref={ref} className={`pathway ${seen ? "is-seen" : ""}`}>
      <svg viewBox="0 0 1200 80" preserveAspectRatio="none" aria-hidden="true" className="pathway-line">
        <path d={LINE} pathLength={1} className="trace-base" />
        <path d={LINE} pathLength={1} className="trace-comet" />
      </svg>
      <ol className="relative grid gap-8 lg:grid-cols-4 lg:gap-6">
        {STEPS.map(([icon, title, text], i) => {
          const [, n, rest] = /^(\d+)\.\s*(.*)$/.exec(t(title)) ?? [null, String(i + 1), t(title)];
          return (
            <li key={title} className="pathway-step" style={{ transitionDelay: `${i * 140}ms` }}>
              <span className="pathway-node">
                <Icon name={icon} className="h-6 w-6" />
                <span className="pathway-n digits">{n}</span>
              </span>
              <div>
                <p className="t-h3">{rest}</p>
                <p className="mt-1.5 text-ink-2">{t(text)}</p>
              </div>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
