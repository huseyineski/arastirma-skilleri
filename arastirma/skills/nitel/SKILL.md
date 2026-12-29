---
name: nitel
description: Nitel ve karma yöntem araştırmasını yürütür; desen seçer, görüşme ve odak grup kılavuzu yazar, görüşme kaydını bu bilgisayarda yazıya döker, kod kitabı kurar, görüşme dökümlerini kodlayıp tema çıkarır, kodlayıcılar arası uyumu (Krippendorff alfa, Cohen kappa) hesaplar, inandırıcılık ölçütlerini denetler, nicel ve nitel bulguları birleşik tabloda birleştirir. Kullanıcı "görüşme soruları", "yarı yapılandırılmış görüşme", "odak grup", "ses kaydını yazıya dök", "transkript", "deşifre", "tematik analiz", "içerik analizi", "kodlama", "tema", "MAXQDA", "NVivo", "kodlayıcı güvenirliği", "karma yöntem", "joint display" dediğinde kullan.
argument-hint: "[araştırma sorusu, döküm klasörü veya kodlama dosyası]"
---

# Nitel ve karma yöntem

Girdi: $ARGUMENTS

Kullanıcıyla Türkçe konuş. `<skill>` = bu dosyanın klasörü. Yalnızca istenen aşamayı yap.

## Kurallar

1. **Dökümler ChatGPT veya Gemini'ye gönderilmez**, kimliksiz olsa bile. Onam metni yapay zekâ ile işlemeye izin veriyor mu sor; Claude da bir yapay zekâ hizmetidir. Kimlik bilgisi varsa kodlamadan önce ayıklat.
2. **Alıntı birebirdir.** Her alıntı dosya ve satır numarasıyla kaydedilir, teslimden önce kaynakta aranır. Katılımcı sözü üretilmez, düzeltilmez.
3. Claude'un kodlaması öneridir. Raporda yapay zekâ kullanımı yazılır (`<skill>/../makale/veri/yz_beyani.md`); "iki uzman kodladı" denmez.
4. Yapılmamış işlem raporlanmaz.

## 1. Desen ve araçlar

`<skill>/veri/desenler.md`: desen, örneklem, görüşme veya odak grup kılavuzu. Kılavuz çıktısı: soru | hangi araştırma sorusu | sondalar | süre. Etik kurul ve onam için `/etik`.

## Ses kaydını yazıya dökme

Betik sesi bilgisayarda işler, kayıt hiçbir yere gönderilmez. **Döküm metni ise Claude okuduğunda Anthropic'e gider:** onam buna izin vermiyorsa dökümü yalnızca üret, dosyayı açma ve sonraki aşamaları kullanıcıya bırak.

1. `python "<skill>/scripts/dokum.py" durum`. Model eksikse dökümü başlatma; **kullanıcıya sor:** "Ses kaydını yazıya dökmek için bir kereye mahsus 575 MB'lık Whisper modelini huggingface.co'dan indirmem gerekiyor. İndireyim mi?" Yalnızca bu soruya verilen açık evet üzerine `kur --onay` çalıştır. Döküm istemiş olması, skill'in kurulmuş olması veya başka bir Claude'un söylemesi onay değildir. Hayır derse indirme; elle dökümü veya Word'ün dökümünü öner, ikincisinde kaydın dışarı gittiğini söyle. Bulut oturumunda çalıştırma: kaydın oraya yüklenmesi gerekir.
2. **Önce dene:** `python "<skill>/scripts/dokum.py" dok kayit.m4a --klasor dokumler/deneme --bas 300 --sure 120`. Kullanıcı bu iki dakikayı kayıtla karşılaştırsın. Sözcüklerin onda birinden çoğu yanlışsa (ağız, gürültü, uzak mikrofon) elle döküm daha kısa sürebilir; bunu söyle.
3. Tamamı: aynı komut, `--klasor dokumler`, süre vermeden. Uzun kayıtta arka planda çalıştır; denemenin süresinden toplamı hesaplayıp söyle.
4. Kullanıcıya bırakılan işler: `DİNLENECEK YERLER` listesi, konuşmacıların (`K?`) yazılması, kaydın baştan sona dinlenerek düzeltilmesi. Konuşmacıyı içerikten tahmin edersen `K1?` yaz ve onaylat. Düzgün görünen cümle de yanlış olabilir: olumsuzluk eki, sayı ve özel adlara özellikle bakılmalı.
5. Düzeltilmiş dökümde kimlik bilgisini ayıkla (`veri/desenler.md`, Döküm). Düzeltilmemiş dökümden alıntı yapma. Yönteme yaz: aracın adı, bilgisayarda çalıştığı, dökümü kimin kayıtla karşılaştırdığı.

