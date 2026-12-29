# Örneklem büyüklüğü

Betik: `python "<makale>/scripts/orneklem.py" <test> ...` (testler ve seçenekler dosyanın başında). Ağa çıkmaz.

1. **Hipotezi ve çözümlemeyi önce yaz.** Hesap, gerçekten yapılacak testle yapılır. Birincil sonuç birden çoksa `--test-sayisi`.
2. **Etki büyüklüğünün dayanağını göster.** Sıra: anlamlı sayılacak en küçük etki; aynı ölçek ve grupla yapılmış önceki çalışma veya meta-analiz (DOI, doğrulanmış); en son çare genel eşikler (d 0,2/0,5/0,8), böyleyse açıkça yaz. Küçük pilotun ve tek yayının etkisi çoğu zaman şişkindir; onu tek değer olarak kullanma.
3. **Tek sayı verme.** En az üç etki değeriyle çalıştır, tabloyu kullanıcıya göster. Hangi satırı seçtiğini gerekçelendir.
4. **Düzeltmeler:** beklenen kayıp (`--kayip`); sınıf veya okul atanıyorsa `--kume` ve `--icc` (ICC için önceki çalışma bul, uydurma); ön test eş değişkense `--on-test-r`.
5. **Örneklem sabitse** `--n` ile saptanabilir en küçük etkiyi hesapla ve bunun alanda anlamlı olup olmadığını tartış. Çalışma bittikten sonra "gözlenen güç" hesaplama.
6. **Amaç oran kestirmekse** (yaygınlık anketi) `anket`. Kolayda örneklemde hata payı yazılmaz.
7. **Betikte olmayanlar:** karma model, aracılık, düzenleyicilik, YEM, lojistik regresyon, sağkalım, eşdeğerlik. Bunlarda planlanan modelle benzetim yaz (en az 1000 tekrar, tohum ve Monte Carlo hatası yazılır) ve kodu `analiz/` altına koy; başka testin sonucunu onun yerine kullanma. Nitel çalışmada güç hesabı yapılmaz; doygunluk veya bilgi gücü gerekçesi yazılır.

Yöntem bölümünde yaz: test, iki yönlü alfa, güç, etki büyüklüğü ve kaynağı, düzeltmeler, çözümlenecek ve toplanacak sayı, yazılım ("Python betiği, merkezi olmayan F dağılımı"). Kullanıcıya kritik bir başvuruda (etik kurul, proje) sonucu G*Power ile de doğrulamasını öner.

---
Etki dayanağı sırası, duyarlılık tablosu ve düzeltme listesi fikirleri K-Dense Scientific Agent Skills paketinden (https://github.com/K-Dense-AI/scientific-agent-skills, MIT, © 2025 K-Dense Inc.) uyarlanıp yeniden yazıldı.
