import type { Metadata, Viewport } from "next";
import "./globals.css";

const siteUrl = process.env.NEXT_PUBLIC_SITE_URL || "https://jyotish-dashboard.vercel.app";

export const metadata: Metadata = {
  metadataBase: new URL(siteUrl),
  title: {
    default: "Jyotish Dashboard - Vedic astrology, clearly explained",
    template: "%s | Jyotish Dashboard",
  },
  description:
    "Accurate Vedic astrology calculations with Swiss Ephemeris: kundli, dashas, yogas and doshas with their sources, life-area readings, a 12-month forecast and honest remedies. Free, bilingual, no ads.",
  keywords: ["vedic astrology", "jyotish", "kundli", "horoscope", "dasha", "panchang", "KP astrology", "कुंडली", "ज्योतिष"],
  applicationName: "Jyotish Dashboard",
  manifest: "/manifest.webmanifest",
  icons: { icon: "/icon.svg", apple: "/icon.svg" },
  openGraph: {
    type: "website",
    url: siteUrl,
    title: "Jyotish Dashboard - Vedic astrology, clearly explained",
    description:
      "Swiss Ephemeris calculations, classical rules shown with their sources, and remedies that put free options first. Bilingual, non-commercial, no trackers.",
    siteName: "Jyotish Dashboard",
  },
  twitter: {
    card: "summary",
    title: "Jyotish Dashboard",
    description: "Vedic astrology with its working shown. Free, bilingual, no ads or trackers.",
  },
  robots: { index: true, follow: true },
};

export const viewport: Viewport = {
  themeColor: "#1e1b4b",
  colorScheme: "dark",
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
