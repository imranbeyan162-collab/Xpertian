// web/components/person-row.tsx
"use client";

import Link from "next/link";
import { useState } from "react";

import { api, ApiError, type Profile } from "../lib/api";
import { nameOf } from "../lib/format";
import { SMALL_BUTTON, SMALL_PRIMARY_BUTTON } from "../lib/styles";
import { Avatar } from "./avatar";

type Action = "connect" | "accept" | "remove";

// The right buttons for how this person relates to you
export function ConnectButtons({
  person,
  onChanged,
}: {
  person: Profile;
  onChanged: (updated: Profile) => void;
}) {
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  async function run(action: Action) {
    if (busy) {
      return;
    }
    setBusy(true);
    setProblem(null);
    try {
      onChanged(await api<Profile>(`/people/u/${person.username}/${action}`, { method: "POST" }));
    } catch (err) {
      setProblem(err instanceof ApiError ? err.message : "Something went wrong. Try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col items-end gap-2">
      <div className="flex flex-wrap items-center justify-end gap-2" aria-busy={busy}>
        {person.relation === "self" && (
          <Link href="/profile" className={SMALL_BUTTON}>
            Edit profile
          </Link>
        )}
        {person.relation === "none" && (
          <button type="button" onClick={() => run("connect")} className={SMALL_PRIMARY_BUTTON}>
            Connect
          </button>
        )}
        {person.relation === "request_sent" && (
          <>
            <span className="text-sm text-graphite">Request sent</span>
            <button type="button" onClick={() => run("remove")} className={SMALL_BUTTON}>
              Cancel
            </button>
          </>
        )}
        {person.relation === "request_received" && (
          <>
            <button type="button" onClick={() => run("accept")} className={SMALL_PRIMARY_BUTTON}>
              Accept
            </button>
            <button type="button" onClick={() => run("remove")} className={SMALL_BUTTON}>
              Decline
            </button>
          </>
        )}
        {person.relation === "connected" && (
          <>
            <span className="text-sm text-graphite">Connected</span>
            <button type="button" onClick={() => run("remove")} className={SMALL_BUTTON}>
              Disconnect
            </button>
          </>
        )}
      </div>
      {problem && (
        <p role="alert" className="text-sm text-alert">
          {problem}
        </p>
      )}
    </div>
  );
}

// One person in a list: who they are, and what you can do
export function PersonRow({ person, onChanged }: { person: Profile; onChanged: (updated: Profile) => void }) {
  return (
    <li className="flex flex-wrap items-center gap-x-4 gap-y-3 border-b border-rule py-4">
      <Link
        href={`/person?u=${person.username}`}
        className="group flex min-w-0 flex-1 items-center gap-4 rounded-lg outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-2"
      >
        <Avatar
          name={nameOf(person)}
          username={person.username}
          avatarUrl={person.avatar_url}
          size="md"
          online={person.online}
        />
        <span className="min-w-0">
          <span dir="auto" className="block w-fit max-w-full truncate text-[15px] font-semibold text-ink group-hover:underline">
            {nameOf(person)}
          </span>
          <span dir="auto" className="block w-fit max-w-full truncate text-sm text-graphite">
            {person.headline || `@${person.username}`}
          </span>
          {person.shared_interests.length > 0 && (
            <span className="block truncate text-sm text-graphite">
              Also into <bdi>{person.shared_interests.join(", ")}</bdi>
            </span>
          )}
        </span>
      </Link>
      <div className="ml-auto">
        <ConnectButtons person={person} onChanged={onChanged} />
      </div>
    </li>
  );
}
