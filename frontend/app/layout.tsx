import type { Metadata } from "next";
import localFont from "next/font/local";
import "./globals.css";

const outfit = localFont({ src: "./fonts/Outfit-800.ttf", variable: "--font-outfit", weight: "800" });
const urbanist = localFont({
  src: [
    { path: "./fonts/Urbanist-400.ttf", weight: "400" },
    { path: "./fonts/Urbanist-700.ttf", weight: "700" },
  ],
  variable: "--font-urbanist",
});

export const metadata: Metadata = {
  title: "NeuroFlow-FAM",
  description: "Voice tutor and cognitive-load dashboard",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className={`${outfit.variable} ${urbanist.variable}`}>
      <body>{children}</body>
    </html>
  );
}
