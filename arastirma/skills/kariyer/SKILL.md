---
name: kariyer
description: Akademik kariyer işlerini hazırlar; doçentlik (ÜAK) puanını ve hesaplanabilen asgari koşulları önceden hesaplar, akademik teşvik puanını çıkarır, yayınlara yapılan atıfları öz atıfları ayırarak döker, YÖK Akademik ve ORCID bilgilerini derler, akademik özgeçmiş, araştırma özeti, öğretim felsefesi ve başvuru mektubu yazar, yalnızca verilen bilgilere dayanarak referans mektubu taslağı hazırlar. Kullanıcı "doçentlik puanım", "ÜAK şartları", "akademik teşvik hesapla", "atıflarımı listele", "öz atıf", "bana kim atıf yapmış", "CV hazırla", "özgeçmiş", "araştırma özeti", "research statement", "referans mektubu", "tavsiye mektubu", "atanma başvurusu" dediğinde kullan.
argument-hint: "[docentlik | tesvik | atif | cv | arastirma-ozeti | referans] [dosya veya bilgi]"
---

# Akademik kariyer

Girdi: $ARGUMENTS

Kullanıcıyla Türkçe konuş. `<skill>` = bu dosyanın klasörü, `<makale>` = `<skill>/../makale`.

## Kurallar

1. **"Doçentlik koşullarını sağlıyorsunuz" deme.** Hesap ön elemedir; kararı jüri verir. Teşvikte kararı üniversite komisyonu verir.
2. Bilinmeyen Q değeri, dizin, tarih, yazar rolü tahmin edilmez; sorulur veya "puanlanmadı" kalır.
3. Hesabı betik yapar; puanı akıldan yazma. Dönem ölçütleri değişir: kullanmadan önce resmi sayfaya bak.
4. Olmayan ödül, yayın, görev, izlenim yazılmaz. Eksik yer `[DOLDURULACAK: ...]`.
5. Özgeçmiş, aday ve öğrenci bilgileri ChatGPT veya Gemini'ye gönderilmez.
6. Başvuru yapılmaz, e-posta gönderilmez; dosya hazırlanır.

## Yayın listesini toplama

Kullanıcının listesi, YÖKSİS dökümü veya ORCID esas alınır. ORCID biliniyorsa Crossref/OpenAlex ile karşılaştır, `python "<makale>/scripts/kaynak_dogrula.py" kaynaklar.json` ile doğrula. TR Dizin durumu: `python "<makale>/scripts/tr_ara.py" dergi "<ad veya ISSN>"`. Q değeri yayın yılının JCR kaydından gelir; JCR'ye erişim yoksa kullanıcıdan iste.

**YÖK Akademik** (birinin güncel kurumu, unvanı): sitenin veri kapısı dış programlara kapalıdır, dolanma. Tarayıcı araçları varsa https://akademik.yok.gov.tr sayfasını aç, Detaylı arama > Ad Soyad ile ara. Aynı adda birden çok kişi varsa üniversite ve bölümle birlikte göster ve sor; ilk sıradakini seçme. Tarayıcı yoksa bağlantıyı ver. Bilgiyi tarihiyle yaz.

## doçentlik

1. Temel alan, bilim alanı, dönem ve doktora tarihini öğren. Tabloyu denetle: https://www.uak.gov.tr/page/docentlik-basvuru-sartlari-kLPHX . Betikteki tablolar 2026 Mart ve 2026 Ekim dönemiyle aynıdır (28.12.2026'da karşılaştırıldı). Yeni dönem çıktıysa temel alanın PDF'ini indirip `<skill>/veri/docentlik_tablolar.md` ile karşılaştır; fark varsa sonucu "eski ölçüte göre" diye ver.
2. `<skill>/veri/docentlik_girdi.md` biçiminde `yayinlar.json` hazırla ve kullanıcıya tablo olarak onaylat. Tezden üretilen yayın `publications` içine değil madde 3'e girer. **Başlıca yazar alana göre değişir:** Fen, Mühendislik ve Ziraat'ta birinci yazar olmak yetmez (tek yazar veya kendi öğrencisiyle danışman).
3. `python "<skill>/scripts/score_docentlik.py" yayinlar.json --alan muhendislik --out rapor.json` (alan kodları: `--list-alanlar`; `fen` için `--bilim-alani` zorunlu).
4. Türkçe rapor, `docentlik_raporu.md`: tablo ve dönem | her denetim (değer, eşik, geçti/kaldı, eksik kaç puan) | yayın başına puan | puanlanmayanlar ve nedeni | yoruma bağlı geçişler (`interpretation_flags`) | **betiğin hesaplamadığı ve elle bakılacak koşullar** (`unmodelled_minimums` ve `to_verify` içindeki her madde, eksiksiz) | eksikleri kapatmak için seçenekler. Madde 3 ve sonrası girilmediyse toplamın eksik olduğunu söyle.

## teşvik

1. Yönetmeliğin güncelliğini denetle (mevzuat.gov.tr, 2018/11834). Betikteki oranlar 28.12.2026'da yönetmelikteki Tablo 4 ile satır satır karşılaştırıldı, aynıydı. Yalnızca devlet üniversitesi kadrosu; faaliyetler bir takvim yılına ait.
2. `<skill>/veri/tesvik_tablo.md` içinden **başvuranın alan sütununu** (A1-A4) seç, her faaliyetin oranını kesir olarak yaz (`k × p × 60` → k·p·0,60). `<skill>/veri/tesvik_hesap.md` örneklerine bak.
3. `python "<skill>/scripts/tesvik_score.py" faaliyetler.json`. Rapor: faaliyet, satır, oran, tür puanı ve tavanı, toplam (en çok 100), 30 eşiği. Ödeme tutarını hesaplama; katsayı değişir.

