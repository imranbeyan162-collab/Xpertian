// web/components/auth-form.tsx
"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState, type SyntheticEvent } from "react";

import { api, ApiError, type Inviter, type User } from "../lib/api";
import { BRAND } from "../lib/brand";
import { OPEN_FIELDS, STARTING_FIELD } from "../lib/fields";
import { ALERT, BIG_PRIMARY_BUTTON, HEADLINE, INPUT, LABEL, TEXT_BUTTON } from "../lib/styles";
import { pointsByPlace } from "../lib/points";
import { useCurrentUser } from "../lib/use-current-user";
import { AvatarPicker } from "./avatar-picker";
import { FieldPicker } from "./field-picker";
import { Face, Frame, PointsChip, type Tint } from "./landing-parts";
import { Logo } from "./logo";

type Mode = "signup" | "login";

const COPY = {
  signup: {
    title: "Create your account",
    subtitle: "Free to join. Your first challenge is a minute away.",
    button: "Create account",
    busy: "Creating your account…",
    switchText: "Already have an account?",
    switchLink: "Log in",
    switchHref: "/login",
  },
  login: {
    title: "Welcome back",
    subtitle: "Log in to keep competing.",
    button: "Log in",
    busy: "Logging in…",
    switchText: "New here?",
    switchLink: "Create an account",
    switchHref: "/signup",
  },
} as const;

// The same rules the API enforces, checked early so people get a quick, clear message
function findProblem(mode: Mode, email: string, username: string, password: string, field: string): string | null {
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    return "Enter a valid email address.";
  }
  if (mode === "signup") {
    if (!/^[a-zA-Z0-9_]{3,30}$/.test(username)) {
      return "Usernames are 3 to 30 characters: letters, numbers, and underscores.";
    }
    if (password.length < 8) {
      return "Use a password with at least 8 characters.";
    }
  }
  if (password.length === 0) {
    return "Enter your password.";
  }
  if (password.length > 128) {
    return "That password is too long. Use 128 characters or fewer.";
  }
  if (mode === "signup" && field === "") {
    return "Pick your field.";
  }
  return null;
}

// The end of a challenge, to show what you're signing up for
const SAMPLE_RESULTS: { name: string; tint: Tint; detail: string }[] = [
  { name: "Lina Tesfaye", tint: "sand", detail: "9 of 10 correct" },
  { name: "You", tint: "ink", detail: "8 of 10 correct" },
  { name: "Omar Haddad", tint: "sky", detail: "7 of 10 correct" },
  { name: "Kenji Sato", tint: "sage", detail: "5 of 10 correct" },
  { name: "Sara Ahmed", tint: "rose", detail: "4 of 10 correct" },
];
// What the places are worth to people who just started
const SAMPLE_POINTS = pointsByPlace(SAMPLE_RESULTS.length, 0);

// The quiet side of the page on big screens, lit softly from above
function BrandPanel() {
  return (
    <aside className="contrast relative isolate hidden overflow-hidden border-l border-rule lg:flex lg:flex-col lg:justify-between lg:gap-12 lg:p-14">
      <div aria-hidden="true" className="glow pointer-events-none absolute -top-1/3 left-1/2 -z-10 h-[90%] w-[130%] -translate-x-1/2" />
      <div aria-hidden="true" className="pointer-events-none mx-auto w-full max-w-sm select-none pt-6">
        <Frame title="Results" aside="Geometry">
          <ol className="flex flex-col">
            {SAMPLE_RESULTS.map((row, index) => (
              <li
                key={row.name}
                className={`flex items-center gap-3 rounded-xl px-2 py-1.5 ${row.name === "You" ? "bg-mist" : ""}`}
              >
                <span className="w-4 text-center font-display text-lg font-bold leading-none tabular-nums text-ink">
                  {index + 1}
                </span>
                <Face name={row.name} tint={row.tint} size="sm" />
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-sm font-medium text-ink">{row.name}</span>
                  <span className="block truncate text-xs text-graphite">{row.detail}</span>
                </span>
                <PointsChip points={SAMPLE_POINTS[index]} />
              </li>
            ))}
          </ol>
        </Frame>
      </div>
      <p className={`${HEADLINE} max-w-md text-balance text-6xl`}>Prove what you know.</p>
    </aside>
  );
}

