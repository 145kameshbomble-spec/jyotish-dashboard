import type { Metadata } from "next";
import { PrivacyContent } from "./PrivacyContent";

export const metadata: Metadata = {
  title: "Privacy Policy",
  description:
    "What Jyotish Dashboard stores and what it does not: no account needed, birth data encrypted at rest, no trackers or ads, one-click export and deletion.",
};

export default function PrivacyPolicyPage() {
  return <PrivacyContent />;
}