## atıf dökümü

1. ORCID iste (yoksa yayınların DOI'leri ve yayındaki ad). Bu bilgiler OpenAlex'e, `--baglam` ile yalnızca DOI'ler Semantic Scholar'a gider; başlarken söyle.
2. `python "<skill>/scripts/atif.py" --orcid 0000-0000-0000-0000 --klasor atif --baglam`
   Teşvik için `--atif-yili <faaliyet yılı>`, doçentlikte doktora sonrası yayınlar için `--yayin-sonrasi <yıl>`. DOI ile: `--doi 10.x/y 10.z/t --ad "Ad Soyad"`.
3. **Yayın listesini kullanıcıya onaylat.** OpenAlex aynı adlı kişileri karıştırabilir veya yayını eksik gösterebilir; kullanıcıya ait olmayanı `--haric` ile çıkar, eksik olanın DOI'sini ekleyip yeniden çalıştır. "Eşleştirilen yazar adları" satırına bak.
4. `atiflar.csv` içinde `oz_atif`: `evet` = kullanıcının kendisi de yazar; `suphe: ayni ad` = tek tek bak, kullanıcıya sor; `ortak yazar` = kendisi yok, o yayındaki ortak yazarı var. Ortak yazarın öz atıf sayılıp sayılmadığı başvurunun kuralına bağlıdır: doçentlik ve teşvik tablosundan denetle, sayıları ayrı ver.
5. **Bu sayı resmî değildir.** Teşvik ve doçentlik puanı, atıf yapan yayının dizinine bağlıdır ve betik dizini bilmez. `dizin_elle` sütununu kullanıcının Web of Science, Scopus veya TR Dizin kaydından doldur (`tr_ara.py dergi` TR Dizin'i gösterir). Dizini doldurulmamış atıfa puan verme. Aynı yayının tekrarlayan kayıtlarını (ön baskı ve dergi sürümü, kitap ve bölümü) tekle.
6. Rapor: toplam, öz atıf, şüpheli, ortak yazar, diğer; yayına ve yıla göre; en çok atıf yapan dergiler. `--baglam` ile atıf cümlelerini okuyup kullanıcının çalışmasının ne için kullanıldığını 3-5 maddede özetle (yöntem, bulgu, arka plan, eleştiri), her maddeye bir atıf göster. Amaç etiketleri otomatiktir ve cümlesi bulunan atıf çoğu zaman azınlıktadır; oranı yaz.

## cv

Türkçe YÖK biçimi, akademik CV veya kısa biyografi hangisi sorusu cevapsızsa akademik CV. Sıra: kimlik ve iletişim, eğitim, görevler, yayınlar (türüne göre, tam künye, DOI), projeler (rol, kurum, yıl), ödüller, davetli konuşmalar, dersler, danışmanlıklar, hizmet (hakemlik, kurul), üyelikler. Araştırma ağırlıklı başvuruda yayın ve proje, öğretim ağırlıklıda ders ve danışmanlık öne gelir. T.C. kimlik no, doğum yeri, medeni hal yazma (form istemiyorsa). Yayın durumunu doğru yaz: yayımlandı, kabul edildi, hakemde. Word çıktısı.

## araştırma özeti, öğretim felsefesi, başvuru mektubu

**Araştırma özeti (1-3 sayfa):** ana soru tek cümle ve neden önemli; 2-4 araştırma hattı (soru, yaklaşım, bulgu ve kendi yayını, katkı); süren iş; 3-5 yıllık plan (somut projeler, kaynak, fon, başvurulan bölüme uyum). Kullanıcının yayınlarını okumadan yazma.
**Öğretim felsefesi (1-2 sayfa):** her ilke gerçek bir dersten örnekle ve öğrenmenin nasıl ölçüldüğüyle.
**Başvuru mektubu (1 sayfa):** ilanın her koşuluna karşılık gelen kanıt.

## referans mektubu

1. Mektubu yazan kullanıcıdır. Tek seferde sor: kişi, ne kadar süredir ve hangi sıfatla tanıyor, hangi başvuru, 2-3 somut olay veya iş, karşılaştırma yapacaksa kaç kişi içinde, zayıf yan, adayın izni ve verdiği belgeler. Olumlu yazamayacağını söylüyorsa mektup yerine nazik ret öner.
2. Yaz (en çok 1-1,5 sayfa): ilişki ve süre; en güçlü 2-3 özellik, her biri verilen bir olayla; başvuruya uygunluk; dürüst karşılaştırma; iletişim. Yalnızca verilen bilgiler. Sağlık, aile, hamilelik, inanç, köken gibi bilgileri yazma. Kadın ve erkek adaylarda aynı ölçüt: "nazik, yardımsever" yerine yapılan iş.
3. `python "<skill>/scripts/iddia_denetle.py" mektup.md`; her işarette kullanıcıdan gerçek örnek iste ya da ifadeyi yumuşat.
4. Teslimde her cümlenin dayandığı bilgiyi kısa tabloyla göster; imzadan önce kullanıcının okuması gerektiğini söyle.

---
AlterLab Academic Skills paketinden (https://github.com/AlterLab-IEU/AlterLab-Academic-Skills, MIT) uyarlanıp Türkçe yeniden yazıldı; doçentlik ve teşvik betikleri ile dört veri dosyası o paketten alındı (`veri/LISANS_AlterLab.txt`). Atıf dökümü fikri nature-academic-search skill'inden (https://github.com/Yuan1z0825/nature-skills, Apache-2.0); kod alınmadı.
