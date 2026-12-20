import type { Metadata } from "next";
import { TermsContent } from "./TermsContent";

export const metadata: Metadata = {
  title: "Terms & Disclaimer",
  description:
    "Astrology here is guidance, not certainty. Consult a qualified professional for health, legal or financial decisions. Distributed under AGPL-3.0 with no warranty.",
};

export default function TermsPage() {
  return <TermsContent />;
}
