import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "PrismTwin — Counterfactual Narrative Wind Tunnel",
  description:
    "Open-Core Multi-Agent Cognitive Digital Twin & Monte Carlo Narrative Wargaming Sandbox.",
  icons: {
    icon: "/icon.svg",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen antialiased selection:bg-cyan-500/30">
        {children}
      </body>
    </html>
  );
}
