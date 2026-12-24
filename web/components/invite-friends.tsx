// web/components/invite-friends.tsx
"use client";

import { useEffect, useRef, useState } from "react";

import { api, ApiError, type InviteLink } from "../lib/api";
import { BRAND } from "../lib/brand";
import { ALERT, INPUT, PRIMARY_BUTTON, SECONDARY_BUTTON, TEXT_BUTTON } from "../lib/styles";

// Your personal link. Whoever signs up with it is connected to you.
export function InviteFriends() {
  const [link, setLink] = useState<InviteLink | null>(null);
  const [note, setNote] = useState("");
  const [problem, setProblem] = useState<string | null>(null);
  // Making a new link stops the old one, so we ask first
  const [asking, setAsking] = useState(false);
  const [busy, setBusy] = useState(false);
  const field = useRef<HTMLInputElement>(null);

  useEffect(() => {
    let cancelled = false;
    api<InviteLink>("/invite-links/mine")
      .then((mine) => {
        if (!cancelled) setLink(mine);
      })
      .catch(() => {
        if (!cancelled) setProblem("Couldn't load your invite link. Refresh the page.");
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const address = link ? `${window.location.origin}/signup?invite=${link.code}` : "";
  const canShare = link !== null && typeof navigator.share === "function";

  async function copy() {
    try {
      await navigator.clipboard.writeText(address);
      setNote("Copied. Send it to a friend.");
    } catch {
      // Some browsers don't let us copy, so select it for them
      field.current?.select();
      setNote("Now copy the selected link.");
    }
  }

  async function share() {
    try {
      await navigator.share({ title: BRAND.name, text: `Play maths against me on ${BRAND.name}`, url: address });
    } catch {
      // They closed the share window, which is fine
    }
  }

  async function renew() {
    if (busy) return;
    setBusy(true);
    setProblem(null);
    try {
      setLink(await api<InviteLink>("/invite-links/mine/renew", { method: "POST" }));
      setNote("This is your new link. The old one stopped working.");
      setAsking(false);
    } catch (err) {
      setProblem(err instanceof ApiError ? err.message : "Something went wrong. Try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section id="invite" aria-labelledby="invite-title" className="mt-10 scroll-mt-24 rounded-2xl border border-line p-5 sm:p-6">
      <h2 id="invite-title" className="text-lg font-semibold text-ink">
        Invite friends
      </h2>
      <p className="mt-1 text-[15px] leading-relaxed text-graphite">
        Whoever signs up with your link is connected to you, so you can challenge each other right away.
      </p>

      <div className="mt-5 flex flex-col gap-3 sm:flex-row">
        <input
          ref={field}
          type="text"
          readOnly
          aria-label="Your invite link"
          aria-busy={link === null}
          value={address}
          placeholder="Loading your link…"
          onFocus={(event) => event.target.select()}
          className={`h-11 min-w-0 sm:flex-1 ${INPUT}`}
        />
        <div className="flex gap-2">
          <button type="button" onClick={copy} disabled={link === null} className={`${PRIMARY_BUTTON} flex-1 sm:flex-none`}>
            Copy link
          </button>
          {canShare && (
            <button type="button" onClick={share} className={`${SECONDARY_BUTTON} flex-1 sm:flex-none`}>
              Share
            </button>
          )}
        </div>
      </div>

      <p role="status" className="mt-3 min-h-5 text-sm text-graphite">
        {note || (link && link.joined > 0 && `${link.joined} ${link.joined === 1 ? "person" : "people"} joined with your link.`)}
      </p>
      {problem && (
        <p role="alert" className={`mt-3 ${ALERT}`}>
          {problem}
        </p>
      )}

      {asking ? (
        <div className="mt-2 flex flex-wrap items-center gap-2 text-sm text-ink">
          <span className="mr-1">The old link will stop working.</span>
          <button type="button" onClick={renew} aria-busy={busy} className={SECONDARY_BUTTON}>
            Make a new link
          </button>
          <button type="button" onClick={() => setAsking(false)} className={TEXT_BUTTON}>
            Keep this one
          </button>
        </div>
      ) : (
        link && (
          <button type="button" onClick={() => setAsking(true)} className={`-ml-3 ${TEXT_BUTTON}`}>
            Link in the wrong hands? Make a new one
          </button>
        )
      )}
    </section>
  );
}
