import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "Batarya Ömrü Tahmini",
  description: "EV bataryalarında SOH ve kalan ömür (RUL) tahmini: araştırma prototipi.",
};

const NAV = [
  { href: "/tahmin", label: "Tahmin" },
  { href: "/veri", label: "Veri setleri" },
  { href: "/yontem", label: "Yöntem" },
];

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="tr">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="" />
        <link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600&family=Inter:wght@400;500;600&display=swap" rel="stylesheet" />
      </head>
      <body>
        <header className="top">
          <Link href="/" className="brand"><span className="cell" aria-hidden="true" />Batarya Ömrü</Link>
          <nav>{NAV.map((n) => <Link key={n.href} href={n.href}>{n.label}</Link>)}</nav>
        </header>
        <main>{children}</main>
        <footer className="foot">
          <p><b>Araştırma prototipi.</b> Sonuçlar laboratuvar hücrelerinden elde edilir; gerçek EV paketleri için güvenlik, garanti veya ikinci ömür onayı değildir.</p>
          <p>Veri: NASA PCoE, CALCE (University of Maryland), Severson ve ark. (2019, CC BY 4.0). Kaynak kod: <a href="https://github.com/muazzez-zmn/ev-battery-soh-rul">github.com/muazzez-zmn/ev-battery-soh-rul</a></p>
        </footer>
      </body>
    </html>
  );
}
