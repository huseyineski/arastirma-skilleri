---
name: sunum
description: Akademik sunum, poster ve görsel hazırlar; makale, tez veya proje dosyasından düzenlenebilir PowerPoint kongre sunumu, tez savunma slaytı ve A0 poster üretir, yayın kalitesinde grafik, akış şeması (PRISMA, CONSORT, araştırma modeli) ve bilgi görseli çizer, taşma, okunabilirlik ve karşıtlık denetimi yapar. Kullanıcı "sunum hazırla", "slayt", "PowerPoint", "savunma sunumu", "kongre sunumu", "poster", "grafik çiz", "akış şeması", "PRISMA şeması", "infografik" dediğinde kullan.
argument-hint: "[makale, tez veya veri dosyası; süre; dinleyici]"
---

# Sunum, poster ve görsel

Girdi: $ARGUMENTS

Kullanıcıyla Türkçe konuş. `<skill>` = bu dosyanın klasörü. Betikler python-pptx, Pillow, matplotlib ister (bu bilgisayarda kurulu).

## Kurallar

1. Slayttaki her sayı kaynak dosyadan; yuvarlamayı tutarlı yap. Dosyada olmayan bulgu eklenmez.
2. Başkasının şekli izinsiz konmaz; kaynak ve lisans slaytta yazılır.
3. Yayımlanmamış çalışma ChatGPT veya Gemini'ye ayrıca izin alınmadan gönderilmez.
4. Çıktıyı **resme çevirip her slayta gözle bakmadan** teslim etme.

## 1. Bilgi

Tek seferde sor, cevapsız kalırsa varsay: süre (15 dk), dinleyici (alandan akademisyenler), dil, kurum şablonu, posterde boyut (A0 dikey 84,1 × 118,9 cm; kongrenin ölçüsü önceliklidir).

## 2. İskelet

Önce tek cümle: dinleyici salondan hangi fikirle çıkacak? Sonra slayt başlıkları listesi. **Başlık iddiadır:** "Bulgular" değil, "Deney grubu izlemede 10 puan önde". Yalnız başlıkları okuyunca öykü anlaşılmalı. İskeleti kullanıcıya göster.

- Yaklaşık dakikada bir slayt. 15 dk: kapak 1, sorun 2, soru 1, yöntem 2-3, bulgu 4-5, anlamı 1-2, sınırlılık 1, sonuç 1.
- Tez savunması: `/tez` içindeki savunma bölümü; olası sorular için yedek slaytlar sonda.
- Slaytta en çok 4 madde, madde başına yaklaşık 12 kelime; ayrıntı konuşmacı notunda. Tek slaytta tek ileti. Tablo yerine grafik; tablo gerekiyorsa en çok 6 × 5.
- Poster: başlık ana bulgu; 300-800 kelime; 4-6 bölüm; alanın yarısına yakını görsel; 1,5 metreden okunur. Karekod istenirse kullanıcının verdiği bağlantıya.

## 3. Görseller

`<skill>/veri/grafik.md`. Görselleri kullanılacakları boyutta üret; makaleden küçültülmüş şekil slaytta okunmaz.

## 4. Üretim ve denetim

`<skill>/veri/plan.md` biçiminde `plan.json` (veya `poster.json`) yaz:
```
python "<skill>/scripts/sunum.py" yap plan.json -o sunum.pptx
python "<skill>/scripts/sunum.py" denetle sunum.pptx        (posterde: --poster)
python "<skill>/scripts/sunum.py" resim sunum.pptx onizleme
```
Bulguları planda düzelt ve yeniden üret; elle düzeltilmiş dosyanın üzerine yazma. Sonra `onizleme/` içindeki her resme bak: taşma, kesik yazı, küçük eksen yazısı, boş veya sıkışık alan, yanlış resim. PowerPoint yoksa (bulut) resim adımı çalışmaz; LibreOffice varsa PDF'e çevir, yoksa gözle denetlenmediğini söyle.

Kullanıcının kendi .pptx dosyasını düzeltirken önce kopyasını al, `denetle` ile başla, istenmeyen slayta dokunma.

## 5. Teslim

Dosya, bir önizleme, tahmini süre, konuşmacı notları, düzeltilemeyen bulgular. İstenirse olası 5 soru ve kısa yanıt.

---
AlterLab Academic Skills paketinden (https://github.com/AlterLab-IEU/AlterLab-Academic-Skills, MIT) uyarlanıp Türkçe yeniden yazıldı.
