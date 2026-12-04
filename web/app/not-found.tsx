// web/app/not-found.tsx
import Link from "next/link";

import { Logo } from "../components/logo";
import { BIG_PRIMARY_BUTTON, SCORE_NUMBER } from "../lib/styles";

// Shown when someone opens an address that doesn't exist
export default function NotFound() {
  return (
    <main className="flex flex-1 flex-col px-5 py-7 sm:px-10">
      <Link href="/" aria-label="Home" className="w-fit rounded outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-4">
        <Logo />
      </Link>
      <div className="flex flex-1 flex-col justify-center py-16">
        <p className={`${SCORE_NUMBER} text-[140px] leading-none text-ink sm:text-[200px]`}>404</p>
        <h1 className="mt-6 text-2xl font-semibold text-ink">This page doesn&apos;t exist.</h1>
        <p className="mt-2 max-w-sm text-[15px] text-graphite">
          The link may be old or mistyped. Head back home to find your challenges.
        </p>
        <Link href="/" className={`mt-8 w-fit ${BIG_PRIMARY_BUTTON}`}>
          Go home
        </Link>
      </div>
    </main>
  );
}
