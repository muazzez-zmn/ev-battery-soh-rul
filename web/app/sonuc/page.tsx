import type { Metadata } from "next";
import OwnerResult from "@/components/OwnerResult";

export const metadata: Metadata = { title: "Sonuç · Batarya Ömrü" };

export default function SonucPage() {
  return (
    <div className="page">
      <span className="kicker">Değerlendirme sonucu</span>
      <h1>Bataryanızın durumu</h1>
      <OwnerResult />
    </div>
  );
}
