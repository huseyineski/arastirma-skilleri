---
name: analiz
description: Araştırma verisini temizler ve istatistikle çözümler; analiz planını sonuçlar görülmeden yazar, soruya uygun testi seçer, varsayımları denetler, testleri etki büyüklüğü ve güven aralığıyla yapar, çoklu test düzeltmesi uygular, yapılan her analizi kaydeder ve bulguları APA 7'ye göre yazar. Eksik veri, çok düzeyli model, nedensel çıkarım, metin ve ağ analizi de yapar. Kullanıcı "veriyi analiz et", "hangi testi kullanayım", "t testi", "ANOVA", "regresyon", "korelasyon", "ki-kare", "bulguları yaz", "eksik veri", "SPSS verisi", "veriyi temizle", "veri temizleme" dediğinde kullan. Faktör analizi ve ölçek için olcek, görüşme verisi için nitel, meta-analiz için derleme skill'i kullanılır.
argument-hint: "[veri dosyası ve araştırma sorusu]"
---

# Veri analizi

Girdi: $ARGUMENTS

Kullanıcıyla Türkçe konuş. `<skill>` = bu dosyanın klasörü. Betik numpy, scipy, pandas, statsmodels ister (bu bilgisayarda kurulu). CSV, Excel ve SPSS (.sav, `pyreadstat` ile) okur.

## Kurallar

1. **Plan önce.** Hipotez, test, dışlama kuralı ve düzeltme sonuç görülmeden `analiz_plani.md` dosyasına yazılır, kullanıcı onaylar. Veri daha önce incelendiyse bunu plana yaz; o analizler keşifseldir.
2. **Test p değerine göre değiştirilmez.** Anlamlı çıkmadı diye başka teste, başka alt gruba, başka uç değer kuralına geçilmez. Kullanıcı isterse yap ama `KESIF` olarak işaretle ve raporla.
3. **Yapılan her analiz raporlanır.** Betik her sonucu `analiz_gunlugu.csv` dosyasına yazar; bu dosyadan satır silme. Betik dışında yaptığın analizi de elle ekle.
4. **Ham veriyi değiştirme.** Yazım ve biçim düzeltmeleri `temizle.py` ile (1b), hesaplanan değişkenler ve dışlamalar `hazirla.py` ile yapılır; ikisi de `veri_temiz.csv` üzerinde.
5. Katılımcı verisi ChatGPT veya Gemini'ye gönderilmez. Ad, numara, e-posta sütunu varsa önce ayır, çıktıya yazma.
6. Çalıştırmadığın hiçbir sayıyı yazma.

## 1. Veri ve soru

`python "<skill>/scripts/analiz.py" betim veri.xlsx` ile yapıyı gör. Bu aşamada gruplar arası sonuçlara bakma. Denetle: her satır bir kişi mi, eksik kodları (99, -1), aralık dışı değer, yinelenen kayıt, ters maddeler. Bilinmeyenleri tek seferde sor: hipotezler, desen (atama rastgele mi), aynı kişiden kaç ölçüm, sınıf veya okul gibi kümelenme, değişkenlerin anlamı. Ölçek puanı kullanılacaksa önce `/olcek`.

## 1b. Temizleme

