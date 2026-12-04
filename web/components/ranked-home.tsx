// web/components/ranked-home.tsx
"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";

import { api, ApiError } from "../lib/api";
import { ordinal } from "../lib/format";
import {
  countRounds,
  describeMove,
  formatCountdown,
  formatHours,
  secondsFrom,
  tierName,
  trackName,
  useTicker,
  type RankedMe,
  type RankedOptions,
  type Tier,
  type Track,
} from "../lib/ranked";
import { ALERT, HEADLINE, LABEL, PRIMARY_BUTTON, SELECT, SMALL_BUTTON, SMALL_PRIMARY_BUTTON } from "../lib/styles";
import { useRequiredUser } from "../lib/use-current-user";
import { AppHeader } from "./app-header";
import { Icon } from "./icons";
import { Rule, Rules } from "./rules";
import { TierBadge } from "./tier-badge";

// How often the page checks on lines and rounds that are still moving
const REFRESH_EVERY_MS = 15000;

function errorMessage(err: unknown): string {
  return err instanceof ApiError ? err.message : "Something went wrong. Try again.";
}

function roundLink(roundId: string): string {
  return `/ranked/round?id=${encodeURIComponent(roundId)}`;
}

// The language this device asks for, if it's on the list. Otherwise English.
function likelyLanguage(options: RankedOptions): string {
  const codes = new Set(options.languages.map((language) => language.code));
  const wanted = typeof navigator === "undefined" ? [] : navigator.languages ?? [navigator.language];
  for (const tag of wanted) {
    const code = tag.toLowerCase().split("-")[0];
    if (codes.has(code)) return code;
  }
  return codes.has("en") ? "en" : (options.languages[0]?.code ?? "");
}

// A checkbox drawn to match the app
function Tick({ checked, onChange, children }: { checked: boolean; onChange: (value: boolean) => void; children: ReactNode }) {
  return (
    <label className="relative flex cursor-pointer items-start gap-3 text-[15px] leading-6 text-ink">
      <input type="checkbox" checked={checked} onChange={(event) => onChange(event.target.checked)} className="peer sr-only" />
      <span
        aria-hidden="true"
        className="mt-0.5 inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-md border border-line-strong text-on-brand transition-colors peer-checked:border-brand peer-checked:bg-brand peer-focus-visible:ring-2 peer-focus-visible:ring-brand peer-focus-visible:ring-offset-2"
      >
        {checked && <Icon name="check" className="h-3.5 w-3.5" />}
      </span>
      <span>{children}</span>
    </label>
  );
}

// Shown once, before someone's first ranked round
function ConsentCard({ busy, onAgree }: { busy: boolean; onAgree: () => void }) {
  const [adult, setAdult] = useState(false);
  const [agree, setAgree] = useState(false);
  const ready = adult && agree;

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (ready) {
      onAgree();
    }
  }

  return (
    <section aria-labelledby="consent-title" className="mt-10 rounded-2xl border border-line p-6 sm:p-8">
      <h2 id="consent-title" className="text-xl font-semibold text-ink">
        Before your first ranked round
      </h2>
      <div className="mt-5">
        <Rules>
          <Rule>Answer on your own. Copying and pasting are turned off in ranked rounds.</Rule>
          <Rule>An AI judge scores every answer, using a guide written for each task.</Rule>
          <Rule>
            Your ranked answers may be used to train and test AI models, including by companies we work with. We remove
            your name and contact details first.
          </Rule>
          <Rule>Challenges you play with friends aren&apos;t part of this.</Rule>
        </Rules>
      </div>
      <form onSubmit={handleSubmit} className="mt-7 flex flex-col gap-4 border-t border-rule pt-6">
        <Tick checked={adult} onChange={setAdult}>
          I&apos;m 18 or older.
        </Tick>
        <Tick checked={agree} onChange={setAgree}>
          I agree that my ranked answers can be used to train and test AI models.
        </Tick>
        <button type="submit" disabled={!ready} aria-busy={busy} className={`mt-2 w-full sm:w-auto sm:self-start ${PRIMARY_BUTTON}`}>
          {busy ? "Saving…" : "Start ranked play"}
        </button>
      </form>
    </section>
  );
}

type TrackRowProps = {
  track: Track;
  options: RankedOptions;
  // Seconds until the round closes, counted on this device
  seconds: number | null;
  busy: string | null;
  onJoin: () => void;
  onLeave: () => void;
};

