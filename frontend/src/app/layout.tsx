import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = {
  title: "QueueLess — Your time matters",
  description: "Smart appointments and live queue management."
};
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
