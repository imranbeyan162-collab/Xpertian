// web/app/ranked/page.tsx
import type { Metadata } from "next";

import { RankedHome } from "../../components/ranked-home";

export const metadata: Metadata = {
  title: "Ranked",
};

export default function RankedPage() {
  return <RankedHome />;
}
