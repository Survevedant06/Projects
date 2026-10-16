import type { Metadata, Viewport } from "next";
import "./globals.css";

export const viewport: Viewport = {
  themeColor: "#080a11",
  width: "device-width",
  initialScale: 1,
};

export const metadata: Metadata = {
  title: "APEX RETAIL AI — Edge Intelligence Platform (SIH 2026)",
  description:
    "Production-grade on-device Edge Retail Intelligence Platform. Real-time YOLOv8 + ByteTrack queue telemetry, Canny edge inventory vision, and autonomous scan-free Kirana checkout.",
  icons: {
    icon: "/favicon.ico",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="h-full">
      <body className="min-h-full bg-slate-950 text-white antialiased font-sans">
        {children}
      </body>
    </html>
  );
}
