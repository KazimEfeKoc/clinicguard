import { Suspense } from "react";

import App from "@/components/App";

/** The whole check runs in the browser (language, form, saved password). The fallback is the first paint
 *  and what crawlers see. */
function Shell() {
  return (
    <main className="mx-auto w-full max-w-6xl flex-1 px-5 pt-24">
      <h1 className="t-display measure">Is this clinic safe? Know before you book surgery abroad.</h1>
      <p className="mt-4 measure text-lg text-ink-2">
        ClinicGuard checks a clinic or surgeon against government licence registries, international accreditation,
        malpractice news and patient complaints, then links every claim to the page it came from.
      </p>
    </main>
  );
}

export default function Page() {
  return (
    <Suspense fallback={<Shell />}>
      <App />
    </Suspense>
  );
}
