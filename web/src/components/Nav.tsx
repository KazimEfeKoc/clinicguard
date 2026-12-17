"use client";

import { type Lang, type T, LANGS, content } from "@/lib/content";

export function Shield({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" className={className} fill="none" stroke="currentColor" strokeWidth="1.8">
      <path d="M12 2.8 4.5 5.6v5.9c0 4.6 3.1 8.4 7.5 9.7 4.4-1.3 7.5-5.1 7.5-9.7V5.6L12 2.8Z" strokeLinejoin="round" />
      <path d="M7 12.2h2.4l1.3-2.6 2.1 5 1.4-2.4H17" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export default function Nav({ lang, setLang, t, onHome }: {
  lang: Lang; setLang: (l: Lang) => void; t: T; onHome: () => void;
}) {
  return (
    <header className="sticky top-0 z-20 border-b border-line bg-surface/85 backdrop-blur no-print">
      <div className="mx-auto flex h-16 max-w-6xl items-center gap-6 px-5">
        <button type="button" onClick={onHome}
                className="flex cursor-pointer items-center gap-2 text-[1.1rem] font-semibold tracking-tight">
          <span className="grid h-8 w-8 place-items-center rounded-lg bg-scrub text-white"><Shield className="h-5 w-5" /></span>
          ClinicGuard
        </button>
        <nav className="hidden gap-5 text-[0.9375rem] text-ink-2 md:flex" aria-label="Page">
          <a className="hover:text-ink" href="#how-it-works">{t("How it works")}</a>
          <a className="hover:text-ink" href="#what-the-colours-mean">{t("What the colours mean")}</a>
          <a className="hover:text-ink" href="#methodology">{t("Methodology")}</a>
        </nav>
        <div className="field ml-auto w-36">
          <label htmlFor="lang" className="sr-only">Language</label>
          <select id="lang" value={lang} onChange={(e) => setLang(e.target.value as Lang)} className="!h-9 text-[0.9375rem]">
            {LANGS.map((l) => <option key={l} value={l}>{content.langs[l]}</option>)}
          </select>
        </div>
      </div>
    </header>
  );
}
