// web/components/people.tsx
"use client";

import { useCallback, useEffect, useState } from "react";

import { api, type Connections, type Profile } from "../lib/api";
import { ALERT, HEADLINE, SEARCH_INPUT } from "../lib/styles";
import { useRequiredUser } from "../lib/use-current-user";
import { AppHeader } from "./app-header";
import { Icon } from "./icons";
import { InviteFriends } from "./invite-friends";
import { PersonRow } from "./person-row";

// How often the connections list checks for changes
const REFRESH_EVERY_MS = 10000;

function Section({
  title,
  people,
  onChanged,
}: {
  title: string;
  people: Profile[];
  onChanged: () => void;
}) {
  if (people.length === 0) {
    return null;
  }
  return (
    <section className="mt-14">
      <h2 className="text-lg font-semibold text-ink">
        {title} <span className="font-normal text-graphite">{people.length}</span>
      </h2>
      <ul className="mt-3 border-t border-rule">
        {people.map((person) => (
          <PersonRow key={person.username} person={person} onChanged={onChanged} />
        ))}
      </ul>
    </section>
  );
}

export function People() {
  const user = useRequiredUser();
  const [search, setSearch] = useState("");
  // The search results, together with the words they are for
  const [found, setFound] = useState<{ words: string; people: Profile[] } | null>(null);
  const [connections, setConnections] = useState<Connections | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  // Bumping this number makes both lists load again
  const [version, setVersion] = useState(0);

  const reload = useCallback(() => setVersion((current) => current + 1), []);
  const loggedIn = user !== null;

  // Your connections and requests. Checked again every few seconds,
  // so new requests and the green "online" dots stay up to date.
  useEffect(() => {
    if (!loggedIn) {
      return;
    }
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;

    async function load() {
      try {
        const result = await api<Connections>("/people/connections");
        if (cancelled) return;
        setConnections(result);
      } catch {
        if (cancelled) return;
        setProblem("Couldn't load your connections. Refresh the page.");
      }
      timer = setTimeout(load, REFRESH_EVERY_MS);
    }

    load();
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [loggedIn, version]);

  // Search results. Waits a moment after you stop typing, so we don't ask on every letter.
  useEffect(() => {
    if (!loggedIn) {
      return;
    }
    let cancelled = false;
    const words = search.trim();
    const timer = setTimeout(() => {
      api<Profile[]>(`/people/search?q=${encodeURIComponent(words)}`)
        .then((people) => {
          if (!cancelled) setFound({ words, people });
        })
        .catch(() => {
          if (!cancelled) setProblem("Couldn't search right now. Try again.");
        });
    }, 300);
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [loggedIn, search, version]);

  if (user === null) {
    return null;
  }

  const searched = found !== null && found.words.length > 0;

  return (
    <>
      <AppHeader user={user} refreshKey={version} />

      <main className="mx-auto w-full max-w-3xl flex-1 px-5 pb-28 pt-10 sm:px-8 sm:pb-20 sm:pt-14">
        <h1 className={`${HEADLINE} text-4xl sm:text-5xl`}>People</h1>
        <p className="mt-4 text-[15px] text-graphite">Connect with people, then invite your connections to compete.</p>

        {problem && (
          <p role="alert" className={`mt-6 ${ALERT}`}>
            {problem}
          </p>
        )}

        <InviteFriends />

        {connections && <Section title="Requests for you" people={connections.received} onChanged={reload} />}

        <section className="mt-10">
          <label htmlFor="people-search" className="sr-only">
            Find people
          </label>
          <div className="relative">
            <span className="pointer-events-none absolute inset-y-0 left-4 flex items-center text-graphite">
              <Icon name="search" className="h-4 w-4" />
            </span>
            <input
              id="people-search"
              dir="auto"
              type="search"
              autoComplete="off"
              placeholder="Search by name or username"
              value={search}
              onChange={(event) => {
                setSearch(event.target.value);
                setProblem(null);
              }}
              className={SEARCH_INPUT}
            />
          </div>

          {found && found.people.length > 0 && (
            <>
              <p className="mt-8 text-sm text-graphite">
                {searched
                  ? "Results"
                  : found.people.some((person) => person.shared_interests.length > 0)
                    ? "Suggested for you"
                    : "Newest members"}
              </p>
              <ul className="mt-2 border-t border-rule">
                {found.people.map((person) => (
                  <PersonRow key={person.username} person={person} onChanged={reload} />
                ))}
              </ul>
            </>
          )}
          {found && found.people.length === 0 && (
            <p className="mt-8 text-[15px] text-graphite">
              {searched ? "Nobody matches that search. Check the spelling." : "You're the first one here."}
            </p>
          )}
        </section>

        {connections && (
          <>
            <Section title="Your connections" people={connections.connected} onChanged={reload} />
            <Section title="Requests you sent" people={connections.sent} onChanged={reload} />
          </>
        )}
      </main>
    </>
  );
}
