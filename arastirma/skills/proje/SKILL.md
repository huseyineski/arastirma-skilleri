---
name: proje
description: TÜBİTAK 1001, 1002-A ve 3501 proje önerisini resmî başlıklarına göre bölüm bölüm taslaklar; süre, bütçe, sözcük sınırı, iş paketi ve B planı denetimi yapar, değerlendirme ölçütlerine göre eleştirir; BİDEB burs ve desteklerinden (2218, 2219, 2221, 2224-A, 2223-B, 2232, 2236) uygun olanı bulur; TÜBİTAK veri yönetim planı, Aperta yüklemesi ve yapay zekâ beyanı hazırlar. Kullanıcı "TÜBİTAK projesi", "1001", "1002", "3501", "BİDEB", "yurt dışı kongre desteği", "proje önerisi", "iş paketi", "veri yönetim planı", "Aperta" dediğinde kullan. İnsan verisi için etik kurul ve KVKK planı etik skill'indedir.
argument-hint: "[proje fikri, dosya veya program adı]"
---

# TÜBİTAK proje önerisi

Girdi: $ARGUMENTS

Kullanıcıyla Türkçe konuş. Öneri metni Türkçedir (İngilizce özet hariç). `<skill>` = bu dosyanın klasörü, `<makale>` = `<skill>/../makale`.

## Kurallar

1. **Tutar, tarih ve koşulu her seferinde canlı sayfadan doğrula.** `veri/` içindeki sayılar 2026-09-23'te okundu, her çağrıda değişir. Canlı sayfayı açamadıysan bunu söyle ve sayıyı "teyit edilmedi" diye işaretle. Çağrı takvimi ve son başvuru tarihini hafızadan verme.
2. **Gizlilik (başta bir kez söyle).** TÜBİTAK rehberi yayımlanmamış gizli fikir ve veriyi, kişisel veriyi (ekip özgeçmişleri) ve üçüncü kişilerin gizli bilgisini yapay zekâ aracına girmemeyi, önce aracın gizlilik koşullarına bakmayı ister. Kullanıcı neyi paylaşacağına kendisi karar verir; gizli ayrıntı yerine `[GİZLİ: ...]` yazılabilir. **Öneri metni ChatGPT veya Gemini'ye gönderilmez.** Kullanıcı bunu bilerek ve açıkça isterse bile önce riski söyle, yalnızca onun seçtiği bölümü gönder.
3. **Yapay zekâ kullanımı beyan edilir.** Bölüm taslağı, kod veya şekil üretmek önemli kullanımdır. PBS'deki ilgili alana araç, sürüm, aşama ve kullanımın niteliği yazılır. Taslağı kullanıcı kendi sözleriyle yeniden yazmalıdır.
4. **Değerlendirici yardım isterse yapma.** Panelist, hakem, danışman veya izleyici başkasının önerisi için yapay zekâ kullanamaz; dosyayı okuma, nedenini söyle.
5. **Uydurma.** Ön bulgu, ortak kurum, ekip, altyapı, fiyat ve kaynak ekleme; `[DOLDURULACAK: ...]`. Kaynakları `python "<makale>/scripts/kaynak_dogrula.py"` ile denetle.
6. Başvuruyu, e-imzayı ve yüklemeyi kullanıcı yapar.

## 1. Program

Bilinmesi gerekenleri tek seferde sor: unvan, doktora tarihi, kadro, daha önce alınan destek, süre, yaklaşık bütçe, amaç (proje mi, burs mu, kongre mi). `veri/ardeb.md` veya `veri/bideb.md` ile eşleştir, canlı sayfadan doğrula. Tablo: program | uygun mu | hangi koşul belirsiz | takvim | kaynak. Uygun değilse baştan söyle.

## 2. Öneri

Çalışma klasörü `projeler/<kisa-ad>/`; varsa `durum.md` dosyasından sürdür. Konu yoksa önce `/konu`. Her aşama sonunda `durum.md` dosyasını (biten aşama, bekleyen, sıradaki adım) ve süreç kaydını güncelle: `python "<skill>/../makale/scripts/surec.py" yaz --skill proje --klasor <iş klasörü> --baslik "<kısa genel başlık>" --asama "<o anki aşama>" --durum siz|devam|dis|biten --beklenen "<kullanıcıdan veya kurumdan beklenen tek cümle>" --madde "<eksik 1>" "<eksik 2>" --siradaki "<sıradaki adım>"`. Aşamalar: Program, Öneri, Panel incelemesi, Ekler. Çağrının son başvuru gününü `--son-tarih YYYY-AA-GG` ile ekle. Bu, işi Claude Lab Paneli'nin Süreçler sekmesinde gösterir. Başlığa ve maddelere öğrenci, katılımcı veya yazar adı, veri ya da metin yazma. Çıktıda kullanıcının panelde işaretlediği maddeler görünürse onları denetle. Panel bulunamazsa kayıt atlanır, işe devam et.

1. Güncel formu veya bilgi notunu programın sayfasından aç; başlıklar `veri/ardeb.md` ile farklıysa **form geçerlidir**.
2. Bir sayfalık öz: boşluk, soru, hedefler, yöntem, çıktı. Kullanıcı onaylamadan bölümlere geçme.
3. Özgün değer için literatürü gerçekten tara (`/konu` araçları, `<makale>/scripts/tr_ara.py`). "İlk kez" iddiasını sına.
4. Bölümleri formun sırasıyla `oneri.md` dosyasına yaz. Özet en son.
5. `is_paketleri.json`: `{"program": "1001", "sure_ay": 24, "butce": 2400000, "paketler": [{"no": 1, "ad": "...", "bas": 1, "bit": 8, "onem": 30, "hedef": "...", "olcut": "...", "cikti": "...", "risk": "...", "b_plani": "..."}]}`. Literatür taraması, rapor yazma, yayılım, makale yazma ve satın alma **iş paketi değildir**.
6. Bütçe tablosu: kalem | tutar | hangi iş paketi | gerekçe | fiyatın dayanağı.
7. Denetle: `python "<skill>/scripts/proje_denetle.py" oneri.md is_paketleri.json`

## 3. Panel gözüyle inceleme

Dış modele göndermeden, yazdığın metni ilk kez gören biri gibi `veri/ardeb.md` içindeki ölçütlerle değerlendir: her ölçüt için en zayıf üç nokta, metindeki yeri ve düzeltmesi. Özgün değer zayıfsa önce onu düzelt. Puan veya kabul olasılığı tahmini verme.

## 4. Ekler

- **Veri yönetim planı:** `veri/veri_plani.md`. İnsan verisi varsa önce `/etik`.
- **Etik kurul:** gerekiyorsa `/etik`; başvuruyla eş zamanlı yürütülmesini takvime koy.
- **Yapay zekâ beyanı:** "Başvurunun [bölüm] bölümlerinde [araç, sürüm] [ilk taslak / dil düzeltme / kod] için kullanılmıştır; içerik yürütücü tarafından denetlenmiş ve yeniden yazılmıştır." Son cümle yalnızca doğruysa yazılır.
- **Proje bittiğinde:** makaleleri ve veriyi Aperta'ya yükleme (`veri/veri_plani.md`).

Teslimde: dosyalar, doldurulacaklar, canlı sayfadan doğrulanan ve doğrulanamayan sayılar, en zayıf üç yer.

---
AlterLab Academic Skills paketinden (https://github.com/AlterLab-IEU/AlterLab-Academic-Skills, MIT) uyarlanıp Türkçe yeniden yazıldı.
