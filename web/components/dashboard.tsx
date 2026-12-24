// web/components/dashboard.tsx
"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { api, ApiError, type ChallengeSummary, type Connections, type Invitation, type MyPoints, type TopicPoints, type User } from "../lib/api";
import { OPEN_FIELDS } from "../lib/fields";
import { countQuestions, describeChallenge, firstName, formatTimer, greeting, nameOf, secondsEach } from "../lib/format";
import { describeProgress, POINTS_PER_LEVEL, TOP_LEVEL } from "../lib/points";
import { ALERT, BIG_PRIMARY_BUTTON, BIG_SECONDARY_BUTTON, HEADLINE, PRIMARY_BUTTON, SECONDARY_BUTTON } from "../lib/styles";
import { AppHeader } from "./app-header";
import { Avatar } from "./avatar";

const PHASE_WORDS: Record<ChallengeSummary["phase"], string> = {
  waiting: "Not started",
  live: "Live now",
  finished: "Finished",
};

// One topic: your level, your points, and how far it is to the next level
function TopicRow({ topic }: { topic: TopicPoints }) {
  const top = topic.level >= TOP_LEVEL;
  const intoLevel = topic.points - (topic.level - 1) * POINTS_PER_LEVEL;
  return (
    <li className="border-b border-rule py-5">
      <div className="flex items-end justify-between gap-4">
        <div className="min-w-0">
          <p className="text-[15px] font-semibold text-ink">{topic.name}</p>
          <p className="mt-0.5 text-sm text-graphite">Level {topic.level}</p>
        </div>
        {/* Grey while it's only where you'd start: these points aren't yours yet */}
        <p className={`font-display text-4xl font-bold leading-none tabular-nums ${topic.start_from ? "text-graphite" : "text-ink"}`}>
          {topic.points.toLocaleString("en")}
          <span className="sr-only"> points</span>
        </p>
      </div>
      <div className="mt-3 h-1 overflow-hidden rounded-full bg-line" aria-hidden="true">
        <div className="h-full rounded-full bg-brand" style={{ width: `${top ? 100 : (intoLevel / POINTS_PER_LEVEL) * 100}%` }} />
      </div>
      <p className="mt-2 flex flex-wrap justify-between gap-x-4 text-sm text-graphite">
        <span>{describeProgress(topic)}</span>
        <span>{topic.played === 0 ? "Not played yet" : `${topic.played} played, ${topic.won} won`}</span>
      </p>
    </li>
  );
}