Sonuçlara bakmadan önce yapılır:
```
python "<skill>/scripts/temizle.py" bul veri.xlsx --klasor temizlik --kimlik no --aralik "m1:1-5" "yas:18-65" --eksik 99
```
Metin olarak girilmiş sayı, aynı kategorinin farklı yazımı, karışık tarih, eksik veri kodu, aralık dışı değer, yinelenen kimlik ve satır bulur; veriye dokunmaz. `oneriler.md` dosyasını kullanıcıya göster:
- **kesin:** toplu onay iste. **belirsiz:** tek tek sor (99 gerçek değer mi, 03/04 mart mı nisan mı, iki yazım aynı kategori mi). **sorun:** doğru değer kaynak formdan bulunur; tahmin etme, bulunamazsa kullanıcı eksik yapmaya karar verir.
- Kararları `oneriler.csv` içindeki `onay` sütununa `evet` veya `hayır` yaz, gerekiyorsa `yeni` değerini düzelt (boş = eksik). `eski` sütununa dokunma. Kullanıcının söylemediğini `evet` yapma.
```
python "<skill>/scripts/temizle.py" uygula veri.xlsx --klasor temizlik --cikti veri_temiz.csv
```
Yalnızca onaylananlar uygulanır, özgün dosya değişmez, her hücre `degisiklikler.csv` dosyasına yazılır. Sonra `bul` komutunu `veri_temiz.csv` ile yeni klasörde bir kez daha çalıştır. SPSS dosyasında değer etiketleri metne dönüşür, sayısal kodlar gerekiyorsa belirt. Uç değer burada silinmez: o bir dışlama kararıdır ve plana yazılır. Raporda kaç hücrenin ve satırın hangi nedenle değiştiğini yaz. Bu dosyalar katılımcı verisi içerir.

## 2. Plan

`<skill>/veri/test_secimi.md` ile her hipoteze bir ana test seç. `analiz_plani.md`: hipotez | değişkenler | test | varsayım tutmazsa ne yapılacak | anlamlı sayılacak ölçüt | düzeltme ailesi | dışlama kuralı | n ve güç. Güç analizi için `/konu` içindeki örneklem betiği (`<skill>/../makale/veri/orneklem.md`); eldeki sonuçtan "gözlenen güç" hesaplama. Onay al.

## 3. Çalıştırma

```
python "<skill>/scripts/analiz.py" fark veri_temiz.csv --y puan --grup yontem --hipotez H1
python "<skill>/scripts/analiz.py" esli veri_temiz.csv --y on son --hipotez H2
python "<skill>/scripts/analiz.py" iliski veri_temiz.csv --y kaygi basari --hipotez H3
python "<skill>/scripts/analiz.py" capraz veri_temiz.csv --y gecti --grup yontem --hipotez H4
python "<skill>/scripts/analiz.py" regresyon veri_temiz.csv --formul "son ~ on + C(yontem)" --kume sinif --hipotez H5
python "<skill>/scripts/analiz.py" duzelt analiz_gunlugu.csv --aile H1 H2 H3
```
Sıralı veri için `--sirali`. Ön test-son test kontrol gruplu desende ana analiz H5 biçimidir (ön test ortak değişken). Betiğin NOTLAR bölümünü uygula. Artık ve saçılım grafiklerini çizip bak.

Betikte olmayan için `<skill>/veri/ileri.md`: eksik veri, çok düzeyli model, nedensel çıkarım, metin, ağ. İki etkenli ANOVA ve etkileşim regresyon formülüyle kurulur (`C(a)*C(b)`).

**Duyarlılık:** uç değerlerle ve onlarsız, farklı eksik veri işlemiyle sonuç değişiyor mu? Değişiyorsa ikisini de yaz.

## 4. Yazma

`<skill>/veri/apa_bulgular.md` ile `bulgular.md` dosyasını yaz. Sonra denetle:
- Günlükteki her satır metinde veya ekte var. Plandan sapmalar açıkça yazılmış. Keşifsel olanlar ayrı başlıkta.
- Her sonuç: istatistik, sd, kesin p, etki büyüklüğü, %95 GA, n.
- p > 0,05 "fark yoktur" diye yazılmamış. Nedensel fiil yalnızca rastgele atamada. Genelleme örneklemi aşmıyor.
- Sayılar günlükten: `python "<skill>/../makale/scripts/metin_denetle.py" sayi bulgular.md --analiz <analiz klasörü>`

Grafik için `/sunum`, makale için `/makale`. Teslimde: ana sonuç düz cümleyle, etkinin büyüklüğü ne anlama geliyor, sınırlılıklar, dosyalar.

---
AlterLab Academic Skills paketinden (https://github.com/AlterLab-IEU/AlterLab-Academic-Skills, MIT) uyarlanıp Türkçe yeniden yazıldı. Veri temizleme fikri Anthropic'in clean-data-xls skill'inden (https://github.com/anthropics/financial-services); kod alınmadı.
