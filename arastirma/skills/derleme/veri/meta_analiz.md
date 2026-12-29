# Meta-analiz

**Birleştirilir mi?** En az iki çalışma; aynı kavram, benzer karşılaştırma ve ölçüm zamanı. Kesitsel ilişki ile deney etkisi, ön test-son test farkı ile gruplar arası fark aynı havuza girmez. Aynı katılımcılar iki kez sayılmaz.

| Sonuç | Ölçü | `--olcu` |
|---|---|---|
| Sürekli, farklı ölçekler | Hedges g | `smd` |
| Sürekli, aynı ölçek | ortalama farkı | `md` |
| Var/yok | OR veya RR | `or`, `rr` |
| İlişki | r (Fisher z ile birleşir) | `r` |
| Hazır etki ve standart hata (düzeltilmiş OR'nin logaritması gibi) | | `genel` |

- **Yön:** bütün satırlarda artı değer aynı anlama gelmeli. Ters puanlanan ölçekte ortalamaların işaretini çevir ve yaz.
- **Dönüşüm:** SS = SH × √n; SS = √n × (üst − alt) / 3,92 (%95 GA, büyük örneklem). Medyandan ortalama tahmini ayrı duyarlılık analizidir. Her dönüşüm "hesaplandı" diye işaretlenir.
- **Küme desenli çalışma:** n'yi tasarım etkisine böl: 1 + (m − 1) × ICC. ICC bildirilmemişse kaynağıyla varsay, duyarlılık yap.
- **Bir çalışmadan birden çok etki:** protokolde seçilen birincil sonucu al, ortalamasını al veya çok düzeyli model kullan. Ortak karşılaştırma grubu varsa o grubu iki kez sayma.
- **Model:** eğitim ve sosyal bilimlerde rastgele etki olağandır. Heterojenlik testi anlamsız diye sabit modele geçme. tau² REML, güven aralığı Hartung-Knapp ile gelir; yönteme böyle yaz.
- **Heterojenlik:** I² oran verir, büyüklük vermez; **öngörü aralığını** raporla ve yorumla. Yüksekse nedenini önceden yazılmış alt gruplarda ara.
- **Yanlılık:** 10'dan az çalışmada Egger testi yapılmaz. Bakışımsız huni yayın yanlılığının kanıtı değildir. Yüksek yanlılık riskli çalışmalar çıkarılınca ne olduğuna da bak.
- **Rapor:** PRISMA 2020; her çalışmanın ham sayıları ekte; yazılım adı (Python, numpy, scipy sürümü).

Meta-regresyon, ağ meta-analizi ve çok düzeyli model bu betikte yok; gerekiyorsa söyle, R `metafor` önerilir.

---
AlterLab Academic Skills paketinden (https://github.com/AlterLab-IEU/AlterLab-Academic-Skills, MIT) uyarlandı.
