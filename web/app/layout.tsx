import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "Batarya Ömrü Tahmini",
  description: "Elektrikli aracınızın batarya sağlığını değerlendirin, kalan ömrünü tahmin edin ve bataryanızı uzun ömürlü kullanmayı öğrenin.",
};

const NAV = [
  { href: "/degerlendir", label: "Bataryamı değerlendir" },
  { href: "/bakim", label: "Bakım rehberi" },
  { href: "/yontem", label: "Araştırma" },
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
          <p><b>Bilgilendirme amaçlıdır.</b> Sonuçlar gerçek araç filolarının ortalamalarına ve sizin girdiğiniz bilgilere dayanan tahminlerdir; teşhis, garanti veya ikinci el değerlemesi yerine geçmez. Resmi değerlendirme için yetkili servise başvurun.</p>
          <p>Araç verileri: Geotab EV Battery Health (2025). Araştırma verileri: NASA PCoE, CALCE (University of Maryland), Severson ve ark. (2019, CC BY 4.0). Kaynak kod: <a href="https://github.com/muazzez-zmn/ev-battery-soh-rul">github.com/muazzez-zmn/ev-battery-soh-rul</a></p>
        </footer>
      </body>
    </html>
  );
}
