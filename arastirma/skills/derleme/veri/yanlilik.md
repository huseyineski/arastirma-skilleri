# Yanlılık riski ve veri çıkarma

## Araç seçimi

Aracın güncel sürümünü ve sorularını kendi sayfasından aç (riskofbias.info, jbi.global); soruları hafızadan doldurma. Seçimi protokole yaz.

| Dahil edilen çalışma | Araç | Alanlar |
|---|---|---|
| Randomize deney | RoB 2 (küme ve çapraz desen için ayrı biçimi var) | rastgele atama; uygulamadan sapma; eksik sonuç verisi; ölçüm; bildirilen sonucun seçimi |
| Randomize olmayan uygulama | ROBINS-I (hangi sürüm olduğunu yaz) | karıştırıcılar; katılımcı seçimi; uygulamanın sınıflanması; sapma; eksik veri; ölçüm; sonucun seçimi |
| Kesitsel, yaygınlık, olgu-kontrol, nitel, yarı deneysel | JBI'nin o desene ait listesi | maddeler listeden |
| Karma yöntem veya çok farklı desenler bir arada | MMAT | desene göre maddeler |
| Tanı doğruluğu | QUADAS-2 | hasta seçimi; test; başvuru ölçütü; akış ve zaman |
| Tahmin modeli | PROBAST (yapay zekâ için güncel biçimi) | katılımcı; yordayıcı; sonuç; çözümleme |

- RoB 2 ve ROBINS-I sonuca göre yapılır: aynı çalışmanın iki sonucu farklı risk taşıyabilir. Birden çok sonuç varsa alan adına sonucu ekle.
- Toplam puan verme, puana göre çalışma eleme. Raporlama eksikliği ile yanlılığı karıştırma: bilgi yoksa `BILDIRILMEMIS` veya aracın "belirsiz" seçeneği.
- Kapsam derlemesinde yanlılık değerlendirmesi zorunlu değildir; yapılmadıysa yaz.
- Kanıtın bütününe güven (GRADE) ayrı bir adımdır ve kullanıcının işidir; tablo ona girdi olur.

## alanlar.json

```json
[{"ad": "n_cozumlenen", "tur": "sayi", "aciklama": "çözümlemeye giren toplam kişi"},
 {"ad": "ulke", "tur": "metin", "aciklama": ""},
 {"ad": "D1_atama", "degerler": ["dusuk", "bazi_kaygilar", "yuksek"], "aciklama": "RoB 2, 1. alan"}]
```
Veri çıkarma için tipik alanlar: ülke, ortam, desen, atama birimi, katılımcı (yaş, düzey), n (atanan, çözümlenen), uygulama, karşılaştırma, süre, sonuç ölçeği ve ölçüm zamanı, her grubun ortalama/SS/n değeri veya olay/toplam, etki büyüklüğü ve güven aralığı, fon. Uzun metin alanını azalt: sözcük farkı uyuşmazlık sayılır; mümkünse `degerler` ver.

Çıkarma kaydı: `[{"calisma": "C01", "alan": "n_cozumlenen", "deger": "118", "kanit": "s. 6, Tablo 2"}]`. Kanıtsız değer kabul edilmez. Makalede yoksa `BILDIRILMEMIS`; hesaplanan değer (SH'den SS gibi) kanıtta "hesaplandı" ve formülüyle yazılır.

---
Çalışma-yayın eşlemesi ve sonuca göre yanlılık değerlendirmesi fikirleri K-Dense Scientific Agent Skills paketinden (https://github.com/K-Dense-AI/scientific-agent-skills, MIT, © 2025 K-Dense Inc.) uyarlanıp yeniden yazıldı.
