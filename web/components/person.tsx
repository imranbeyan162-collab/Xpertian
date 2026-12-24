// web/components/person.tsx
"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";

import { api, ApiError, type PersonRecord, type Profile } from "../lib/api";
import { firstName, nameOf } from "../lib/format";
import { ALERT, HEADLINE, SMALL_PRIMARY_BUTTON, TEXT_BUTTON } from "../lib/styles";
import { useRequiredUser } from "../lib/use-current-user";
import { AppHeader } from "./app-header";
import { Avatar } from "./avatar";
import { ConnectButtons } from "./person-row";
import { RecordSection } from "./record";

// One person's public profile, opened from a link like /person?u=sara_99
export function Person() {
  const user = useRequiredUser();
  const username = (useSearchParams().get("u") ?? "").toLowerCase();
  const [person, setPerson] = useState<Profile | null>(null);
  const [record, setRecord] = useState<PersonRecord | null>(null);
  const [problem, setProblem] = useState<string | null>(null);

  const loggedIn = user !== null;

  useEffect(() => {
    if (!loggedIn || !username) {
      return;
    }
    let cancelled = false;
    const address = `/people/u/${encodeURIComponent(username)}`;
    // The profile is still worth showing when only the matches can't be loaded
    Promise.all([api<Profile>(address), api<PersonRecord>(`${address}/record`).catch(() => null)])
      .then(([profile, matches]) => {
        if (cancelled) return;
        setPerson(profile);
        setRecord(matches);
        setProblem(null);
      })
      .catch((err) => {
        if (!cancelled) {
          setProblem(err instanceof ApiError ? err.message : "Couldn't load this profile. Refresh the page.");
        }
      });
    return () => {
      cancelled = true;
    };
  }, [loggedIn, username]);

  if (user === null) {
    return null;
  }

  return (
    <>
      <AppHeader user={user} />

      <main className="mx-auto w-full max-w-3xl flex-1 px-5 pb-28 pt-6 sm:px-8 sm:pb-20 sm:pt-8">
        <Link href="/people" className={`-ml-3 ${TEXT_BUTTON}`}>
          Back to people
        </Link>

        {(problem || !username) && (
          <p role="alert" className={`mt-6 ${ALERT}`}>
            {problem ?? "This link is missing a username."}
          </p>
        )}

        {person && (
          <article className="mt-6 sm:mt-8">
            <div className="flex flex-wrap items-end justify-between gap-6">
              <div className="flex min-w-0 items-center gap-5">
                <Avatar
                  name={nameOf(person)}
                  username={person.username}
                  avatarUrl={person.avatar_url}
                  size="xl"
                  online={person.online}
                />
                <div className="min-w-0">
                  <h1 dir="auto" className={`${HEADLINE} break-words text-3xl sm:text-4xl`}>
                    {nameOf(person)}
                  </h1>
                  <p className="mt-2 truncate text-[15px] text-graphite">
                    @{person.username}
                    {person.online && <span className="text-good">, online now</span>}
                  </p>
                  {person.field_name && (
                    <p dir="auto" className="mt-1 truncate text-[15px] font-medium text-ink">
                      {person.field_name}
                    </p>
                  )}
                </div>
              </div>
              <div className="flex flex-wrap items-center gap-x-4 gap-y-3">
                {person.relation === "connected" && (
                  <Link href={`/challenges/new?with=${person.username}`} className={SMALL_PRIMARY_BUTTON}>
                    Challenge
                  </Link>
                )}
                <ConnectButtons person={person} onChanged={setPerson} />
              </div>
            </div>

            {person.headline && (
              <p dir="auto" className="mt-6 text-lg text-ink sm:text-xl">
                {person.headline}
              </p>
            )}

            <RecordSection
              record={record}
              name={firstName(person.display_name, person.username)}
              self={person.relation === "self"}
            />

            {person.bio && (
              <section className="mt-10 border-t border-rule pt-6">
                <h2 className="text-sm font-semibold text-ink">About</h2>
                <p dir="auto" className="mt-2 max-w-prose whitespace-pre-line text-[15px] leading-relaxed text-ink">
                  {person.bio}
                </p>
              </section>
            )}

            {person.interests.length > 0 && (
              <section className="mt-10 border-t border-rule pt-6">
                <h2 className="text-sm font-semibold text-ink">Interests</h2>
                <ul className="mt-3 flex flex-wrap gap-2">
                  {person.interests.map((interest) => (
                    <li key={interest} dir="auto" className="rounded-full bg-mist px-3.5 py-1.5 text-sm text-ink">
                      {interest}
                    </li>
                  ))}
                </ul>
                {person.shared_interests.length > 0 && (
                  <p className="mt-3 text-[15px] text-graphite">
                    You&apos;re both into <bdi>{person.shared_interests.join(", ")}</bdi>.
                  </p>
                )}
              </section>
            )}

            {!person.headline && !person.bio && person.interests.length === 0 && (
              <p className="mt-10 border-t border-rule pt-6 text-[15px] text-graphite">
                {person.relation === "self"
                  ? "Your profile is empty. Add a few details so people know who you are."
                  : "This person hasn't filled in their profile yet."}
              </p>
            )}
          </article>
        )}
      </main>
    </>
  );
}
