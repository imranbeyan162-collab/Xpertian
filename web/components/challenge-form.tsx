// web/components/challenge-form.tsx
"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useRef, useState, type ChangeEvent, type DragEvent, type SyntheticEvent } from "react";

import {
  api,
  ApiError,
  type BankChallengeRequest,
  type ChallengeRequest,
  type ChallengeSummary,
  type Difficulty,
  type PhotoChallengeRequest,
} from "../lib/api";
import { BRAND } from "../lib/brand";
import { fieldName, isOpenField } from "../lib/fields";
import { ALERT, BIG_PRIMARY_BUTTON, HEADLINE, LABEL, TEXT_BUTTON } from "../lib/styles";
import { useCurrentUser } from "../lib/use-current-user";
import { Icon } from "./icons";
import { Logo } from "./logo";

type Mode = "bank" | "topic" | "photo";

const MODES: { value: Mode; label: string }[] = [
  { value: "bank", label: "Mathematics" },
  { value: "topic", label: "Own topic" },
  { value: "photo", label: "Photo" },
];

// The words on the button, before and while it works
const BUTTON_WORDS: Record<Mode, { ready: string; busy: string }> = {
  bank: { ready: "Create challenge", busy: "Opening the room…" },
  topic: { ready: "Generate challenge", busy: "Writing your questions…" },
  photo: { ready: "Create from photos", busy: "Reading your photos…" },
};

type Choice<T> = { value: T; label: string };

const QUESTION_COUNTS: Choice<number>[] = [5, 10, 15, 20].map((count) => ({ value: count, label: String(count) }));

const DIFFICULTIES: Choice<Difficulty>[] = [
  { value: "easy", label: "Easy" },
  { value: "medium", label: "Medium" },
  { value: "hard", label: "Hard" },
];

// 0 means "the level of the players in the room"
const LEVELS: Choice<number>[] = [
  { value: 0, label: "Our level" },
  ...Array.from({ length: 10 }, (_, index) => ({ value: index + 1, label: String(index + 1) })),
];

const TIMERS: Choice<number>[] = [
  { value: 60, label: "1 min" },
  { value: 120, label: "2 min" },
  { value: 300, label: "5 min" },
  { value: 600, label: "10 min" },
  { value: 900, label: "15 min" },
  { value: 1800, label: "30 min" },
];

// Ideas people can tap to fill in the topic
const EXAMPLES = ["Number theory", "Geometry", "Combinatorics", "Probability", "Inequalities", "Calculus"];

const MAX_PHOTOS = 3;
// Photos are shrunk to this many pixels on their longest side before sending
const MAX_PHOTO_SIDE = 1800;

type ChosenPhoto = {
  key: number;
  file: File;
  // A temporary address the browser gives us to show the small preview
  preview: string;
};

// Shrink a photo and turn it into JPEG text, so it uploads quickly from any phone
async function toJpegText(file: File): Promise<string> {
  const address = URL.createObjectURL(file);
  try {
    const image = new Image();
    image.src = address;
    await image.decode();

    const scale = Math.min(1, MAX_PHOTO_SIDE / Math.max(image.naturalWidth, image.naturalHeight));
    const canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.round(image.naturalWidth * scale));
    canvas.height = Math.max(1, Math.round(image.naturalHeight * scale));

    const context = canvas.getContext("2d");
    if (!context) {
      throw new Error("This browser can't prepare photos.");
    }
    // A white sheet underneath, in case the picture has see-through parts
    context.fillStyle = "#ffffff";
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.drawImage(image, 0, 0, canvas.width, canvas.height);

    const dataUrl = canvas.toDataURL("image/jpeg", 0.85);
    return dataUrl.slice(dataUrl.indexOf(",") + 1);
  } finally {
    URL.revokeObjectURL(address);
  }
}

