// web/app/layout.tsx
import type { Metadata, Viewport } from "next";
import { Inter } from "next/font/google";
import localFont from "next/font/local";

import { WakeNote } from "../components/wake-note";
import { BRAND } from "../lib/brand";
import "./globals.css";

// The everyday font for reading
const inter = Inter({
  variable: "--font-inter",
  subsets: ["latin"],
});

// The scoreboard font, only for numbers that matter: the clock, places and points.
// TeX Gyre Heros Condensed Bold, free to use under the GUST Font License.
const herosCondensed = localFont({
  src: "./fonts/heros-cn-bold.otf",
  variable: "--font-heros-cn",
  weight: "700",
  display: "swap",
});

export const metadata: Metadata = {
  // Each page adds its own name in front, like "Log in | Xpertia"
  title: {
    default: `${BRAND.name} | ${BRAND.tagline}`,
    template: `%s | ${BRAND.name}`,
  },
  description: BRAND.description,
  applicationName: BRAND.name,
  // These lines let people install the app on a phone like a normal app
  manifest: "/manifest.webmanifest",
  icons: {
    icon: [{ url: "/icon-192.png", sizes: "192x192", type: "image/png" }],
    apple: [{ url: "/apple-icon.png", sizes: "180x180", type: "image/png" }],
  },
  appleWebApp: {
    capable: true,
    title: BRAND.name,
    statusBarStyle: "default",
  },
};

export const viewport: Viewport = {
  // Colours the phone's top bar to match the app
  themeColor: "#ffffff",
  colorScheme: "light",
  // Lets the app use the whole screen on phones with a notch
  viewportFit: "cover",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${inter.variable} ${herosCondensed.variable} h-full`}>
      <body className="flex min-h-full flex-col">
        {children}
        <WakeNote />
      </body>
    </html>
  );
}
