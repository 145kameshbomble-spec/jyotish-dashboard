import type { Metadata } from "next";
import { AboutContent } from "./AboutContent";

export const metadata: Metadata = {
  title: "About",
  description:
    "What Jyotish Dashboard is, the AGPL-3.0 licence it is distributed under, where to get its source code, and the Swiss Ephemeris it uses under the AGPL.",
};

export default function AboutPage() {
  return <AboutContent />;
}
