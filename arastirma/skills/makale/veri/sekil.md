# Şekil denetimi

Her şekli Read ile aç ve gerçekten bak. Sonucu `sekil_denetimi.md` dosyasına yaz: şekil, madde, uygun / düzelt / bilinmiyor.

**Doğruluk**
1. Şekildeki sayılar metin, tablo ve `analiz/` çıktısıyla aynı; grafiği üreten kod saklı.
2. Hata çubuğunun ne olduğu altyazıda yazıyor (SS, SH, %95 GA); n ve bağımsız birim belli.
3. Sütun grafiği sıfırdan başlıyor; kesik eksen işaretli. Eksenler farkı büyütmek için ayarlanmamış. İki dikey eksen ve üç boyut yok.
4. Eksenlerin adı ve birimi var; karşılaştırılan panellerin ölçeği aynı.
5. Küçük örneklemde yalnızca ortalama değil, tek tek veriler de görünüyor. Eksik veri çizgiyle birleştirilmemiş.
6. Yumuşatma, dönüşüm, dışlanan veri altyazıda yazıyor. Fotoğraf ve mikroskop görüntüsünde yapılan düzenleme bildirilmiş, ölçek çubuğu var.

**Okunurluk**
7. Basılacak boyutta yazılar okunuyor (derginin en küçük punto kuralı).
8. Renk tek ayırt edici değil: çizgi türü, işaret veya etiket de var. Kırmızı-yeşil karşıtlığı yok; gri tonda da ayrılıyor.
9. Altyazı metne bakmadan anlaşılıyor; kısaltmalar açık. Metinde her şekle sırayla atıf var.

**Dosya**
10. Derginin sitesinden sütun genişliği, DPI, dosya türü, renk düzeni ve yapay zekâ ile üretilmiş görsel kuralını oku; adresi ve tarihi yaz.
11. `python "<makale>/scripts/sekil_denetle.py" sekiller/*.png --genislik-mm <genişlik> --en-az-dpi <değer>`. Düşükse görüntüyü büyütme; koddan yeniden üret. Grafiklerde vektör (PDF, SVG, EPS) yeğle.
12. Başka yayından alınan şekil için izin var. Kişi görünen fotoğrafta onam var.

Düzeltmeyi kodda yap; görüntünün üzerinde oynama.

---
Dürüst gösterim ve erişilebilirlik maddeleri K-Dense Scientific Agent Skills paketinden (https://github.com/K-Dense-AI/scientific-agent-skills, MIT, © 2025 K-Dense Inc.) uyarlanıp yeniden yazıldı.
