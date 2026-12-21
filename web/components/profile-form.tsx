// web/components/profile-form.tsx
"use client";

import Link from "next/link";
import { useEffect, useState, type SyntheticEvent } from "react";

import { api, ApiError, type Profile, type ProfileUpdate } from "../lib/api";
import { ALERT, BIG_PRIMARY_BUTTON, HEADLINE, INPUT, LABEL } from "../lib/styles";
import { useRequiredUser } from "../lib/use-current-user";
import { AppHeader } from "./app-header";
import { AvatarPicker } from "./avatar-picker";
import { FieldSection } from "./field-section";

const MAX_INTERESTS = 10;

// "Maths, coding ,  maths" -> ["Maths", "coding"]. Chinese, Japanese and Arabic commas work too.
function splitInterests(text: string): string[] {
  const seen = new Set<string>();
  const interests: string[] = [];
  for (const part of text.split(/[,，、،;]/)) {
    const interest = part.trim();
    if (interest && !seen.has(interest.toLowerCase())) {
      seen.add(interest.toLowerCase());
      interests.push(interest);
    }
  }
  return interests;
}

export function ProfileForm() {
  const user = useRequiredUser();
  const [loaded, setLoaded] = useState(false);
  const [displayName, setDisplayName] = useState("");
  // The name as it was last saved, used for the photo's letters and the top bar
  const [savedName, setSavedName] = useState("");
  const [avatarUrl, setAvatarUrl] = useState<string | null>(null);
  const [headline, setHeadline] = useState("");
  const [bio, setBio] = useState("");
  const [interestsText, setInterestsText] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);

  const loggedIn = user !== null;

  // Fill the form with what's already saved
  useEffect(() => {
    if (!loggedIn) {
      return;
    }
    let cancelled = false;
    api<Profile>("/people/me")
      .then((profile) => {
        if (cancelled) return;
        setDisplayName(profile.display_name);
        setSavedName(profile.display_name);
        setAvatarUrl(profile.avatar_url);
        setHeadline(profile.headline);
        setBio(profile.bio);
        setInterestsText(profile.interests.join(", "));
        setLoaded(true);
      })
      .catch(() => {
        if (!cancelled) setError("Couldn't load your profile. Refresh the page.");
      });
    return () => {
      cancelled = true;
    };
  }, [loggedIn]);

  async function handleSubmit(event: SyntheticEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) {
      return;
    }

    const interests = splitInterests(interestsText);
    if (interests.length > MAX_INTERESTS) {
      setError(`Keep it to ${MAX_INTERESTS} interests or fewer.`);
      return;
    }
    if (interests.some((interest) => interest.length > 30)) {
      setError("Keep each interest to 30 characters or fewer.");
      return;
    }

    const update: ProfileUpdate = {
      display_name: displayName.trim(),
      headline: headline.trim(),
      bio: bio.trim(),
      interests,
    };

    setBusy(true);
    setError(null);
    setSaved(false);
    try {
      const profile = await api<Profile>("/people/me", { method: "PUT", body: update });
      setInterestsText(profile.interests.join(", "));
      setSavedName(profile.display_name);
      setSaved(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong. Try again.");
    } finally {
      setBusy(false);
    }
  }

  if (user === null) {
    return null;
  }

  // The top bar shows your newest photo and name straight away
  const shownUser = loaded ? { ...user, display_name: savedName, avatar_url: avatarUrl } : user;

  return (
    <>
      <AppHeader user={shownUser} />

      <main className="mx-auto w-full max-w-2xl flex-1 px-5 pb-28 pt-10 sm:px-8 sm:pb-20 sm:pt-14">
        <h1 className={`${HEADLINE} text-4xl sm:text-5xl`}>Your profile</h1>
        <p className="mt-4 text-[15px] text-graphite">
          This is what people see when they find you.{" "}
          <Link href={`/person?u=${user.username}`} className="font-semibold text-link underline underline-offset-4">
            See how it looks
          </Link>
        </p>

        {loaded && (
          <>
            <section aria-labelledby="photo-title" className="mt-12 border-t border-rule pt-8">
              <h2 id="photo-title" className="mb-5 text-sm font-semibold text-ink">
                Photo
              </h2>
              <AvatarPicker
                name={savedName || user.username}
                username={user.username}
                avatarUrl={avatarUrl}
                onChange={setAvatarUrl}
              />
            </section>

            <FieldSection initialField={user.field} initialOther={user.field_other} />

            <form
              onSubmit={handleSubmit}
              onChange={() => {
                setError(null);
                setSaved(false);
              }}
              noValidate
              className="mt-10 flex flex-col gap-7 border-t border-rule pt-8"
            >
              <div className="flex flex-col gap-2">
                <label htmlFor="display-name" className={LABEL}>
                  Name
                </label>
                <input
                  id="display-name"
                  dir="auto"
                  type="text"
                  autoComplete="name"
                  maxLength={60}
                  placeholder="Maya Chen"
                  value={displayName}
                  onChange={(event) => setDisplayName(event.target.value)}
                  className={`h-12 ${INPUT}`}
                />
              </div>

              <div className="flex flex-col gap-2">
                <label htmlFor="headline" className={LABEL}>
                  Headline
                </label>
                <input
                  id="headline"
                  dir="auto"
                  type="text"
                  maxLength={120}
                  placeholder="Medical student who loves anatomy"
                  value={headline}
                  onChange={(event) => setHeadline(event.target.value)}
                  className={`h-12 ${INPUT}`}
                />
                <p className="text-sm text-graphite">One line about you. It shows next to your name.</p>
              </div>

              <div className="flex flex-col gap-2">
                <label htmlFor="bio" className={LABEL}>
                  About
                </label>
                <textarea
                  id="bio"
                  dir="auto"
                  rows={4}
                  maxLength={500}
                  placeholder="What you study or work on, and what you like to compete in."
                  value={bio}
                  onChange={(event) => setBio(event.target.value)}
                  className={`resize-y py-3 ${INPUT}`}
                />
              </div>

              <div className="flex flex-col gap-2">
                <label htmlFor="interests" className={LABEL}>
                  Interests
                </label>
                <input
                  id="interests"
                  dir="auto"
                  type="text"
                  placeholder="Biology, Chess, Python"
                  value={interestsText}
                  onChange={(event) => setInterestsText(event.target.value)}
                  className={`h-12 ${INPUT}`}
                />
                <p className="text-sm text-graphite">Separate them with commas. Up to {MAX_INTERESTS}.</p>
              </div>

              {error && (
                <p role="alert" className={ALERT}>
                  {error}
                </p>
              )}
              {saved && (
                <p role="status" className="text-[15px] font-medium text-good">
                  Profile saved
                </p>
              )}

              <button type="submit" aria-busy={busy} className={`w-full sm:w-auto sm:self-start ${BIG_PRIMARY_BUTTON}`}>
                {busy ? "Saving…" : "Save profile"}
              </button>
            </form>
          </>
        )}

        {!loaded && error && (
          <p role="alert" className={`mt-8 ${ALERT}`}>
            {error}
          </p>
        )}
        {!loaded && !error && <p className="mt-10 text-sm text-graphite">Loading your profile…</p>}
      </main>
    </>
  );
}
