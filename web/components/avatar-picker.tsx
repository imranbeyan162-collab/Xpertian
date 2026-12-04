// web/components/avatar-picker.tsx
"use client";

import { useState, type ChangeEvent } from "react";

import { api, ApiError, type Profile } from "../lib/api";
import { ALERT, SMALL_BUTTON } from "../lib/styles";
import { Avatar } from "./avatar";
import { Icon } from "./icons";

// Photos become small squares of this many pixels before they are sent
const PHOTO_SIDE = 256;
// Bigger files are refused before we even try to open them
const MAX_FILE_BYTES = 15 * 1024 * 1024;

// Cut the middle square out of a picture, shrink it, and turn it into JPEG text
async function toSquareJpegText(file: File): Promise<string> {
  const address = URL.createObjectURL(file);
  try {
    const image = new Image();
    image.src = address;
    await image.decode();

    const side = Math.min(image.naturalWidth, image.naturalHeight);
    const left = (image.naturalWidth - side) / 2;
    const top = (image.naturalHeight - side) / 2;

    const canvas = document.createElement("canvas");
    canvas.width = PHOTO_SIDE;
    canvas.height = PHOTO_SIDE;
    const context = canvas.getContext("2d");
    if (!context) {
      throw new Error("This browser can't prepare photos.");
    }
    // A white sheet underneath, in case the picture has see-through parts
    context.fillStyle = "#ffffff";
    context.fillRect(0, 0, PHOTO_SIDE, PHOTO_SIDE);
    context.imageSmoothingQuality = "high";
    context.drawImage(image, left, top, side, side, 0, 0, PHOTO_SIDE, PHOTO_SIDE);

    const dataUrl = canvas.toDataURL("image/jpeg", 0.88);
    return dataUrl.slice(dataUrl.indexOf(",") + 1);
  } finally {
    URL.revokeObjectURL(address);
  }
}

type AvatarPickerProps = {
  name: string;
  username: string;
  avatarUrl: string | null;
  // Called with the new photo address after an upload, or null after removing it
  onChange: (avatarUrl: string | null) => void;
};

// Shows your photo with buttons to upload a new one or remove it
export function AvatarPicker({ name, username, avatarUrl, onChange }: AvatarPickerProps) {
  const [busy, setBusy] = useState<"uploading" | "removing" | null>(null);
  const [problem, setProblem] = useState<string | null>(null);

  async function handleFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    // Clear the picker, so choosing the same file again still counts
    event.target.value = "";
    if (!file || busy) {
      return;
    }
    setProblem(null);
    if (!file.type.startsWith("image/")) {
      setProblem("Choose a picture, like a JPG or PNG file.");
      return;
    }
    if (file.size > MAX_FILE_BYTES) {
      setProblem("That picture is too big. Choose one under 15 MB.");
      return;
    }

    setBusy("uploading");
    try {
      let photo: string;
      try {
        photo = await toSquareJpegText(file);
      } catch {
        setProblem("That picture couldn't be opened. Try a JPG or PNG.");
        return;
      }
      const profile = await api<Profile>("/people/me/avatar", { method: "PUT", body: { photo } });
      onChange(profile.avatar_url);
    } catch (err) {
      setProblem(err instanceof ApiError ? err.message : "Couldn't upload your photo. Try again.");
    } finally {
      setBusy(null);
    }
  }

  async function handleRemove() {
    if (busy) {
      return;
    }
    setBusy("removing");
    setProblem(null);
    try {
      const profile = await api<Profile>("/people/me/avatar", { method: "DELETE" });
      onChange(profile.avatar_url);
    } catch (err) {
      setProblem(err instanceof ApiError ? err.message : "Couldn't remove your photo. Try again.");
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-wrap items-center gap-5">
        <div className="relative">
          <Avatar name={name} username={username} avatarUrl={avatarUrl} size="xl" />
          {busy && (
            <span className="absolute inset-0 flex items-center justify-center rounded-full bg-paper/70">
              <span className="h-6 w-6 animate-spin rounded-full border-2 border-rule border-t-ink" />
            </span>
          )}
        </div>

        <div className="flex flex-col gap-2">
          <div className="flex flex-wrap gap-2" aria-busy={busy !== null}>
            <label
              className={`cursor-pointer focus-within:ring-2 focus-within:ring-brand focus-within:ring-offset-2 ${SMALL_BUTTON} ${
                busy ? "pointer-events-none opacity-60" : ""
              }`}
            >
              <Icon name="camera" className="h-4 w-4" />
              {busy === "uploading" ? "Uploading…" : avatarUrl ? "Change photo" : "Upload photo"}
              <input
                id="avatar-file"
                type="file"
                accept="image/*"
                onChange={handleFile}
                disabled={busy !== null}
                className="sr-only"
              />
            </label>
            {avatarUrl && (
              <button type="button" onClick={handleRemove} disabled={busy !== null} className={SMALL_BUTTON}>
                <Icon name="trash" className="h-4 w-4" />
                {busy === "removing" ? "Removing…" : "Remove"}
              </button>
            )}
          </div>
          <p className="text-xs text-graphite">A clear photo of your face helps people recognise you.</p>
        </div>
      </div>

      {problem && (
        <p role="alert" className={ALERT}>
          {problem}
        </p>
      )}
    </div>
  );
}
