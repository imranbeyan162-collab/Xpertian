// web/app/play/page.tsx
import type { Metadata } from "next";
import { Suspense } from "react";

import { Lobby } from "../../components/lobby";

export const metadata: Metadata = {
  title: "Lobby | Arena",
};

export default function PlayPage() {
  return (
    <Suspense fallback={null}>
      <Lobby />
    </Suspense>
  );
}