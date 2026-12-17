"use client";

import { useEffect, useRef, useState } from "react";

import { Icon, type IconName } from "./Pathway";

const ICONS: IconName[] = ["registry", "verify", "score", "shield"];

/** Our own translated strings carry "<b>head</b><span>text</span>"; split them instead of injecting HTML. */
function split(html: string): { head: string; text: string } {
  const head = /<b>(.*?)<\/b>/.exec(html)?.[1] ?? "";
  const text = /<span>(.*?)<\/span>/.exec(html)?.[1] ?? "";
  return { head, text };
}

/** "4,552", "100%" or "%100": count the digits up from zero, keep the prefix, suffix and separators. */
function CountUp({ value, run }: { value: string; run: boolean }) {
  const m = /^(\D*)([\d.,]+)(\D*)$/.exec(value);
  const target = m ? Number(m[2].replace(/[.,]/g, "")) : NaN;
  const [n, setN] = useState(0);

  useEffect(() => {
    if (!run || !Number.isFinite(target)) return;
    const duration = window.matchMedia("(prefers-reduced-motion: reduce)").matches ? 1 : 1400;
    let raf = 0;
    const start = performance.now();
    const tick = (now: number) => {
      const k = Math.min(1, (now - start) / duration);
      setN(Math.round(target * (1 - (1 - k) ** 3)));
      if (k < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [run, target]);

  if (!m || !Number.isFinite(target)) return <>{value}</>;
  const sep = /[.,]/.exec(m[2])?.[0];
  const body = sep ? n.toLocaleString("en").replace(/,/g, sep) : String(n);
  return <>{m[1]}{body}{m[3]}</>;
}

/** Why the result can be trusted: four seals on one dark band, numbers counting up once it is in view. */
export default function TrustBand({ facts }: { facts: string[] }) {
  const ref = useRef<HTMLUListElement>(null);
  const [seen, setSeen] = useState(false);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { setSeen(true); io.disconnect(); } }, { threshold: 0.3 });
    io.observe(el);
    return () => io.disconnect();
  }, []);

  return (
    <ul ref={ref} className={`trust ${seen ? "is-seen" : ""}`}>
      {facts.map((f, i) => {
        const { head, text } = split(f);
        return (
          <li key={f} style={{ transitionDelay: `${i * 120}ms` }}>
            <span className="trust-seal"><Icon name={ICONS[i]} className="h-6 w-6" /></span>
            <p className="trust-head"><CountUp value={head} run={seen} /></p>
            <p className="trust-text">{text}</p>
          </li>
        );
      })}
    </ul>
  );
}