// Step 2 of signing up: a photo and a name
function PhotoStep({ user }: { user: User }) {
  const router = useRouter();
  const [avatarUrl, setAvatarUrl] = useState<string | null>(user.avatar_url);
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleContinue(event: SyntheticEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) {
      return;
    }
    const cleanName = name.trim();
    if (cleanName.length === 0) {
      router.push("/");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      // A brand-new account has an empty profile, so only the name is filled in
      await api("/people/me", {
        method: "PUT",
        body: { display_name: cleanName, headline: "", bio: "", interests: [] },
      });
      router.push("/");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong. Try again.");
      setBusy(false);
    }
  }

  return (
    <>
      <p className="text-sm text-graphite">Step 2 of 2</p>
      <h1 className={`${HEADLINE} mt-3 text-4xl`}>Add your photo</h1>
      <p className="mt-3 text-[15px] text-graphite">This is how people will see you when you play.</p>

      <form onSubmit={handleContinue} noValidate className="mt-10 flex flex-col gap-7">
        <AvatarPicker
          name={name.trim() || user.username}
          username={user.username}
          avatarUrl={avatarUrl}
          onChange={setAvatarUrl}
        />

        <div className="flex flex-col gap-2">
          <label htmlFor="display-name" className={LABEL}>
            Your name
          </label>
          <input
            id="display-name"
            dir="auto"
            type="text"
            autoComplete="name"
            maxLength={60}
            placeholder="Maya Chen"
            value={name}
            onChange={(event) => {
              setName(event.target.value);
              setError(null);
            }}
            className={`h-12 ${INPUT}`}
          />
        </div>

        {error && (
          <p role="alert" className={ALERT}>
            {error}
          </p>
        )}

        <div className="flex flex-col gap-2">
          <button type="submit" aria-busy={busy} className={`w-full ${BIG_PRIMARY_BUTTON}`}>
            {busy ? "Saving…" : "Continue"}
          </button>
          <button type="button" onClick={() => router.push("/")} className={`w-full ${TEXT_BUTTON}`}>
            Skip for now
          </button>
        </div>
      </form>
    </>
  );
}

// Whether a new person can come in: "checking", then "open", "closed" (they need a link),
// "old" (their link stopped working), or whoever invited them
type Door = "checking" | "open" | "closed" | "old" | Inviter;

function useDoor(mode: Mode, code: string): Door {
  const [door, setDoor] = useState<Door>(mode === "login" ? "open" : "checking");

  useEffect(() => {
    if (mode === "login") {
      return;
    }
    let cancelled = false;
    async function knock(): Promise<Door> {
      try {
        if (code) return await api<Inviter>(`/invite-links/${encodeURIComponent(code)}`);
        const { link_needed } = await api<{ link_needed: boolean }>("/invite-links");
        return link_needed ? "closed" : "open";
      } catch (err) {
        if (err instanceof ApiError && err.status === 404) return "old";
        // When we can't ask, show the form: signing up checks the link again anyway
        return "open";
      }
    }
    knock().then((answer) => {
      if (!cancelled) setDoor(answer);
    });
    return () => {
      cancelled = true;
    };
  }, [mode, code]);

  return door;
}

// What people see when they can't sign up
function ClosedDoor({ old }: { old: boolean }) {
  return (
    <>
      <h1 className={`${HEADLINE} text-balance text-4xl`}>{old ? "This link doesn't work any more" : "You need an invite"}</h1>
      <p className="mt-4 text-[15px] leading-relaxed text-graphite">
        {old
          ? "Ask your friend to send you their newest one."
          : `${BRAND.name} is open by invitation for now. Ask a friend who plays to send you their link.`}
      </p>
      <Link href="/login" className={`mt-8 w-full ${BIG_PRIMARY_BUTTON}`}>
        I already have an account
      </Link>
    </>
  );
}

