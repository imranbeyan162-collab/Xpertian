// web/app/person/page.tsx
import type { Metadata } from "next";
import { Suspense } from "react";

import { Person } from "../../components/person";

export const metadata: Metadata = {
  title: "Profile",
};

export default function PersonPage() {
  return (
    <Suspense fallback={null}>
      <Person />
    </Suspense>
  );
}
