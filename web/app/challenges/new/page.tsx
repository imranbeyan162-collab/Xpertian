// web/app/challenges/new/page.tsx
import type { Metadata } from "next";
import { Suspense } from "react";

import { ChallengeForm } from "../../../components/challenge-form";

export const metadata: Metadata = {
  title: "Create a challenge",
};

export default function NewChallengePage() {
  return (
    <Suspense fallback={null}>
      <ChallengeForm />
    </Suspense>
  );
}