// A row of buttons where exactly one is picked, like "5  10  15  20"
function ChoiceGroup<T extends string | number>({
  legend,
  name,
  choices,
  value,
  onChange,
  disabled,
}: {
  legend: string;
  name: string;
  choices: Choice<T>[];
  value: T;
  onChange: (value: T) => void;
  disabled: boolean;
}) {
  return (
    <fieldset disabled={disabled} className="min-w-0">
      <legend className={LABEL}>{legend}</legend>
      <div className="mt-3 flex flex-wrap gap-2">
        {choices.map((choice) => (
          <label key={String(choice.value)} className="cursor-pointer">
            <input
              type="radio"
              name={name}
              value={String(choice.value)}
              checked={value === choice.value}
              onChange={() => onChange(choice.value)}
              className="peer sr-only"
            />
            <span className="inline-flex h-10 min-w-12 items-center justify-center rounded-full border border-line px-4 text-sm font-medium text-ink transition-colors hover:border-line-strong peer-checked:border-brand peer-checked:bg-brand peer-checked:text-on-brand peer-focus-visible:ring-2 peer-focus-visible:ring-brand peer-focus-visible:ring-offset-2 peer-disabled:opacity-50">
              {choice.label}
            </span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}

// Which challenges give points
function FieldNote({ field }: { field: string }) {
  return (
    <p className="rounded-xl bg-mist px-4 py-3 text-sm leading-relaxed text-ink">
      {isOpenField(field) ? (
        <>
          Points count in <span className="font-semibold">{fieldName(field)}</span>, for 2 to 10 players close to each other in points.
          Choosing questions below your level makes it just for fun.
        </>
      ) : (
        <>
          Your challenges are just for fun until you{" "}
          <Link href="/" className="font-semibold text-link underline underline-offset-4">
            move to mathematics
          </Link>
          .
        </>
      )}
    </p>
  );
}

export function ChallengeForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [user] = useCurrentUser();
  const nextKey = useRef(0);

  const [mode, setMode] = useState<Mode>(() => (searchParams.get("mode") === "photo" ? "photo" : "bank"));
  const [level, setLevel] = useState(0);
  const [topic, setTopic] = useState("");
  const [questionCount, setQuestionCount] = useState(10);
  const [difficulty, setDifficulty] = useState<Difficulty>("medium");
  const [seconds, setSeconds] = useState(600);
  const [photos, setPhotos] = useState<ChosenPhoto[]>([]);
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  // Only logged-in people can create challenges
  useEffect(() => {
    if (user === null) {
      router.replace("/login");
    }
  }, [user, router]);

  function addFiles(files: File[]) {
    if (busy) {
      return;
    }
    setError(null);

    const pictures = files.filter((file) => file.type.startsWith("image/"));
    if (pictures.length < files.length) {
      setError("Only pictures can be added, like JPG or PNG files.");
    }
    const room = MAX_PHOTOS - photos.length;
    if (pictures.length > room) {
      setError(`You can add up to ${MAX_PHOTOS} photos.`);
    }

    const added = pictures.slice(0, Math.max(0, room)).map((file) => {
      const key = nextKey.current;
      nextKey.current += 1;
      return { key, file, preview: URL.createObjectURL(file) };
    });
    setPhotos((current) => [...current, ...added]);
  }

  function handleDrop(event: DragEvent<HTMLLabelElement>) {
    event.preventDefault();
    setDragging(false);
    addFiles(Array.from(event.dataTransfer.files));
  }

  function removePhoto(key: number) {
    setPhotos((current) => {
      const gone = current.find((photo) => photo.key === key);
      if (gone) {
        URL.revokeObjectURL(gone.preview);
      }
      return current.filter((photo) => photo.key !== key);
    });
    setError(null);
  }

  async function sendTopic() {
    const cleanTopic = topic.trim();
    if (cleanTopic.length < 2) {
      setError("Tell the AI what the challenge is about, in at least 2 characters.");
      return;
    }
    if (cleanTopic.length > 200) {
      setError("Keep the topic to 200 characters or fewer.");
      return;
    }
    const request: ChallengeRequest = {
      topic: cleanTopic,
      question_count: questionCount,
      difficulty,
      duration_seconds: seconds,
    };
    await send("/challenges/generate", request);
  }

  async function sendPhotos() {
    if (photos.length === 0) {
      setError("Add at least one photo of the paper.");
      return;
    }
    setBusy(true);
    setError(null);

    let prepared: string[];
    try {
      prepared = await Promise.all(photos.map((photo) => toJpegText(photo.file)));
    } catch {
      setError("One of those photos couldn't be opened. Use a JPG or PNG picture.");
      setBusy(false);
      return;
    }
    const request: PhotoChallengeRequest = { photos: prepared, duration_seconds: seconds };
    await send("/challenges/from-photos", request);
  }

  async function send(path: string, request: BankChallengeRequest | ChallengeRequest | PhotoChallengeRequest) {
    setBusy(true);
    setError(null);
    try {
      const made = await api<ChallengeSummary>(path, { method: "POST", body: request });
      // Straight to the waiting room, to invite people and start
      router.push(`/play?code=${made.join_code}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong. Try again.");
      setBusy(false);
    }
  }

  function handleSubmit(event: SyntheticEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) {
      return;
    }
    if (mode === "bank") {
      void send("/challenges/from-bank", { question_count: questionCount, duration_seconds: seconds, level });
    } else if (mode === "topic") {
      void sendTopic();
    } else {
      void sendPhotos();
    }
  }

  function switchMode(next: Mode) {
    if (!busy) {
      setMode(next);
      setError(null);
    }
  }

  // Show nothing until we know the person is logged in
  if (user === "loading" || user === null) {
    return null;
  }

  const timerChoices = (
    <ChoiceGroup legend="Time" name="timer" choices={TIMERS} value={seconds} onChange={setSeconds} disabled={busy} />
  );

  return (
    <>
      <header className="safe-top">
        <div className="mx-auto flex h-16 w-full max-w-2xl items-center justify-between px-5 sm:px-8">
          <Link
            href="/"
            aria-label={`${BRAND.name} home`}
            className="rounded outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-4"
          >
            <Logo />
          </Link>
          <Link href="/" className={TEXT_BUTTON}>
            Cancel
          </Link>
        </div>
      </header>

      <main className="mx-auto w-full max-w-2xl flex-1 px-5 pb-20 pt-8 sm:px-8">
        <h1 className={`${HEADLINE} text-4xl sm:text-5xl`}>New challenge</h1>
        <p className="mt-4 max-w-lg text-[15px] leading-relaxed text-graphite">
          The questions and answers stay hidden from everyone, you included, so you can play too.
        </p>

        <div className="mt-10 inline-flex rounded-full border border-line bg-panel p-1">
          {MODES.map((choice) => (
            <button
              key={choice.value}
              type="button"
              aria-pressed={mode === choice.value}
              onClick={() => switchMode(choice.value)}
              className={`h-10 rounded-full px-3 text-sm sm:px-5 font-semibold outline-none transition-colors focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-2 ${
                mode === choice.value ? "bg-brand text-on-brand" : "text-graphite hover:text-ink"
              }`}
            >
              {choice.label}
            </button>
          ))}
        </div>

        <form onSubmit={handleSubmit} noValidate className="mt-10 flex flex-col gap-10">
          {mode === "bank" && (
            <>
              <FieldNote field={user.field} />
              <ChoiceGroup
                legend="Questions"
                name="count"
                choices={QUESTION_COUNTS}
                value={questionCount}
                onChange={setQuestionCount}
                disabled={busy}
              />
              <div>
                <ChoiceGroup legend="Level" name="level" choices={LEVELS} value={level} onChange={setLevel} disabled={busy} />
                <p className="mt-3 text-sm text-graphite">
                  &ldquo;Our level&rdquo; fits the points of everyone in the room. 1 is the easiest, 10 is very hard.
                </p>
              </div>
              {timerChoices}
            </>
          )}

          {mode === "topic" && (
            <>
              <div className="flex flex-col gap-3">
                <div className="flex items-baseline justify-between gap-3">
                  <label htmlFor="topic" className={LABEL}>
                    What&apos;s it about?
                  </label>
                  <span className="text-xs tabular-nums text-graphite">{topic.length}/200</span>
                </div>
                <textarea
                  id="topic"
                  dir="auto"
                  rows={2}
                  maxLength={200}
                  placeholder="Modular arithmetic for beginners"
                  value={topic}
                  onChange={(event) => {
                    setTopic(event.target.value);
                    setError(null);
                  }}
                  disabled={busy}
                  aria-describedby="topic-hint"
                  className="w-full resize-none border-0 border-b-2 border-line bg-transparent px-0 pb-3 pt-1 text-2xl font-medium text-ink outline-none transition-colors placeholder:text-faint hover:border-line-strong focus:border-brand disabled:opacity-60 sm:text-3xl"
                />
                <p id="topic-hint" className="text-sm text-graphite">
                  A few words are enough. The questions will be in English.
                </p>
                <div className="flex flex-wrap gap-2">
                  {EXAMPLES.map((example) => (
                    <button
                      key={example}
                      type="button"
                      disabled={busy}
                      onClick={() => {
                        setTopic(example);
                        setError(null);
                      }}
                      className="rounded-full bg-mist px-3.5 py-1.5 text-sm text-ink outline-none transition-colors hover:bg-line focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-2 disabled:opacity-50"
                    >
                      {example}
                    </button>
                  ))}
                </div>
              </div>

              <p className="rounded-xl bg-mist px-4 py-3 text-sm leading-relaxed text-ink">
                The AI writes these questions. They&apos;re just for fun: points only come from our own mathematics questions.
              </p>

              <ChoiceGroup
                legend="Questions"
                name="count"
                choices={QUESTION_COUNTS}
                value={questionCount}
                onChange={setQuestionCount}
                disabled={busy}
              />
              <ChoiceGroup
                legend="Difficulty"
                name="difficulty"
                choices={DIFFICULTIES}
                value={difficulty}
                onChange={setDifficulty}
                disabled={busy}
              />
              {timerChoices}
            </>
          )}

          {mode === "photo" && (
            <>
              <div className="flex flex-col gap-3">
                <p className={LABEL}>Photos of the test or worksheet</p>
                <p className="-mt-1 text-sm leading-relaxed text-graphite">
                  The AI reads the questions and works out the answers. Use a sharp, well-lit photo.
                </p>
                <p className="rounded-xl bg-mist px-4 py-3 text-sm leading-relaxed text-ink">
                  Photo challenges are just for fun and give no points, because whoever took the photo may already
                  know the answers.
                </p>

                {photos.length > 0 && (
                  <ul className="mt-1 grid grid-cols-3 gap-3">
                    {photos.map((photo, index) => (
                      <li key={photo.key} className="relative">
                        {/* A plain img is right here: this is a temporary preview of a file on this device */}
                        {/* eslint-disable-next-line @next/next/no-img-element */}
                        <img
                          src={photo.preview}
                          alt={`Photo ${index + 1}`}
                          className="aspect-square w-full rounded-2xl border border-line object-cover"
                        />
                        <button
                          type="button"
                          onClick={() => removePhoto(photo.key)}
                          disabled={busy}
                          aria-label={`Remove photo ${index + 1}`}
                          className="absolute right-2 top-2 flex h-8 w-8 items-center justify-center rounded-full bg-ink text-paper outline-none transition-colors hover:bg-graphite focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-2 disabled:opacity-50"
                        >
                          <Icon name="x" className="h-4 w-4" />
                        </button>
                      </li>
                    ))}
                  </ul>
                )}

                {photos.length < MAX_PHOTOS && (
                  <label
                    onDragOver={(event) => {
                      event.preventDefault();
                      setDragging(true);
                    }}
                    onDragLeave={() => setDragging(false)}
                    onDrop={handleDrop}
                    className={`mt-1 flex cursor-pointer flex-col items-center justify-center gap-2 rounded-2xl border-2 border-dashed px-6 py-12 text-center transition-colors focus-within:border-brand ${
                      dragging ? "border-brand bg-mist" : "border-line hover:border-line-strong"
                    } ${busy ? "pointer-events-none opacity-50" : ""}`}
                  >
                    <Icon name="camera" className="h-7 w-7 text-ink" />
                    <span className="text-[15px] font-semibold text-ink">
                      {photos.length === 0 ? "Choose photos" : "Add another photo"}
                    </span>
                    <span className="text-sm text-graphite">Or drag them here. Up to {MAX_PHOTOS} photos.</span>
                    <input
                      id="photos"
                      type="file"
                      accept="image/*"
                      multiple
                      onChange={(event: ChangeEvent<HTMLInputElement>) => {
                        const files = Array.from(event.target.files ?? []);
                        // Clear the picker, so choosing the same file again still counts
                        event.target.value = "";
                        addFiles(files);
                      }}
                      disabled={busy}
                      className="sr-only"
                    />
                  </label>
                )}
              </div>

              {timerChoices}
            </>
          )}

          {error && (
            <p role="alert" className={ALERT}>
              {error}
            </p>
          )}

          <div className="flex flex-col gap-4">
            {busy && mode !== "bank" && (
              <div role="status" className="flex flex-col gap-3">
                <p className="text-[15px] text-ink">
                  {mode === "topic"
                    ? "The AI is writing your questions and double-checking the answers. This can take up to a minute."
                    : "The AI is reading your photos and working out the answers. This can take up to a minute."}
                </p>
                <div className="h-1 overflow-hidden rounded-full bg-line">
                  <div className="h-full w-1/3 animate-working rounded-full bg-brand" />
                </div>
              </div>
            )}

            <button type="submit" aria-busy={busy} className={`w-full ${BIG_PRIMARY_BUTTON}`}>
              {busy ? BUTTON_WORDS[mode].busy : BUTTON_WORDS[mode].ready}
            </button>
            <p className="text-center text-sm text-graphite">Nobody sees the answers until the challenge ends.</p>
          </div>
        </form>
      </main>
    </>
  );
}
