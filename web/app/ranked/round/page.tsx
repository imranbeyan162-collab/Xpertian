// web/app/ranked/round/page.tsx
import type { Metadata } from "next";
import { Suspense } from "react";

import { RankedRound } from "../../../components/ranked-round";

export const metadata: Metadata = {
  title: "Ranked round",
};

export default function RankedRoundPage() {
  return (
    <Suspense fallback={null}>
      <RankedRound />
    </Suspense>
  );
}
