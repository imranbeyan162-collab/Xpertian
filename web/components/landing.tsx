// web/components/landing.tsx
// The front page for people who aren't logged in.
"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { BRAND } from "../lib/brand";
import { BIG_PRIMARY_BUTTON, BIG_SECONDARY_BUTTON, HEADLINE, SMALL_PRIMARY_BUTTON, TEXT_BUTTON } from "../lib/styles";
import { HeroChallenge } from "./landing-hero";
import { LabSection } from "./landing-lab";
import { WaysToPlay } from "./landing-play";
import { PointsExplainer } from "./landing-points";
import { Logo } from "./logo";

const SECTIONS = [
  { href: "#play", label: "How to play" },
  { href: "#points", label: "Points" },
  { href: "#lab", label: "AI Lab" },
];

// The top bar stays in reach while you scroll, and gets a soft edge once the page moves under it
function SiteHeader() {
  const [scrolled, setScrolled] = useState(() => typeof window !== "undefined" && window.scrollY > 8);

  useEffect(() => {
    const handleScroll = () => setScrolled(window.scrollY > 8);
    window.addEventListener("scroll", handleScroll, { passive: true });
    return () => window.removeEventListener("scroll", handleScroll);
  }, []);

  return (
    <header
      className={`safe-top sticky top-0 z-40 border-b transition-colors duration-200 ${
        scrolled ? "border-rule bg-paper/85 backdrop-blur-md" : "border-transparent bg-paper"
      }`}
    >
      <div className="mx-auto flex h-16 w-full max-w-6xl items-center gap-6 px-5 sm:h-[72px] sm:px-8">
        <Link
          href="/"
          aria-label={`${BRAND.name} home`}
          className="rounded outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-4"
        >
          <Logo />
        </Link>
        <nav aria-label="Sections" className="ml-4 hidden items-center gap-1 md:flex">
          {SECTIONS.map((section) => (
            <a key={section.href} href={section.href} className={TEXT_BUTTON}>
              {section.label}
            </a>
          ))}
        </nav>
        <nav aria-label="Account" className="ml-auto flex items-center gap-2 sm:gap-3">
          <Link href="/login" className={TEXT_BUTTON}>
            Log in
          </Link>
          <Link href="/signup" className={SMALL_PRIMARY_BUTTON}>
            Sign up
          </Link>
        </nav>
      </div>
    </header>
  );
}

export function Landing() {
  return (
    <>
      <SiteHeader />

      <main className="flex-1">
        <section className="mx-auto grid w-full max-w-6xl grid-cols-1 gap-14 px-5 pb-20 pt-8 sm:px-8 sm:pt-14 lg:grid-cols-[minmax(0,1fr)_minmax(0,31rem)] lg:gap-16 lg:pb-24">
          <div className="lg:pt-12">
            <h1 className={`${HEADLINE} text-balance text-[52px] sm:text-[76px] lg:text-[88px]`}>Prove what you know.</h1>
            <p className="mt-7 max-w-[33rem] text-lg leading-relaxed text-graphite sm:text-xl">
              Challenge friends, or people at your level, in your field and your language. Win points. At 2,000, the AI
              Lab opens: paid work teaching AI what you know.
            </p>
            <div className="mt-10 flex flex-col gap-3 sm:flex-row">
              <Link href="/signup" className={BIG_PRIMARY_BUTTON}>
                Start your first challenge
              </Link>
              <a href="#points" className={BIG_SECONDARY_BUTTON}>
                See how points work
              </a>
            </div>
            <p className="mt-10 max-w-[33rem] text-sm leading-relaxed text-graphite">
              Free to play. Software, medicine, law, design and more, in the language you think in.
            </p>
          </div>

          <HeroChallenge />
        </section>

        <section id="play" aria-labelledby="play-title" className="scroll-mt-20 border-t border-rule">
          <div className="mx-auto w-full max-w-6xl px-5 py-24 sm:px-8 lg:py-32">
            <WaysToPlay
              heading={
                <h2 id="play-title" className={`${HEADLINE} max-w-xl text-balance text-4xl sm:text-6xl`}>
                  Play with anyone, in any field.
                </h2>
              }
            />
          </div>
        </section>

        <section id="points" aria-labelledby="points-title" className="scroll-mt-20 border-t border-rule">
          <div className="mx-auto grid w-full max-w-6xl grid-cols-1 items-start gap-14 px-5 py-24 sm:px-8 lg:grid-cols-[minmax(0,1fr)_minmax(0,32rem)] lg:gap-20 lg:py-32">
            <div>
              <h2 id="points-title" className={`${HEADLINE} max-w-xl text-balance text-4xl sm:text-6xl`}>
                The more people you beat, the more you win.
              </h2>
              <p className="mt-6 max-w-md text-lg leading-relaxed text-graphite">
                First place wins 5 points for every player, so beating one person is worth 10 and beating nine is worth
                50. The bottom half loses the same amounts.
              </p>
              <dl className="mt-12 grid max-w-md gap-7">
                <div className="border-t border-rule pt-4">
                  <dt className="text-[15px] font-semibold text-ink">Scored in your field</dt>
                  <dd className="mt-1 text-[15px] leading-relaxed text-graphite">
                    Doctors compete with doctors, engineers with engineers. Switch fields later and each keeps its own
                    points.
                  </dd>
                </div>
                <div className="border-t border-rule pt-4">
                  <dt className="text-[15px] font-semibold text-ink">Fair matches</dt>
                  <dd className="mt-1 text-[15px] leading-relaxed text-graphite">
                    You play people within 100 points of you.
                  </dd>
                </div>
                <div className="border-t border-rule pt-4">
                  <dt className="text-[15px] font-semibold text-ink">Friends count too</dt>
                  <dd className="mt-1 text-[15px] leading-relaxed text-graphite">
                    When you&apos;re close in points, up to 3 challenges a day with the same people.
                  </dd>
                </div>
              </dl>
            </div>
            <PointsExplainer />
          </div>
        </section>

        <section id="lab" aria-labelledby="lab-title" className="contrast scroll-mt-16">
          <div className="mx-auto w-full max-w-6xl px-5 py-24 sm:px-8 lg:py-32">
            <LabSection />
          </div>
        </section>

        <section aria-labelledby="start-title">
          <div className="mx-auto flex w-full max-w-6xl flex-col items-start gap-8 px-5 py-24 sm:px-8 md:flex-row md:items-end md:justify-between lg:py-32">
            <h2 id="start-title" className={`${HEADLINE} max-w-2xl text-balance text-4xl sm:text-6xl`}>
              Your first challenge takes a minute.
            </h2>
            <Link href="/signup" className={`${BIG_PRIMARY_BUTTON} shrink-0`}>
              Start your first challenge
            </Link>
          </div>
        </section>
      </main>

      <footer className="border-t border-rule">
        <div className="mx-auto flex w-full max-w-6xl flex-col gap-5 px-5 py-10 text-sm text-graphite sm:px-8 md:flex-row md:items-center md:justify-between">
          <Logo size="text-[22px]" />
          <nav aria-label="Footer" className="flex flex-wrap gap-x-6 gap-y-2">
            {SECTIONS.map((section) => (
              <a key={section.href} href={section.href} className="hover:text-ink">
                {section.label}
              </a>
            ))}
            <Link href="/login" className="hover:text-ink">
              Log in
            </Link>
            <Link href="/signup" className="hover:text-ink">
              Sign up
            </Link>
          </nav>
          <p>
            © {new Date().getFullYear()} {BRAND.name}
          </p>
        </div>
      </footer>
    </>
  );
}
