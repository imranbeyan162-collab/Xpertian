// web/components/voice.tsx
"use client";

import type { Room } from "livekit-client";
import { useEffect, useRef, useState } from "react";

import { api, ApiError, type Player, type VoicePass } from "../lib/api";
import { nameOf } from "../lib/format";
import { ALERT, DANGER_SMALL_BUTTON, SMALL_BUTTON, SMALL_PRIMARY_BUTTON } from "../lib/styles";
import { Avatar } from "./avatar";
import { Icon } from "./icons";

type Speaker = {
  // The person's username: the voice room knows people by it
  id: string;
  name: string;
  me: boolean;
  speaking: boolean;
  muted: boolean;
};

type VoiceProps = {
  code: string;
  // The people in the room, so speakers can be shown with their photos
  people: Player[];
  // A line under the title that fits the moment, like "Talk while everyone joins."
  hint?: string;
  // Space around the panel, which depends on where it sits on the page
  className?: string;
};

// A voice call for the people in one room. Nobody is in the call until they press Join.
export function Voice({ code, people, hint = "Talk with the other players.", className = "mt-14" }: VoiceProps) {
  const roomRef = useRef<Room | null>(null);
  // Other people's sound is played through hidden audio players kept in here
  const audioHolder = useRef<HTMLDivElement | null>(null);
  const alive = useRef(true);

  const [state, setState] = useState<"off" | "joining" | "on">("off");
  const [speakers, setSpeakers] = useState<Speaker[]>([]);
  const [muted, setMuted] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  // Hang up when this part of the page goes away, for example when the questions start
  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
      roomRef.current?.disconnect();
      roomRef.current = null;
    };
  }, []);

  async function join() {
    if (state !== "off") {
      return;
    }
    setState("joining");
    setProblem(null);

    try {
      const pass = await api<VoicePass>(`/play/${code}/voice`);
      // The voice library is only downloaded when someone actually joins a call
      const { Room, RoomEvent, Track } = await import("livekit-client");
      const room = new Room();
      roomRef.current = room;

      const refresh = () => {
        if (!alive.current) return;
        const everyone = [room.localParticipant, ...room.remoteParticipants.values()];
        setSpeakers(
          everyone.map((participant) => ({
            id: participant.identity,
            name: participant.name || "Player",
            me: participant === room.localParticipant,
            speaking: participant.isSpeaking,
            muted: !participant.isMicrophoneEnabled,
          })),
        );
      };

      room
        .on(RoomEvent.TrackSubscribed, (track) => {
          if (track.kind === Track.Kind.Audio) {
            audioHolder.current?.appendChild(track.attach());
          }
        })
        .on(RoomEvent.TrackUnsubscribed, (track) => {
          track.detach().forEach((element) => element.remove());
        })
        .on(RoomEvent.ParticipantConnected, refresh)
        .on(RoomEvent.ParticipantDisconnected, refresh)
        .on(RoomEvent.ActiveSpeakersChanged, refresh)
        .on(RoomEvent.TrackMuted, refresh)
        .on(RoomEvent.TrackUnmuted, refresh)
        .on(RoomEvent.TrackPublished, refresh)
        .on(RoomEvent.TrackUnpublished, refresh)
        .on(RoomEvent.LocalTrackPublished, refresh)
        .on(RoomEvent.Disconnected, () => {
          roomRef.current = null;
          if (!alive.current) return;
          setState("off");
          setSpeakers([]);
        });

      await room.connect(pass.url, pass.token);
      if (!alive.current) {
        // The page moved on while we were connecting
        room.disconnect();
        return;
      }
      setState("on");

      try {
        await room.localParticipant.setMicrophoneEnabled(true);
        setMuted(false);
      } catch {
        setMuted(true);
        setProblem("Your microphone is blocked. Allow it in your browser to talk. You can still listen.");
      }
      refresh();
    } catch (err) {
      roomRef.current?.disconnect();
      roomRef.current = null;
      if (!alive.current) return;
      setState("off");
      setProblem(
        err instanceof ApiError ? err.message : "Couldn't join voice. Check your connection and try again.",
      );
    }
  }

  async function toggleMute() {
    const room = roomRef.current;
    if (!room) {
      return;
    }
    try {
      // If you're muted, this turns the microphone on. If not, it turns it off.
      const nowMuted = !muted;
      await room.localParticipant.setMicrophoneEnabled(!nowMuted);
      setMuted(nowMuted);
      // Show the change on your own tile straight away
      setSpeakers((current) =>
        current.map((speaker) =>
          speaker.me ? { ...speaker, muted: nowMuted, speaking: nowMuted ? false : speaker.speaking } : speaker,
        ),
      );
      setProblem(null);
    } catch {
      setProblem("Your microphone is blocked. Allow it in your browser to talk.");
    }
  }

  function leave() {
    roomRef.current?.disconnect();
    roomRef.current = null;
    setState("off");
    setSpeakers([]);
    setProblem(null);
  }

  return (
    <section aria-labelledby={`voice-title-${code}`} className={`rounded-2xl border border-line p-4 sm:p-5 ${className}`}>
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex min-w-0 items-center gap-3">
          <span
            aria-hidden="true"
            className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full transition-colors ${
              state === "on" ? "bg-ink text-paper" : "bg-mist text-ink"
            }`}
          >
            <Icon name="mic" className="h-[18px] w-[18px]" />
          </span>
          <div className="min-w-0">
            <h2 id={`voice-title-${code}`} className="text-base font-semibold text-ink">
              Voice chat
            </h2>
            <p className="text-sm text-graphite">
              {state === "on" ? "You're in the call." : hint}
            </p>
          </div>
        </div>

        {state === "off" && (
          <button type="button" onClick={join} className={SMALL_PRIMARY_BUTTON}>
            <Icon name="mic" className="h-4 w-4" />
            Join voice
          </button>
        )}
        {state === "joining" && (
          <p role="status" className="text-sm text-graphite">
            Joining…
          </p>
        )}
        {state === "on" && (
          <div className="flex gap-2">
            <button type="button" onClick={toggleMute} aria-pressed={muted} className={SMALL_BUTTON}>
              <Icon name={muted ? "micOff" : "mic"} className="h-4 w-4" />
              {muted ? "Unmute" : "Mute"}
            </button>
            <button type="button" onClick={leave} className={DANGER_SMALL_BUTTON}>
              Leave voice
            </button>
          </div>
        )}
      </div>

      {state === "on" && speakers.length > 0 && (
        <ul className="mt-5 flex flex-wrap gap-x-6 gap-y-5 border-t border-rule pt-5">
          {speakers.map((speaker) => {
            const person = people.find((player) => player.username === speaker.id);
            const shownName = person ? nameOf(person) : speaker.name;
            return (
              <li key={speaker.id} className="flex w-20 flex-col items-center text-center">
                <span className="relative">
                  <Avatar
                    name={shownName}
                    username={speaker.id}
                    avatarUrl={person?.avatar_url ?? null}
                    size="lg"
                    className={`rounded-full transition-shadow ${
                      speaker.speaking ? "ring-2 ring-online ring-offset-2 ring-offset-paper" : ""
                    }`}
                  />
                  {speaker.muted && (
                    <span className="absolute -bottom-1 -right-1 flex h-6 w-6 items-center justify-center rounded-full bg-ink text-paper ring-2 ring-paper">
                      <Icon name="micOff" className="h-3.5 w-3.5" />
                    </span>
                  )}
                </span>
                <span className="mt-2 flex w-full min-w-0 justify-center text-sm text-ink">
                  <span dir="auto" className="min-w-0 truncate">
                    {shownName}
                  </span>
                  {speaker.me && <span className="ms-1 shrink-0 text-graphite">(you)</span>}
                </span>
                <span className={`text-xs ${speaker.speaking ? "font-medium text-good" : "text-graphite"}`}>
                  {speaker.muted ? "Muted" : speaker.speaking ? "Speaking" : "Listening"}
                </span>
              </li>
            );
          })}
        </ul>
      )}

      {problem && (
        <p role="alert" className={`mt-4 ${ALERT}`}>
          {problem}
        </p>
      )}

      <div ref={audioHolder} className="hidden" />
    </section>
  );
}