// Your points and level in every topic, plus the points kept in fields you played before.
// They never add together.
function PointsSection({ points }: { points: MyPoints }) {
  return (
    <section aria-labelledby="points-title" className="mt-14">
      <div className="flex items-baseline justify-between gap-4">
        <h2 id="points-title" className="text-lg font-semibold text-ink">
          Your points
        </h2>
        {OPEN_FIELDS.length > 1 && (
          <Link href="/profile" className="text-sm font-semibold text-link underline underline-offset-4">
            Switch field
          </Link>
        )}
      </div>

      {points.topics.length > 0 ? (
        <ul className="mt-4 border-t border-rule">
          {points.topics.map((topic) => (
            <TopicRow key={topic.key} topic={topic} />
          ))}
        </ul>
      ) : (
        <p className="mt-3 max-w-lg text-[15px] leading-relaxed text-graphite">
          Your field isn&apos;t on our list yet, so you play just for fun for now. Points start once we add it.
        </p>
      )}

      {points.others.length > 0 && (
        <div className="mt-6">
          <h3 className="text-sm font-semibold text-ink">Kept in your other fields</h3>
          <ul className="mt-2">
            {points.others.map((field) => (
              <li
                key={field.key}
                className="flex items-baseline justify-between gap-4 border-b border-rule py-3 text-[15px] text-graphite"
              >
                <span>{field.name}</span>
                <span className="font-display text-xl font-bold tabular-nums text-ink">
                  {field.points.toLocaleString("en")}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}

// Your challenges as a list: one line each, with where they stand
function ChallengeList({ challenges }: { challenges: ChallengeSummary[] }) {
  return (
    <ul className="mt-4 border-t border-rule">
      {challenges.map((challenge) => (
        <li key={challenge.id} className="border-b border-rule">
          <Link
            href={`/play?code=${challenge.join_code}`}
            className="group flex items-center gap-4 py-4 outline-none focus-visible:bg-mist"
          >
            <span className="min-w-0 flex-1">
              <span dir="auto" className="block w-fit max-w-full truncate text-[15px] font-semibold text-ink group-hover:underline">
                {challenge.title}
              </span>
              <span className="mt-0.5 flex flex-wrap items-center gap-x-3 text-sm text-graphite">
                <span className={challenge.phase === "live" ? "inline-flex items-center gap-1.5 font-medium text-live" : undefined}>
                  {challenge.phase === "live" && <span className="h-1.5 w-1.5 rounded-full bg-live" />}
                  {PHASE_WORDS[challenge.phase]}
                </span>
                <span>{countQuestions(challenge.question_count)}</span>
                <span>Up to {formatTimer(challenge.duration_seconds)}</span>
              </span>
            </span>
            <span className="shrink-0 text-sm font-semibold text-ink">
              {challenge.phase === "finished" ? "Results" : "Open"}
            </span>
          </Link>
        </li>
      ))}
    </ul>
  );
}

export function Dashboard({ user }: { user: User }) {
  const router = useRouter();
  // null while loading, "error" if the list couldn't be fetched
  const [challenges, setChallenges] = useState<ChallengeSummary[] | null | "error">(null);
  const [joined, setJoined] = useState<ChallengeSummary[]>([]);
  // Kept fresh by the header, which checks every few seconds
  const [invitations, setInvitations] = useState<Invitation[]>([]);
  // Loaded by the header too
  const [connections, setConnections] = useState<Connections | null>(null);
  // The invitation being answered right now
  const [answering, setAnswering] = useState<string | null>(null);
  // Invitations already answered, hidden until the next check confirms it
  const [answered, setAnswered] = useState<string[]>([]);
  const [inviteError, setInviteError] = useState<string | null>(null);
  const [points, setPoints] = useState<MyPoints | null>(null);

  useEffect(() => {
    let cancelled = false;
    api<ChallengeSummary[]>("/challenges/mine")
      .then((list) => {
        if (!cancelled) setChallenges(list);
      })
      .catch(() => {
        if (!cancelled) setChallenges("error");
      });
    api<ChallengeSummary[]>("/challenges/joined")
      .then((list) => {
        if (!cancelled) setJoined(list);
      })
      .catch(() => {
        // The main list shows the error message. This list is simply left empty.
      });
    api<MyPoints>("/points/me")
      .then((loaded) => {
        if (!cancelled) setPoints(loaded);
      })
      .catch(() => {
        // Points are left out if they can't be loaded
      });
    return () => {
      cancelled = true;
    };
  }, [user.id]);

  async function handleAccept(invitation: Invitation) {
    if (answering !== null) {
      return;
    }
    setAnswering(invitation.id);
    setInviteError(null);
    try {
      const result = await api<{ join_code: string }>(`/invitations/${invitation.id}/accept`, { method: "POST" });
      router.push(`/play?code=${result.join_code}`);
    } catch (err) {
      setInviteError(err instanceof ApiError ? err.message : "Something went wrong. Try again.");
      setAnswering(null);
    }
  }

  async function handleDecline(invitation: Invitation) {
    if (answering !== null) {
      return;
    }
    setAnswering(invitation.id);
    setInviteError(null);
    try {
      await api(`/invitations/${invitation.id}/decline`, { method: "POST" });
      setAnswered((current) => [...current, invitation.id]);
    } catch (err) {
      setInviteError(err instanceof ApiError ? err.message : "Something went wrong. Try again.");
    } finally {
      setAnswering(null);
    }
  }

  const waitingInvitations = invitations.filter((invitation) => !answered.includes(invitation.id));
  const onlineNow = connections ? connections.connected.filter((person) => person.online) : [];
  const profileUnfinished = user.display_name === "" || user.avatar_url === null;

  return (
    <>
      <AppHeader user={user} onInvitations={setInvitations} onConnections={setConnections} />

      <main className="mx-auto w-full max-w-5xl flex-1 px-5 pb-28 pt-10 sm:px-8 sm:pb-20 sm:pt-14">
        <div className="grid grid-cols-1 gap-14 lg:grid-cols-[minmax(0,1fr)_260px]">
          <div className="min-w-0">
            <h1 className={`${HEADLINE} text-4xl sm:text-5xl`}>
              {greeting(new Date().getHours())}, <bdi>{firstName(user.display_name, user.username)}</bdi>.
            </h1>
            <div className="mt-8 flex flex-col gap-3 sm:flex-row">
              <Link href="/challenges/new" className={BIG_PRIMARY_BUTTON}>
                New challenge
              </Link>
              <Link href="/people#invite" className={BIG_SECONDARY_BUTTON}>
                Invite friends
              </Link>
            </div>

            {profileUnfinished && (
              <p className="mt-8 text-[15px] text-graphite">
                Add your photo and name so people know who they&apos;re playing.{" "}
                <Link href="/profile" className="font-semibold text-link underline underline-offset-4">
                  Finish your profile
                </Link>
              </p>
            )}

            {waitingInvitations.length > 0 && (
              <section id="invitations" aria-labelledby="invitations-title" className="mt-12">
                <h2 id="invitations-title" className="text-lg font-semibold text-ink">
                  Invitations
                </h2>
                <ul className="mt-4 flex flex-col gap-3">
                  {waitingInvitations.map((invitation) => (
                    <li
                      key={invitation.id}
                      className="contrast flex flex-col gap-5 rounded-2xl border border-line p-5 sm:flex-row sm:items-center"
                    >
                      <div className="flex min-w-0 flex-1 items-center gap-4">
                        <Avatar
                          name={invitation.host_name || invitation.host}
                          username={invitation.host}
                          avatarUrl={invitation.host_avatar_url}
                          size="md"
                        />
                        <div className="min-w-0">
                          <p className="text-sm text-graphite">
                            <bdi>{invitation.host_name || invitation.host}</bdi> invited you
                          </p>
                          <h3 dir="auto" className="w-fit max-w-full truncate text-base font-semibold text-ink">
                            {invitation.title}
                          </h3>
                          <p className="text-sm text-graphite">
                            {describeChallenge(invitation.question_count, secondsEach(invitation.duration_seconds, invitation.question_count))}
                          </p>
                        </div>
                      </div>
                      <div className="flex shrink-0 gap-2" aria-busy={answering === invitation.id}>
                        <button
                          type="button"
                          onClick={() => handleAccept(invitation)}
                          className={`${PRIMARY_BUTTON} flex-1 sm:flex-none`}
                        >
                          Join
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDecline(invitation)}
                          className={`${SECONDARY_BUTTON} flex-1 sm:flex-none`}
                        >
                          No thanks
                        </button>
                      </div>
                    </li>
                  ))}
                </ul>
                {inviteError && (
                  <p role="alert" className={`mt-3 ${ALERT}`}>
                    {inviteError}
                  </p>
                )}
              </section>
            )}

            {points && <PointsSection points={points} />}

            <section aria-labelledby="mine-title" className="mt-14">
              <h2 id="mine-title" className="text-lg font-semibold text-ink">
                Your challenges
              </h2>

              {challenges === null && <p className="mt-4 text-sm text-graphite">Loading…</p>}

              {challenges === "error" && (
                <p role="alert" className={`mt-4 ${ALERT}`}>
                  Couldn&apos;t load your challenges. Check that the API is running, then refresh the page.
                </p>
              )}

              {Array.isArray(challenges) && challenges.length === 0 && (
                <div className="mt-4 border-t border-rule pt-6">
                  <p className="text-[15px] text-graphite">
                    You haven&apos;t made a challenge yet. Make one and invite someone to race you.
                  </p>
                  <Link href="/challenges/new" className="mt-3 inline-block text-[15px] font-semibold text-link underline underline-offset-4">
                    Create your first challenge
                  </Link>
                </div>
              )}

              {Array.isArray(challenges) && challenges.length > 0 && <ChallengeList challenges={challenges} />}
            </section>

            {joined.length > 0 && (
              <section aria-labelledby="joined-title" className="mt-14">
                <h2 id="joined-title" className="text-lg font-semibold text-ink">
                  Challenges you joined
                </h2>
                <ChallengeList challenges={joined} />
              </section>
            )}
          </div>

          <aside className="min-w-0 lg:pt-3">
            <section aria-labelledby="online-title">
              <h2 id="online-title" className="flex items-center gap-2 text-sm font-semibold text-ink">
                <span className="h-2 w-2 rounded-full bg-online" />
                Online now
              </h2>
              {connections === null ? (
                <p className="mt-3 text-sm text-graphite">Checking…</p>
              ) : onlineNow.length === 0 ? (
                <p className="mt-3 text-sm text-graphite">
                  None of your connections are online.{" "}
                  <Link href="/people" className="font-medium text-link underline underline-offset-4">
                    Find people
                  </Link>
                </p>
              ) : (
                <ul className="mt-3 flex flex-col">
                  {onlineNow.slice(0, 8).map((person) => (
                    <li key={person.username}>
                      <Link
                        href={`/person?u=${person.username}`}
                        className="flex items-center gap-3 rounded-lg py-2 outline-none hover:underline focus-visible:bg-mist"
                      >
                        <Avatar name={nameOf(person)} username={person.username} avatarUrl={person.avatar_url} size="sm" online />
                        <span dir="auto" className="min-w-0 truncate text-sm text-ink">
                          {nameOf(person)}
                        </span>
                      </Link>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </aside>
        </div>
      </main>
    </>
  );
}
