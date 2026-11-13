import type { Metadata } from "next";

import { ChallengeForm } from "../../../components/challenge-form";

export const metadata: Metadata = {
  title: "Create a challenge | Arena",
};

export default function NewChallengePage() {
  return <ChallengeForm />;
}