function TrackRow({ track, options, seconds, busy, onJoin, onLeave }: TrackRowProps) {
  const key = `${track.field}:${track.language}`;
  const last = track.last_result;
  let status: ReactNode = null;
  let action: ReactNode = null;

  if (track.state === "idle") {
    action = (
      <button type="button" onClick={onJoin} aria-busy={busy === `join:${key}`} className={SMALL_PRIMARY_BUTTON}>
        {busy === `join:${key}` ? "Joining…" : "Join next round"}
      </button>
    );
  } else if (track.state === "waiting") {
    status = (
      <>
        <p className="mt-3 flex items-center gap-2 text-sm font-medium text-ink">
          <span className="h-2 w-2 shrink-0 animate-pulse rounded-full bg-ink" />
          Waiting for players: {track.waiting_count ?? 1} of {options.group_size}
        </p>
        <p className="mt-1 text-sm text-graphite">
          A round starts with {options.group_size} players, or with {options.min_group} after a day of waiting.
        </p>
      </>
    );
    action = (
      <button type="button" onClick={onLeave} aria-busy={busy === `leave:${key}`} className={SMALL_BUTTON}>
        {busy === `leave:${key}` ? "Leaving…" : "Leave the line"}
      </button>
    );
  } else if (track.state === "preparing") {
    status = (
      <p className="mt-3 flex items-center gap-2 text-sm font-medium text-ink">
        <span className="h-2 w-2 shrink-0 animate-pulse rounded-full bg-ink" />
        Your group is ready. The AI is writing the tasks.
      </p>
    );
  } else if (track.state === "playing") {
    status = (
      <p className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm">
        <span className="inline-flex items-center gap-2 font-medium text-live">
          <span className="h-2 w-2 shrink-0 rounded-full bg-live" />
          Your round is open
        </span>
        {seconds !== null && <span className="text-graphite">Closes in {formatCountdown(seconds)}</span>}
      </p>
    );
  } else {
    status = (
      <p className="mt-3 text-sm text-ink">
        Answers sent. {seconds ? `Results in ${formatCountdown(seconds)}.` : "Results soon."}
      </p>
    );
  }

  if (track.round_id && track.state !== "idle" && track.state !== "waiting") {
    action =
      track.state === "playing" ? (
        <Link href={roundLink(track.round_id)} className={SMALL_PRIMARY_BUTTON}>
          Open round
        </Link>
      ) : (
        <Link href={roundLink(track.round_id)} className={SMALL_BUTTON}>
          {track.state === "done" ? "View round" : "Open"}
        </Link>
      );
  }

  return (
    <li className="flex flex-col gap-4 border-b border-rule py-5 sm:flex-row sm:items-start sm:gap-6">
      <div className="flex min-w-0 flex-1 gap-4">
        <TierBadge tier={track.tier} filled />
        <div className="min-w-0 flex-1">
          <h3 className="text-base font-semibold text-ink">{trackName(options, track.field, track.language)}</h3>
          <p className="mt-0.5 flex flex-wrap gap-x-3 text-sm text-graphite">
            <span>{tierName(options, track.tier)}</span>
            <span>{track.points.toLocaleString()} points</span>
            <span>{countRounds(track.rounds_played)}</span>
          </p>
          {status}
          {last && (
            <p className="mt-3 text-sm text-graphite">
              Last round: {ordinal(last.place)} of {last.group_size}. {describeMove(last.move, tierName(options, last.tier_after))}{" "}
              <Link href={roundLink(last.round_id)} className="font-medium text-link underline underline-offset-4">
                See results
              </Link>
            </p>
          )}
        </div>
      </div>
      {action && <div className="flex shrink-0 pl-15 sm:pl-0 sm:pt-1">{action}</div>}
    </li>
  );
}

// A drop-down list with its label
function Choice({
  id,
  label,
  value,
  onChange,
  children,
}: {
  id: string;
  label: string;
  value: string;
  onChange: (value: string) => void;
  children: ReactNode;
}) {
  return (
    <div className="flex min-w-0 flex-col gap-2">
      <label htmlFor={id} className={LABEL}>
        {label}
      </label>
      <div className="relative">
        <select id={id} value={value} onChange={(event) => onChange(event.target.value)} className={SELECT}>
          {children}
        </select>
        <span className="pointer-events-none absolute inset-y-0 right-3.5 flex items-center text-graphite">
          <Icon name="chevronDown" className="h-4 w-4" />
        </span>
      </div>
    </div>
  );
}

