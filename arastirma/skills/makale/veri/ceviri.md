# Makale çevirisi (Türkçe-İngilizce, iki yönde)

Amaç: hedef dilde baştan yazılmış gibi okunan, ama özgün metnin tek bir sayısını, atfını ve iddia düzeyini değiştirmeyen metin. Çeviri sırasında metni düzeltme: özgünde hata görürsen `sorular.md` dosyasına yaz, kullanıcıya sor.

## Önce sor (tek seferde)

- Hedef dergi ve İngilizcenin türü (belirtilmezse derginin kuralı, o da yoksa Amerikan).
- **Makale bu dilde veya başka dilde yayımlandı mı, bir dergide değerlendirmede mi?** Aynı makale, dili farklı olsa da aynı anda iki dergiye gönderilmez. Yayımlanmış makalenin çevirisi ikincil yayındır: iki editörün onayı, ilk yayına atıf ve bunun yazıda açıkça belirtilmesi gerekir ([ICMJE, Overlapping Publications](https://www.icmje.org/recommendations/browse/publishing-and-editorial-issues/overlapping-publications.html); tıp dergileri için yazılmıştır, derginin kendi kuralına da bak). Yayımlanan metnin telifi yayıncıda olabilir. Kullanıcı onayları almadıysa çeviriyi yine yapabilirsin ama bunu teslimde yaz.
- Anlam denetimi için metni ChatGPT veya Gemini'ye gönderme izni (`proje.json` kuralı aynen geçerli). Katılımcı alıntıları varsa bu bölümler dış modele gönderilmez.

## Adımlar

1. **Klasör.** `ceviri/` içinde `ozgun.md` (Word için `python "<skill>/../konu/scripts/dosya_oku.py" dosya.docx --cikti ozgun.md`, PDF için Read). Word'den gelen metinde paragraflar arasında boş satır, başlıklarda `#`, tablolarda `|` olmasını sağla; içeriğe dokunma. Dipnot, denklem ve resim içindeki yazıyı ayrıca kontrol et.
2. **Sözlük, çeviriden önce.** `sozluk.csv` (`ozgun,ceviri,not`; birden çok karşılık `|` ile): anahtar kavramlar, değişken ve grup adları, ölçekler, yöntem terimleri, kurum adları ve kısaltmaları. Karşılığı alandaki yayınlardan bul, notuna nereden bulduğunu yaz. Emin olmadığını seçenekleriyle kullanıcıya sor.
   - Ölçek: Türkçeye uyarlanmışsa özgün İngilizce adı ve özgün kaynağı kullanılır, yeniden çevrilmez.
   - Kurum: kendi İngilizce sayfasındaki ad.
3. **Çeviri**, bölüm bölüm, `ceviri.md`. Başlık, paragraf, liste ve tablo sayısını koru; paragraf birleştirme. `[@id]` atıfları ve `[EKSİK: ...]` notları aynen kalır.
4. **Sayı ve atıf denetimi:**
   `python "<skill>/scripts/ceviri_denetle.py" ozgun.md ceviri.md --yon tr-en --sozluk sozluk.csv --cikti ceviri_denetimi.md`
   Her farkı düzelt veya neden doğru olduğunu yaz, yeniden çalıştır. "Fark bulunmadı" sayıların doğru cümlede olduğunu göstermez.
5. **Anlam denetimi.** `denetim_girdi.md`: özgün, çeviri, sözlük. İzin varsa `danis.py chatgpt --proje . --istem "<skill>/istemler/ceviri_denetim.md" --dosya denetim_girdi.md --cikti anlam_denetimi.md`. İzin yoksa veya model hazır değilse aynı istemi yeni bir Sonnet alt ajanına (Agent, `model: "sonnet"`; açılmazsa modeli belirtmeden) ver ve bunun başka bir şirketin modeli olmadığını söyle. Uzun metni bölüm bölüm gönder. Her bulguyu özgün cümleye bakarak kabul veya reddet; düzeltmeden sonra 4. adımı yinele.
6. **Word.** docx skill'i ile `makale_en.docx` veya `makale_tr.docx`; istenirse yan yana iki sütunlu `karsilastirma.docx` (yazarın okuması için). Word'deki canlı Zotero atıfları bu yolla korunmaz, düz metne dönüşür; baştan söyle.

## Türkçeden İngilizceye

| Türkçe | İngilizce |
|---|---|
| 3,45 · 1.250 · %25 · p < ,05 | 3.45 · 1,250 · 25% · p < .05 (APA 7; dergi 0.05 isteyebilir) |
| Ort., SS, sd, GA | M, SD, df, CI |
| vd., ayraçta `&`, cümlede "ve" | et al., `&`, "and" |
| s. / ss., t.y., aktaran | p. / pp., n.d., as cited in |
| Tablo, Şekil, Ek | Table, Figure, Appendix |

- "Anlamlı" istatistikse "significant", değilse "meaningful". "Etkilemektedir" özgün desen nedenselliği taşımıyorsa bunu çeviride sessizce yumuşatma: `sorular.md`.
- Öznesiz cümlede kimin yaptığı belirsizse özne uydurma.
- Uzun Türkçe cümle bölünebilir, paragraf bölünmez. "-mIştIr" yığını yerine yöntem ve bulgularda geçmiş zaman.
- Kişi adlarında Türkçe harfler korunur. Türkçede "o" cinsiyetsizdir: kişinin cinsiyeti metinde yoksa "they".
- **Kaynakça çevrilmez.** APA 7'de Türkçe eserin başlığı aynen yazılır, ardından köşeli ayraçta İngilizcesi: `Öğretmen tükenmişliği [Teacher burnout]`. Derginin verdiği İngilizce başlık varsa o kullanılır.
- **Doğrudan alıntı:** özgünü İngilizce olan alıntı geri çevrilmez, kaynağın kendisinden sayfasıyla alınır; bulunamazsa `[EKSİK: özgün alıntı]`. Türkçe kaynaktan veya katılımcıdan alıntı yazarın çevirisi olarak belirtilir.

## İngilizceden Türkçeye

Yukarıdakinin tersi ve `veri/turkce_yazim.md`. Yerleşik Türkçe terim varsa o; ilk geçişte ayraçta İngilizcesi yazılabilir. Ondalık ayırıcı derginin kuralına göre bütün metinde tek biçimdir. Başkasının makalesini çevirip yayımlamak için telif sahibinin izni gerekir.

## Teslim

Dosyalar, sözlükte kullanıcının onaylaması gereken terimler, `sorular.md`, denetimde kalan farklar, anlam denetimini gerçekten hangi modelin yaptığı. Yazar metni baştan sona okumadan gönderilmez. Yapay zekâ ile çeviri beyan edilir (`veri/yz_beyani.md`; derginin kuralına bak).

---
Terim belirsizliğini işaretleme ve sayı, atıf, etiket koruma fikri K-Dense BYOK çeviri iş akışından (https://github.com/K-Dense-AI/k-dense-byok, MIT, © K-Dense Inc.); metin ve betik yeniden yazıldı.
