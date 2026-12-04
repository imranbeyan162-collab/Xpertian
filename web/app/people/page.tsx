// web/app/people/page.tsx
import type { Metadata } from "next";

import { People } from "../../components/people";

export const metadata: Metadata = {
  title: "People",
};

export default function PeoplePage() {
  return <People />;
}