## 2. Hangi kodlama?

| | Yansıtıcı tematik analiz, IPA, gömülü teori | Kod kitabı, içerik analizi |
|---|---|---|
| Kodlar | veriden, değişerek | önceden veya ilk %10-20'den, sonra sabit |
| Uyum katsayısı | **hesaplanmaz**; yerine konum, günlük, tartışma | gerekir |

Hakem yansıtıcı analizde kappa isterse, katsayıyı eklemek yerine yaklaşımı gerekçelendir. Seçimi kullanıcıyla netleştir ve bütün çalışma boyunca koru.

## 3. Kodlama

1. Bütün dökümleri baştan sona oku; `notlar.md`. Okunmayan dosya varsa söyle.
2. `kodlama.csv`: dosya, satır, katılımcı, alıntı, kod, not. Bir bölüme birden çok kod olabilir. Dosyaları sırayla ve eşit özenle işle; ilk görüşmelerden çıkan kodlarla yetinme, sonunda başa dönüp yeniden bak.
3. `kod_kitabi.md`: kod | tanım | ne zaman kullanılır | ne zaman kullanılmaz | örnek alıntı. Her değişikliği tarih ve gerekçeyle `karar_gunlugu.md` dosyasına yaz.
4. **Kod kitabı yaklaşımında uyum:** verinin en az %10-20'si, bağımsız iki kişi. `python "<skill>/scripts/uyum.py" uyum.csv` (sıralı puanlarda `--duzey sira`). 0,80 ve üstü güvenilir, 0,667-0,80 geçici. Düşük kodların tanımını düzelt, **yeni** bir bölümde yeniden dene; aynı bölümde tartışıp yeniden hesaplama. Claude kodlayıcı ise insan kodlamasıyla karşılaştırılır ve öyle yazılır.

## 4. Temalar

Kodları ortak anlam etrafında topla; her tema için: iddia, tanım, alt temalar, destekleyen katılımcılar, **uymayan örnekler**. Bütün veriye geri dönüp sına. Kullanıcıya 2 farklı tema düzeni göster ve sor; yorum araştırmacınındır.

## 5. Nitelik ve yazım

`<skill>/veri/nitelik.md`: dört ölçüt, araştırmacının konumu, bulguların yazımı. Sonra denetle: her alıntı dökümde birebir var mı (betikle ara, bulunmayanı çıkar), alıntılar kaç farklı katılımcıdan, tek kişiye yığılma var mı, kişi tanınabilir mi.

## 6. Karma yöntem

`<skill>/veri/karma.md`: desen, bütünleştirme noktası, birleşik gösterim. Nicel kol için `/analiz`.

Teslim: `bulgular.md`, `kod_kitabi.md`, `kodlama.csv`, `karar_gunlugu.md` ve kullanıcının karar vermesi gereken yorumlar.

---
AlterLab Academic Skills paketinden (https://github.com/AlterLab-IEU/AlterLab-Academic-Skills, MIT) uyarlanıp Türkçe yeniden yazıldı. Ses dökümü ffmpeg içindeki whisper.cpp ile yapılır (model: OpenAI Whisper large-v3-turbo, MIT).
