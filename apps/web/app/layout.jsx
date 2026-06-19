import "./globals.css";

export const metadata = {
  title: "PDF Workshop",
  description: "Browser-first PDF tools with a Python backend for complex conversions."
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
