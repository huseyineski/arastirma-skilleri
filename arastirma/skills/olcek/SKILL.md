---
name: olcek
description: Ölçek ve anket geliştirme, uyarlama ve geçerlik-güvenirlik çalışmasını yürütür; madde yazımı ve uzman görüşü, çeviri-geri çeviri, pilot uygulama, madde analizi, Cronbach alfa ve McDonald omega, açımlayıcı ve doğrulayıcı faktör analizi, ölçme değişmezliği ve yapısal eşitlik modeli. Kullanıcı "ölçek geliştirme", "ölçek uyarlama", "anket hazırla", "madde yaz", "geçerlik güvenirlik", "Cronbach alfa", "AFA", "DFA", "faktör analizi", "ölçme değişmezliği", "yapısal eşitlik" dediğinde kullan. Gruplar arası fark ve ilişki testleri için analiz skill'i kullanılır.
argument-hint: "[kavram, ölçek veya veri dosyası]"
---

# Ölçek geliştirme, uyarlama ve doğrulama

Girdi: $ARGUMENTS

Kullanıcıyla Türkçe konuş. `<skill>` = bu dosyanın klasörü. Betik numpy, scipy ve pandas ister (bu bilgisayarda kurulu). Çalışma klasörü `olcekler/<kisa-ad>/`; varsa `durum.md` dosyasından sürdür. Her aşama sonunda `durum.md` dosyasını (biten aşama, bekleyen, sıradaki adım) ve süreç kaydını güncelle: `python "<skill>/../makale/scripts/surec.py" yaz --skill olcek --klasor <iş klasörü> --baslik "<kısa genel başlık>" --asama "<o anki aşama>" --durum siz|devam|dis|biten --beklenen "<kullanıcıdan veya kurumdan beklenen tek cümle>" --madde "<eksik 1>" "<eksik 2>" --siradaki "<sıradaki adım>"`. Aşamalar: Tasarım, İçerik, Madde analizi, AFA, DFA, Değişmezlik, Rapor. Bu, işi Claude Lab Paneli'nin Süreçler sekmesinde gösterir. Başlığa ve maddelere öğrenci, katılımcı veya yazar adı, veri ya da metin yazma. Çıktıda kullanıcının panelde işaretlediği maddeler görünürse onları denetle. Panel bulunamazsa kayıt atlanır, işe devam et.

## Kurallar

1. **Katılımcı verisi ve telifli ölçek maddeleri ChatGPT veya Gemini'ye gönderilmez.**
2. **Ölçek izni:** var olan ölçeği kullanmadan veya uyarlamadan önce sahibinin yazılı izni gerekir. İzin bilgisi yoksa `[İZİN: ...]`. Ölçeğin maddelerini hafızadan yazma; kullanıcının verdiği veya yasal olarak eriştiğin metni kullan.
3. **Karar kurallarını sonucu görmeden yaz:** faktör sayısı ölçütü, madde atma ölçütü, uyum sınırları. Her çıkarılan madde, nedeni ve sırasıyla `madde_gunlugu.md` dosyasına yazılır ve raporlanır.
4. AFA ve DFA aynı örneklemde yapılmaz. Tek veri varsa önceden rastgele ikiye bölünür veya yalnızca kurama dayalı DFA yapılır.
5. Güvenirlik geçerlik değildir. Yalnızca alfaya dayanarak "ölçek geçerlidir" yazma.
6. Betiğin çalışmadığı hiçbir sayıyı yazma.

## Önce: yeni ölçek gerekli mi?

Kavramı ölçen Türkçe ölçek var mı ara: `python "<skill>/../makale/scripts/tr_ara.py" yayin '"... ölçeği"'` ve `... tez "... ölçe"`. Sıra: uygun Türkçe ölçek varsa kullan, yabancı ölçek varsa uyarla, ikisi de yoksa geliştir. Kullanılacak ölçek de bu örneklemde yeniden sınanır.

## Aşamalar

Yazım, uyarlama ve pilot için `<skill>/veri/gelistirme.md`.

**1. Tasarım.** Kavram tanımı, alt boyutlar, benzer ama farklı kavramlar, hedef grup. Belirtke tablosu: alt boyut | gösterge | madde. Uyarlamada çeviri adımları.

**2. İçerik.** Uzman formu, madde ve ölçek kapsam geçerliği indeksi, bilişsel görüşme, küçük deneme. Etik onay (`/etik`) veri toplamadan önce alınır.

**3. Madde analizi.** Alt boyutları ayrı çalıştır:
`python "<skill>/scripts/olcek.py" madde veri.xlsx --maddeler K1-K8 --ters K3 K7 --aralik 1 5`

**4. AFA** (yeni ölçek veya yapısı belirsizse):
`python "<skill>/scripts/olcek.py" afa veri1.csv --maddeler M1-M24 --polikorik`
Faktör sayısına paralel analiz, MAP ve kurama birlikte bakarak karar ver; "özdeğer 1'den büyük" kuralını tek başına kullanma.

**5. DFA** (yeni örneklem): `model.txt` içinde her satır `Kaygi: M1, M4, M7`.
`python "<skill>/scripts/olcek.py" dfa veri2.csv --model model.txt --klasor cikti`
Ters maddeleri önce çevir. Rakip modelleri de (tek faktör, bağlantılı faktörler) sına ve hepsini yaz.

**6. Ölçme değişmezliği.** Gruplar ölçek puanıyla karşılaştırılacaksa gerekir:
`python "<skill>/scripts/olcek.py" degismezlik veri2.csv --model model.txt --grup cinsiyet`
Metrik sağlanmıyorsa ilişkiler, skaler sağlanmıyorsa ortalamalar karşılaştırılamaz. Kısmi değişmezlik: az sayıda madde `--serbest` ile bırakılır, hangileri ve nedeni yazılır.

**7. Yapısal eşitlik ve ileri konular.** `<skill>/veri/raporlama.md`.

**8. Ölçüt geçerliği.** İlgili ve ilgisiz ölçümlerle beklenen ilişkiler önceden yazılır (`/analiz`). Test-tekrar test varsa aralık ve sınıf içi korelasyon.

## Rapor

`veri/raporlama.md` kalıbıyla yöntem ve bulgu metni, tablo, son madde listesi (kaynak ve ters madde işaretli), puanlama kılavuzu ve sınırlılıklar. Betiğin NOTLAR bölümünü atlama. Makale için `/makale`.

---
AlterLab Academic Skills paketinden (https://github.com/AlterLab-IEU/AlterLab-Academic-Skills, MIT) uyarlanıp Türkçe yeniden yazıldı.