export function AuthForm({ mode }: { mode: Mode }) {
  const router = useRouter();
  const [current] = useCurrentUser();
  // The end of a friend's invite link, like /signup?invite=abc
  const invite = (useSearchParams().get("invite") ?? "").trim();
  const door = useDoor(mode, invite);
  const inviter = typeof door === "object" ? door : null;
  const [email, setEmail] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [field, setField] = useState(STARTING_FIELD);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  // After signing up, the new account moves on to the photo step
  const [newUser, setNewUser] = useState<User | null>(null);

  const copy = COPY[mode];

  // Someone who is already logged in doesn't need this page. With a friend's link, they go to that friend.
  useEffect(() => {
    if (current === "loading" || current === null || door === "checking") {
      return;
    }
    const friend = inviter && inviter.username !== current.username ? inviter.username : null;
    router.replace(friend ? `/person?u=${encodeURIComponent(friend)}` : "/");
  }, [current, door, inviter, router]);

  async function handleSubmit(event: SyntheticEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) {
      return;
    }

    const cleanEmail = email.trim();
    const cleanUsername = username.trim();
    const problem = findProblem(mode, cleanEmail, cleanUsername, password, field);
    if (problem) {
      setError(problem);
      return;
    }

    setBusy(true);
    setError(null);
    try {
      if (mode === "signup") {
        await api("/auth/register", {
          method: "POST",
          body: {
            email: cleanEmail,
            username: cleanUsername,
            password,
            field,
            // The API decides whether a link is needed, and checks it again
            invite: invite.slice(0, 20),
          },
        });
      }
      const user = await api<User>("/auth/login", {
        method: "POST",
        body: { email: cleanEmail, password },
      });
      if (mode === "signup") {
        setNewUser(user);
      } else {
        router.push("/");
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong. Try again.");
      setBusy(false);
    }
  }

  // Typing again clears an old error message
  function clearError() {
    if (error) setError(null);
  }

  return (
    <main className="safe-top grid flex-1 grid-cols-1 lg:grid-cols-[1fr_1fr]">
      <section className="flex flex-col px-5 pb-10 pt-7 sm:px-10">
        <Link
          href="/"
          aria-label={`${BRAND.name} home`}
          className="w-fit rounded outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-4"
        >
          <Logo />
        </Link>

        <div className="mx-auto flex w-full max-w-sm flex-1 flex-col justify-center py-14">
          {newUser ? (
            <PhotoStep user={newUser} />
          ) : door === "checking" ? (
            <p role="status" className="text-[15px] text-graphite">
              {invite ? "Checking your invite…" : "One moment…"}
            </p>
          ) : door === "closed" || door === "old" ? (
            <ClosedDoor old={door === "old"} />
          ) : (
            <>
              {mode === "signup" && <p className="text-sm text-graphite">Step 1 of 2</p>}
              <h1 className={`${HEADLINE} mt-3 text-balance text-4xl`}>
                {inviter ? (
                  <>
                    <bdi>{inviter.name}</bdi> invites you to {BRAND.name}
                  </>
                ) : (
                  copy.title
                )}
              </h1>
              <p className="mt-3 text-[15px] text-graphite">
                {inviter ? "Maths against your friends, live. When you join, the two of you are connected." : copy.subtitle}
              </p>

              <form onSubmit={handleSubmit} noValidate className="mt-10 flex flex-col gap-5">
                <div className="flex flex-col gap-2">
                  <label htmlFor="email" className={LABEL}>
                    Email
                  </label>
                  <input
                    id="email"
                    type="email"
                    autoComplete="email"
                    placeholder="you@example.com"
                    value={email}
                    onChange={(event) => {
                      setEmail(event.target.value);
                      clearError();
                    }}
                    className={`h-12 ${INPUT}`}
                  />
                </div>

                {mode === "signup" && (
                  <div className="flex flex-col gap-2">
                    <label htmlFor="username" className={LABEL}>
                      Username
                    </label>
                    <input
                      id="username"
                      type="text"
                      autoComplete="username"
                      autoCapitalize="none"
                      spellCheck={false}
                      placeholder="maya_chen"
                      value={username}
                      onChange={(event) => {
                        setUsername(event.target.value);
                        clearError();
                      }}
                      className={`h-12 ${INPUT}`}
                    />
                  </div>
                )}

                <div className="flex flex-col gap-2">
                  <label htmlFor="password" className={LABEL}>
                    Password
                  </label>
                  <input
                    id="password"
                    type="password"
                    autoComplete={mode === "signup" ? "new-password" : "current-password"}
                    placeholder={mode === "signup" ? "At least 8 characters" : "Your password"}
                    value={password}
                    onChange={(event) => {
                      setPassword(event.target.value);
                      clearError();
                    }}
                    className={`h-12 ${INPUT}`}
                  />
                </div>

                {mode === "signup" && OPEN_FIELDS.length > 1 && (
                  <FieldPicker
                    field={field}
                    onField={(picked) => {
                      setField(picked);
                      clearError();
                    }}
                    hint="You earn points in your field, against people in the same field. You can switch it later in your profile."
                  />
                )}

                {error && (
                  <p role="alert" className={ALERT}>
                    {error}
                  </p>
                )}

                <button type="submit" aria-busy={busy} className={`mt-3 w-full ${BIG_PRIMARY_BUTTON}`}>
                  {busy ? copy.busy : copy.button}
                </button>
              </form>

              <p className="mt-8 text-[15px] text-graphite">
                {copy.switchText}{" "}
                <Link href={copy.switchHref} className="font-semibold text-link underline underline-offset-4">
                  {copy.switchLink}
                </Link>
              </p>
            </>
          )}
        </div>
      </section>

      <BrandPanel />
    </main>
  );
}
