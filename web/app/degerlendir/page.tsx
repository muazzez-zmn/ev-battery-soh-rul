import type { Metadata } from "next";
import OwnerForm from "@/components/OwnerForm";

export const metadata: Metadata = { title: "Bataryamı değerlendir · Batarya Ömrü" };

export default function DegerlendirPage() {
  return (
    <div className="page narrowpage">
      <span className="kicker">Değerlendirme · yaklaşık 2 dakika</span>
      <h1>Bataryanızı değerlendirelim</h1>
      <p className="lede">Üç kısa adım. Bilmediğiniz alanları boş bırakabilir ya da “Bilmiyorum”u seçebilirsiniz; sonuç yine hesaplanır, yalnızca güven düzeyi düşer.</p>
      <OwnerForm />
    </div>
  );
}