function JoinForm({
  options,
  first,
  busy,
  onJoin,
}: {
  options: RankedOptions;
  first: boolean;
  busy: boolean;
  onJoin: (field: string, language: string) => void;
}) {
  const [field, setField] = useState(options.fields[0]?.key ?? "");
  const [language, setLanguage] = useState(() => likelyLanguage(options));
  const chosen = options.fields.find((item) => item.key === field);

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    onJoin(field, language);
  }

  return (
    <section aria-labelledby="join-title" className="mt-14">
      <h2 id="join-title" className="text-lg font-semibold text-ink">
        {first ? "Pick your first track" : "Add a track"}
      </h2>
      <p className="mt-1 text-sm text-graphite">
        A track is one field in one language. You can compete in up to {options.max_tracks}.
      </p>
      <form onSubmit={handleSubmit} className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2">
        <Choice id="join-field" label="Field" value={field} onChange={setField}>
          {options.fields.map((item) => (
            <option key={item.key} value={item.key}>
              {item.name}
            </option>
          ))}
        </Choice>
        <Choice id="join-language" label="Language" value={language} onChange={setLanguage}>
          {options.languages.map((item) => (
            <option key={item.code} value={item.code}>
              {item.native ? `${item.name} (${item.native})` : item.name}
            </option>
          ))}
        </Choice>
        {chosen && (
          <p className="text-sm text-graphite sm:col-span-2">
            Each round stays open for {formatHours(chosen.window_hours)}. After you press Start, you have{" "}
            {chosen.answer_minutes} minutes to answer.
          </p>
        )}
        <div className="sm:col-span-2">
          <button type="submit" aria-busy={busy} className={`w-full sm:w-auto ${PRIMARY_BUTTON}`}>
            {busy ? "Joining…" : "Join next round"}
          </button>
        </div>
      </form>
    </section>
  );
}

// The 10 tiers from the top down. The top ones open the AI Training Lab.
function Ladder({ options, tracks }: { options: RankedOptions; tracks: Track[] }) {
  const fromTop = [...options.tiers].sort((a, b) => b.number - a.number);
  const lab = fromTop.filter((tier) => tier.lab);
  const rest = fromTop.filter((tier) => !tier.lab);
  const labStart = lab.length > 0 ? lab[lab.length - 1].name : null;

  function rung(tier: Tier) {
    const mine = tracks.filter((track) => track.tier === tier.number);
    return (
      <li key={tier.number} className="flex items-center gap-3 py-1.5">
        <TierBadge tier={tier.number} size="sm" filled={mine.length > 0} lab={tier.lab} />
        <span className="min-w-0 flex-1">
          <span className="block text-[15px] font-medium leading-tight text-ink">{tier.name}</span>
          {mine.length > 0 && (
            <span className="mt-0.5 block truncate text-xs text-graphite">
              You: {mine.map((track) => trackName(options, track.field, track.language)).join(", ")}
            </span>
          )}
        </span>
      </li>
    );
  }

  return (
    <section aria-labelledby="tiers-title" className="lg:sticky lg:top-24">
      <h2 id="tiers-title" className="text-sm font-semibold text-ink">
        The {options.tiers.length} tiers
      </h2>
      {lab.length > 0 && (
        <div className="contrast mt-3 rounded-2xl px-4 pb-4 pt-3.5">
          <p className="text-sm font-semibold">AI Training Lab</p>
          <ol className="mt-2">{lab.map(rung)}</ol>
          <p className="mt-3 text-xs leading-relaxed text-graphite">
            From {labStart} up, you can do paid work teaching and testing AI models. Coming soon.
          </p>
        </div>
      )}
      <ol className="mt-2 px-4">{rest.map(rung)}</ol>
    </section>
  );
}

