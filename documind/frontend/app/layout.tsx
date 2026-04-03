import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'DocuMind — Document Intelligence Platform',
  description: 'Multi-document reasoning and analysis engine',
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  )
}
