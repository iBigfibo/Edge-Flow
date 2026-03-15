import type { Metadata } from 'next';
import '../styles/globals.css';

export const metadata: Metadata = {
  title: 'EdgeFlow AI — Sports & Prediction Market Intelligence',
  description: 'AI-powered research assistant for sports betting and prediction markets',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
