// web/components/avatar.tsx
"use client";

import { useState } from "react";

import { photoAddress } from "../lib/api";

const SIZES = {
  xs: "h-6 w-6 text-[10px]",
  sm: "h-8 w-8 text-xs",
  md: "h-10 w-10 text-sm",
  lg: "h-14 w-14 text-lg",
  xl: "h-24 w-24 text-3xl",
} as const;

const DOT_SIZES = {
  xs: "h-2 w-2",
  sm: "h-2.5 w-2.5",
  md: "h-3 w-3",
  lg: "h-3.5 w-3.5",
  xl: "h-5 w-5",
} as const;

// "Maya Chen" -> "MC", "leo_m" -> "L"
function initialsOf(name: string): string {
  const words = name.trim().split(/\s+/).filter(Boolean);
  if (words.length === 0) return "?";
  // Array.from keeps characters like emoji whole
  const firstOf = (word: string) => Array.from(word)[0] ?? "";
  const first = firstOf(words[0]);
  // Writing without capital letters, like Chinese or Arabic, shows just the first character
  const hasCapitals = first.toUpperCase() !== first.toLowerCase();
  if (words.length === 1 || !hasCapitals) return first.toUpperCase();
  return (first + firstOf(words[words.length - 1])).toUpperCase();
}

// The green dot that means "using the app right now"
export function OnlineDot({ size = "md" }: { size?: keyof typeof DOT_SIZES }) {
  return (
    <span className={`absolute bottom-0 right-0 rounded-full bg-online ring-2 ring-paper ${DOT_SIZES[size]}`}>
      <span className="sr-only">Online</span>
    </span>
  );
}

type AvatarProps = {
  name: string;
  username: string;
  // The photo's address from the API, or null for the person's initials instead
  avatarUrl?: string | null;
  size?: keyof typeof SIZES;
  online?: boolean;
  className?: string;
};

// A person's round picture: their photo, or their initials on light grey
export function Avatar({ name, username, avatarUrl = null, size = "md", online = false, className = "" }: AvatarProps) {
  const source = photoAddress(avatarUrl);
  // If the photo can't load, show the initials instead
  const [brokenSource, setBrokenSource] = useState<string | null>(null);
  const showPhoto = source !== null && brokenSource !== source;

  return (
    <span className={`relative inline-flex shrink-0 ${className}`}>
      {showPhoto ? (
        // A plain img is right here: the photo comes from our API, which checks who may see it
        // eslint-disable-next-line @next/next/no-img-element
        <img
          src={source}
          alt=""
          draggable={false}
          onError={() => setBrokenSource(source)}
          className={`rounded-full bg-mist object-cover ${SIZES[size]}`}
        />
      ) : (
        <span
          aria-hidden="true"
          className={`flex select-none items-center justify-center rounded-full bg-mist font-semibold text-ink ${SIZES[size]}`}
        >
          {initialsOf(name || username)}
        </span>
      )}
      {online && <OnlineDot size={size} />}
    </span>
  );
}