export function RankedHome() {
  const user = useRequiredUser();
  const router = useRouter();
  const [options, setOptions] = useState<RankedOptions | null>(null);
  const [me, setMe] = useState<RankedMe | null>(null);
  // When the last answer from the server arrived, on this device's clock
  const [receivedAt, setReceivedAt] = useState(0);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  // The button being worked on, like "join:medicine:am"
  const [busy, setBusy] = useState<string | null>(null);
  // Bumped by "Try again"
  const [attempt, setAttempt] = useState(0);
  // Every check gets a number, so an older answer that arrives late never replaces a newer one
  const sent = useRef(0);
  const shown = useRef(0);

  const counting = me !== null && me.tracks.some((track) => track.seconds_left !== null);
  const [now, setNow] = useTicker(counting);
  const loggedIn = user !== null;

  // number is the check's number, or null for the answer to something you just did.
  // That answer wins over every check sent before it, because those may have been read before your change.
  const show = useCallback(
    (next: RankedMe, number: number | null) => {
      if (number === null) {
        shown.current = sent.current;
      } else if (number <= shown.current) {
        return;
      } else {
        shown.current = number;
      }
      const at = Date.now();
      setMe(next);
      setReceivedAt(at);
      setNow(at);
    },
    [setNow],
  );

  // The lists of tiers, fields and languages, and where you stand
  useEffect(() => {
    if (!loggedIn) {
      return;
    }
    let cancelled = false;
    const number = ++sent.current;
    Promise.all([api<RankedOptions>("/ranked/options"), api<RankedMe>("/ranked/me")])
      .then(([loadedOptions, loadedMe]) => {
        if (cancelled) return;
        setOptions(loadedOptions);
        show(loadedMe, number);
        setLoadError(null);
      })
      .catch((err) => {
        if (cancelled) return;
        if (err instanceof ApiError && err.status === 401) {
          router.replace("/login");
          return;
        }
        setLoadError("Couldn't load ranked play. Check that the API is running, then try again.");
      });
    return () => {
      cancelled = true;
    };
  }, [loggedIn, attempt, router, show]);

  // While you're in a line or a round, check every few seconds so the page moves on by itself
  const moving = me !== null && me.tracks.some((track) => track.state !== "idle");
  useEffect(() => {
    if (!moving) {
      return;
    }
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;

    async function refresh() {
      const number = ++sent.current;
      try {
        const next = await api<RankedMe>("/ranked/me");
        if (cancelled) return;
        show(next, number);
      } catch (err) {
        if (cancelled) return;
        if (err instanceof ApiError && err.status === 401) {
          router.replace("/login");
          return;
        }
        // If one check fails, the next one tries again
      }
      if (!cancelled) {
        timer = setTimeout(refresh, REFRESH_EVERY_MS);
      }
    }

    timer = setTimeout(refresh, REFRESH_EVERY_MS);
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [moving, router, show]);

  async function act(key: string, path: string, body: object) {
    if (busy !== null) {
      return;
    }
    setBusy(key);
    setProblem(null);
    try {
      show(await api<RankedMe>(path, { method: "POST", body }), null);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        router.replace("/login");
        return;
      }
      setProblem(errorMessage(err));
    } finally {
      setBusy(null);
    }
  }

  if (user === null) {
    return null;
  }

  const groupSize = options?.group_size ?? 20;
  const movers = Math.floor(groupSize / 4);
  const canAddTrack = me !== null && me.tracks.length < me.max_tracks;

  return (
    <>
      <AppHeader user={user} />

      <main className="mx-auto w-full max-w-5xl flex-1 px-5 pb-28 pt-10 sm:px-8 sm:pb-20 sm:pt-14">
        <div className="grid grid-cols-1 gap-14 lg:grid-cols-[minmax(0,1fr)_280px]">
          <div className="min-w-0">
            <h1 className={`${HEADLINE} text-4xl sm:text-5xl`}>Ranked</h1>
            <p className="mt-4 max-w-xl text-[15px] leading-relaxed text-graphite">
              Compete in a group of up to {groupSize} people in your field and language. Everyone gets the same tasks,
              and an AI judge scores the answers. In a full group, the top {movers} move up a tier and the bottom{" "}
              {movers} move down.
            </p>

            {problem && (
              <p role="alert" className={`mt-6 ${ALERT}`}>
                {problem}
              </p>
            )}

            {me === null && !loadError && <p className="mt-10 text-sm text-graphite">Loading…</p>}

            {me === null && loadError && (
              <div className="mt-10 flex flex-col items-start gap-3">
                <p role="alert" className={ALERT}>
                  {loadError}
                </p>
                <button type="button" onClick={() => setAttempt((count) => count + 1)} className={SMALL_BUTTON}>
                  Try again
                </button>
              </div>
            )}

            {me !== null && !me.consented && (
              <ConsentCard
                busy={busy === "consent"}
                onAgree={() => act("consent", "/ranked/consent", { adult: true, agree: true })}
              />
            )}

            {me !== null && me.consented && options !== null && (
              <>
                {me.tracks.length > 0 && (
                  <section aria-labelledby="tracks-title" className="mt-12">
                    <h2 id="tracks-title" className="text-lg font-semibold text-ink">
                      Your tracks{" "}
                      <span className="font-normal text-graphite">
                        {me.tracks.length} of {me.max_tracks}
                      </span>
                    </h2>
                    <ul className="mt-3 border-t border-rule">
                      {me.tracks.map((track) => {
                        const body = { field: track.field, language: track.language };
                        const key = `${track.field}:${track.language}`;
                        return (
                          <TrackRow
                            key={key}
                            track={track}
                            options={options}
                            seconds={secondsFrom(receivedAt, track.seconds_left, now)}
                            busy={busy}
                            onJoin={() => act(`join:${key}`, "/ranked/join", body)}
                            onLeave={() => act(`leave:${key}`, "/ranked/leave", body)}
                          />
                        );
                      })}
                    </ul>
                  </section>
                )}

                {canAddTrack && (
                  <JoinForm
                    options={options}
                    first={me.tracks.length === 0}
                    busy={busy === "join"}
                    onJoin={(field, language) => act("join", "/ranked/join", { field, language })}
                  />
                )}
              </>
            )}
          </div>

          <aside className="min-w-0 lg:pt-3">{options && <Ladder options={options} tracks={me?.tracks ?? []} />}</aside>
        </div>
      </main>
    </>
  );
}
