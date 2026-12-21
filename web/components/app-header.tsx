// web/components/app-header.tsx
"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import { api, type Connections, type Invitation, type User } from "../lib/api";
import { BRAND } from "../lib/brand";
import { nameOf } from "../lib/format";
import { SMALL_PRIMARY_BUTTON } from "../lib/styles";
import { Avatar } from "./avatar";
import { Icon, type IconName } from "./icons";
import { Logo } from "./logo";

// How often we check for new invitations
const CHECK_INVITATIONS_EVERY_MS = 5000;

type AppHeaderProps = {
  user: User;
  // Change this number to make the requests badge check again
  refreshKey?: number;
  // Called with the latest invitations every time we check
  onInvitations?: (invitations: Invitation[]) => void;
  // Called with your connections whenever they are loaded
  onConnections?: (connections: Connections) => void;
};

// A small black number on a menu item, like "2 invitations waiting"
function Badge({ count, label }: { count: number; label: string }) {
  if (count <= 0) {
    return null;
  }
  return (
    <span className="inline-flex h-5 min-w-5 items-center justify-center rounded-full bg-brand px-1.5 text-[11px] font-semibold text-on-brand">
      {count}
      <span className="sr-only"> {label}</span>
    </span>
  );
}

// Your photo in the corner. Opens a small menu with your profile and "Log out".
function AccountMenu({ user }: { user: User }) {
  const [open, setOpen] = useState(false);
  const holder = useRef<HTMLDivElement | null>(null);

  // Close the menu when you tap somewhere else or press Escape
  useEffect(() => {
    if (!open) {
      return;
    }
    function handlePointer(event: PointerEvent) {
      if (holder.current && !holder.current.contains(event.target as Node)) {
        setOpen(false);
      }
    }
    function handleKey(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setOpen(false);
      }
    }
    document.addEventListener("pointerdown", handlePointer);
    document.addEventListener("keydown", handleKey);
    return () => {
      document.removeEventListener("pointerdown", handlePointer);
      document.removeEventListener("keydown", handleKey);
    };
  }, [open]);

  async function handleLogout() {
    try {
      await api("/auth/logout", { method: "POST" });
    } finally {
      // A full reload clears everything this person had on screen
      // eslint-disable-next-line @next/next/no-location-assign-relative-destination
      window.location.assign("/");
    }
  }

  const itemClass =
    "flex w-full items-center rounded-lg px-3 py-2.5 text-left text-sm text-ink outline-none transition-colors hover:bg-mist focus-visible:bg-mist";

  return (
    <div ref={holder} className="relative">
      <button
        type="button"
        aria-expanded={open}
        aria-controls="account-menu"
        aria-label="Your account"
        onClick={() => setOpen((current) => !current)}
        className="flex rounded-full outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-2"
      >
        <Avatar name={nameOf(user)} username={user.username} avatarUrl={user.avatar_url} size="sm" />
      </button>

      {open && (
        <div
          id="account-menu"
          className="absolute right-0 top-full z-40 mt-2 w-60 rounded-2xl border border-line bg-panel p-1.5 shadow-menu"
        >
          <div className="px-3 pb-2.5 pt-2">
            <p dir="auto" className="w-fit max-w-full truncate text-sm font-semibold text-ink">
              {nameOf(user)}
            </p>
            <p className="truncate text-sm text-graphite">@{user.username}</p>
          </div>
          <div className="mx-3 h-px bg-rule" />
          <div className="py-1">
            <Link href={`/person?u=${user.username}`} className={itemClass} onClick={() => setOpen(false)}>
              Your profile
            </Link>
            <Link href="/profile" className={itemClass} onClick={() => setOpen(false)}>
              Edit profile and photo
            </Link>
            <button type="button" onClick={handleLogout} className={itemClass}>
              Log out
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

// The bar at the top of every page for logged-in people,
// plus a tab bar at the bottom of the screen on phones
export function AppHeader({ user, refreshKey = 0, onInvitations, onConnections }: AppHeaderProps) {
  const pathname = usePathname();
  // How many connection requests are waiting for an answer
  const [waiting, setWaiting] = useState(0);
  // How many challenge invitations are waiting for an answer
  const [invited, setInvited] = useState(0);

  // Keep checking for invitations, so a new one shows up without a refresh
  useEffect(() => {
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;

    async function check() {
      try {
        const invitations = await api<Invitation[]>("/invitations");
        if (cancelled) return;
        setInvited(invitations.length);
        onInvitations?.(invitations);
      } catch {
        // If one check fails, the next one will try again
      }
      if (!cancelled) {
        timer = setTimeout(check, CHECK_INVITATIONS_EVERY_MS);
      }
    }

    check();
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [onInvitations, refreshKey]);

  useEffect(() => {
    let cancelled = false;
    api<Connections>("/people/connections")
      .then((connections) => {
        if (cancelled) return;
        setWaiting(connections.received.length);
        onConnections?.(connections);
      })
      .catch(() => {
        // The badge is a nice extra. If it can't load, the page still works.
      });
    return () => {
      cancelled = true;
    };
  }, [pathname, refreshKey, onConnections]);

  const links: { href: string; label: string; icon: IconName; count: number; countLabel: string }[] = [
    { href: "/", label: "Home", icon: "home", count: invited, countLabel: invited === 1 ? "invitation waiting" : "invitations waiting" },
    { href: "/people", label: "People", icon: "users", count: waiting, countLabel: waiting === 1 ? "request waiting" : "requests waiting" },
  ];

  // Home is only the home page. The others also cover the pages inside them.
  const isCurrent = (href: string) => pathname === href || (href !== "/" && pathname.startsWith(`${href}/`));

  return (
    <>
      <header className="safe-top sticky top-0 z-30 border-b border-rule bg-paper/90 backdrop-blur-md">
        <div className="mx-auto flex h-16 w-full max-w-5xl items-center gap-8 px-5 sm:px-8">
          <Link
            href="/"
            aria-label={`${BRAND.name} home`}
            className="rounded outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-4"
          >
            <Logo />
          </Link>

          <nav aria-label="Main" className="hidden h-full items-stretch gap-6 sm:flex">
            {links.map((link) => {
              const current = isCurrent(link.href);
              return (
                <Link
                  key={link.href}
                  href={link.href}
                  aria-current={current ? "page" : undefined}
                  className={`inline-flex items-center gap-2 border-b-2 text-sm font-medium outline-none transition-colors focus-visible:text-ink ${
                    current ? "border-brand text-ink" : "border-transparent text-graphite hover:text-ink"
                  }`}
                >
                  {link.label}
                  <Badge count={link.count} label={link.countLabel} />
                </Link>
              );
            })}
          </nav>

          <div className="ml-auto flex items-center gap-4">
            <span className="hidden sm:block">
              <Link href="/challenges/new" className={SMALL_PRIMARY_BUTTON}>
                New challenge
              </Link>
            </span>
            <AccountMenu user={user} />
          </div>
        </div>
      </header>

      {/* On phones, the main places sit at the bottom where thumbs can reach them */}
      <nav
        aria-label="Main"
        className="safe-bottom fixed inset-x-0 bottom-0 z-30 border-t border-rule bg-paper/90 backdrop-blur-md sm:hidden"
      >
        <div className="grid h-16 grid-cols-4">
          {links.map((link) => {
            const current = isCurrent(link.href);
            return (
              <Link
                key={link.href}
                href={link.href}
                aria-current={current ? "page" : undefined}
                className={`relative flex flex-col items-center justify-center gap-1 text-[11px] font-medium outline-none focus-visible:bg-mist ${
                  current ? "text-ink" : "text-graphite"
                }`}
              >
                <span className="relative">
                  <Icon name={link.icon} className="h-6 w-6" />
                  {link.count > 0 && (
                    <span className="absolute -right-3 -top-1.5">
                      <Badge count={link.count} label={link.countLabel} />
                    </span>
                  )}
                </span>
                {link.label}
              </Link>
            );
          })}
          <Link
            href="/challenges/new"
            className="flex flex-col items-center justify-center gap-1 text-[11px] font-medium text-graphite outline-none focus-visible:bg-mist"
          >
            <span className="flex h-7 w-7 items-center justify-center rounded-full bg-brand text-on-brand">
              <Icon name="plus" className="h-4 w-4" />
            </span>
            New
          </Link>
          <Link
            href="/profile"
            aria-current={pathname === "/profile" ? "page" : undefined}
            className={`flex flex-col items-center justify-center gap-1 text-[11px] font-medium outline-none focus-visible:bg-mist ${
              pathname === "/profile" ? "text-ink" : "text-graphite"
            }`}
          >
            <Avatar name={nameOf(user)} username={user.username} avatarUrl={user.avatar_url} size="xs" />
            Profile
          </Link>
        </div>
      </nav>
    </>
  );
}
