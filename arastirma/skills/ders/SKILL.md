---
name: ders
description: Üniversite dersi tasarlar ve belgelerini hazırlar; ölçülebilir öğrenme çıktıları, haftalık izlence, AKTS iş yükü, sınav planı, soru ve puanlama anahtarı, rubrik, ders planı yazar, her ödev için yapay zekâ kullanım kuralı belirler, program çıktılarını MÜDEK, ABET ve AACSB ile eşler, YÖK Atlas'tan kontenjan, taban puan ve öğretim elemanı verisi çeker. Kullanıcı "ders izlencesi", "syllabus", "öğrenme çıktısı", "rubrik", "sınav hazırla", "belirtke tablosu", "derste yapay zekâ kuralı", "akreditasyon", "MÜDEK", "ABET", "YÖK Atlas", "taban puan" dediğinde kullan.
argument-hint: "[ders adı ve düzeyi | sinav | rubrik | yz-kurali | akreditasyon | yokatlas]"
---

# Ders ve program tasarımı

Girdi: $ARGUMENTS

Kullanıcıyla Türkçe konuş. `<skill>` = bu dosyanın klasörü. Yalnızca istenen bölümü yap; dosyalar `dersler/<kisa-ad>/` altına.

## Kurallar

1. Üniversitenin kendi izlence şablonu, sınav yönergesi ve ağırlıkları önceliklidir; kullanıcıdan iste, uydurma.
2. Önerilen okumalar gerçek olmalı: `python "<skill>/../makale/scripts/kaynak_dogrula.py" kaynaklar.json`.
3. Öğrenci adı, numarası, notu ve ödevi ChatGPT veya Gemini'ye gönderilmez. Not kararı öğretim elemanınındır; Claude öneri verir. Yayımlanmamış sınav sorusu için de önce sor.
4. Eksikleri tek seferde sor: düzey, öğrenci sayısı, hafta ve saat, AKTS, yüz yüze veya çevrim içi, önkoşul, programdaki yeri.

## 1. Tasarım sırası

Sondan başa: çıktı → kanıt (ölçme) → etkinlik → konu. Konu listesiyle başlama.

**Öğrenme çıktısı (4-7):** gözlenebilir tek fiil + içerik + koşul veya ölçüt. "Bilir, anlar, kavrar" yerine: hatırlama (listeler), anlama (açıklar), uygulama (hesaplar, uygular), çözümleme (karşılaştırır, ayırır), değerlendirme (eleştirir, gerekçelendirir), yaratma (tasarlar, geliştirir). Lisansüstünde ağırlık son üçünde.

**Ölçme:** `olcme.csv` (olcme, agirlik, OC1, OC2...) hazırla, `python "<skill>/scripts/matris.py" ders olcme.csv` ile denetle: ölçülmeyen çıktı ve ağırlık hatası kalmasın. İlk geri bildirim ilk dört haftada.

**İş yükü:** 1 AKTS = 25-30 saat. Ders, hazırlık, ödev, sınav saatlerini topla; yazılan AKTS ile uyuşmuyorsa söyle.

## 2. İzlence

`izlence.md` (sonra Word): künye, amaç, çıktılar, çıktı-program çıktısı ilişkisi, haftalık tablo (konu, çıktı, okuma, etkinlik, teslim), ölçme ve ağırlıklar, geç teslim ve telafi, akademik dürüstlük, yapay zekâ kuralı, engelli öğrenci desteği, iletişim, AKTS tablosu. Tarihleri akademik takvimden al; yoksa hafta numarası.

**Ders planı** istenirse: açılış sorusu, 10-15 dakikalık anlatım parçaları, aralarında öğrencinin yaptığı iş, kapanışta tek soruluk yoklama; süreler toplamı ders saatine eşit.

## 3. Sınav

1. **Belirtke tablosu:** konular × düzeyler; soru sayısı ve puan, ders saatine ve çıktı ağırlığına orantılı.
2. Sorular: her soru bir çıktıya bağlı. Çoktan seçmelide kök tek başına anlaşılır, olumsuzluk vurgulu, seçenekler aynı uzunlukta ve türde, çeldirici gerçek bir yanlıştan gelir; "hepsi" ve "hiçbiri" yok. Açık uçluda beklenen kapsam ve puan yazılı.
3. **Her soruyu kendin çöz**; sayısal olanı Python ile. Anahtarda adım adım puan ve kabul edilen seçenek yanıtlar.
4. Süre: öğretim elemanının çözme süresinin 3-4 katı. İki grup istenirse aynı güçlük.
5. Sınavdan sonra madde analizi: `python "<skill>/../olcek/scripts/olcek.py" madde` ile ayırt edicilik (öğrenci kimliği çıkarılmış veri).

## 4. Rubrik

3-6 ölçüt × 4 düzey. Her hücre gözlenebilir davranış anlatır; "iyi, çok iyi" farkı sayılmaz. Ağırlıklar toplamı 100, ölçütler çıktılara bağlı. İki örnek işte dene; iki puanlayıcı varsa uyumu `/nitel` içindeki betikle (sıralı ölçüm) bak. Öğrenciye ödevle birlikte ver.

## 5. Yapay zekâ kuralı

`<skill>/veri/yz_kurali.md`: her iş için yasak, sınırlı veya serbest. İzlencedeki her ödevin düzeyi yazılı olmalı; tabloyla ölçme listesini karşılaştır.

## 6. Akreditasyon

`<skill>/veri/akreditasyon.md`. Matris: `python "<skill>/scripts/matris.py" program matris.csv`. Güncel ölçüt metnini resmi siteden doğrulamadan rapora yazma.

## 7. YÖK Atlas

```
python "<skill>/scripts/yokatlas.py" ara --program "Endüstri Mühendisliği" --universite "Sakarya Üniversitesi" [--il ...] [--puan SAY] [--tur DEVLET] [--csv cikti.csv]
```
Adı tam yaz ("odtü" değil "orta doğu teknik"); "Eşleşen" satırını denetle. Son dört yılın kontenjan, taban puan ve sırası; yerleşen ve öğretim elemanı sayıları son yıl için. Yılı ve kaynağı yaz. Karşılaştırmada taban puan yıllar arasında doğrudan karşılaştırılamaz, başarı sırasını kullan.

---
AlterLab Academic Skills paketinden (https://github.com/AlterLab-IEU/AlterLab-Academic-Skills, MIT) uyarlanıp Türkçe yeniden yazıldı.
