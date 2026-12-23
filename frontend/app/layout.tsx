import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Enigma · taste-matched movie picks",
  description: "Movie recommendations from people who share your taste, not from aggregate ratings.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
