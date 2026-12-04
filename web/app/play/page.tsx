// web/app/play/page.tsx
import type { Metadata } from "next";
import { Suspense } from "react";

import { Lobby } from "../../components/lobby";

export const metadata: Metadata = {
  title: "Challenge room",
};

export default function PlayPage() {
  return (
    <Suspense fallback={null}>
      <Lobby />
    </Suspense>
  );
}
