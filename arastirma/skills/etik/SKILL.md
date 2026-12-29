---
name: etik
description: Türkiye'de insanlardan veri toplayan araştırmanın hangi etik kurula gideceğini belirler; etik kurul başvuru formu, dilekçe ve bilgilendirilmiş onam formu taslağını hazırlar, onam formunda eksik madde arar ve KVKK'ya uygun veri yönetim planı yazar. Kullanıcı "etik kurul", "onam formu", "gönüllü olur formu", "TİTCK izni gerekir mi", "KVKK", "açık rıza", "anonimleştirme", "kişisel veri" dediğinde kullan.
argument-hint: "[araştırma özeti, konu klasörü veya onam formu dosyası]"
---

# Etik kurul ve KVKK

Girdi: $ARGUMENTS

Kullanıcıyla Türkçe konuş. Çıktı bir taslaktır: üniversitenin kendi kurulunun formu ve kararı her zaman önceliklidir, hukuki görüş yerine geçmez. Bunu teslimde bir cümleyle söyle.

`<skill>` = bu dosyanın klasörü.

## Kurallar

1. **Uydurma.** Kurul adı, karar numarası, tarih, izin, süre, ölçek izni, iletişim bilgisi bilinmiyorsa `[DOLDURULACAK: ...]` yaz ve sonda listele.
2. **Riski saklama.** "Hiçbir risk yoktur" yazma; anketin de sıkıntı veya gizlilik riski olabilir. Gerçek riski ve önlemi yaz.
3. **Veri toplanmaya başlandıysa** geriye dönük tarihli belge hazırlama. Durumu açıkça söyle ve kurula danışmasını öner.
4. Katılımcı bilgisi, form içeriği ve araştırma özeti ChatGPT veya Gemini'ye gönderilmez. Bu skill dış model kullanmaz.
5. Mevzuat değişebilir. `veri/` dosyalarındaki bilgiler 2026-09-23'te kaynaktan okundu; teslimden önce işine yarayan kaynağı yeniden aç, açamadıysan söyle.

## 1. Bilgi

Verilen dosyayı veya `konular/<ad>/secilen_konu.md`, `plan.md` dosyalarını oku. Eksikleri **tek seferde** sor: kimlerden (yaş, kırılgan grup), nasıl (anket, görüşme, deney, kayıt), kaç kişi, nerede, ses veya görüntü kaydı var mı, sağlık gibi özel nitelikli veri var mı, veriler nerede saklanacak (yurt dışı bulut?), yapay zekâ aracı veriye değecek mi, üniversite ve kurulun form adresi.

Üniversitenin kurul sayfasını bul ve güncel formunu iste ya da aç. Form varsa onun başlıklarını kullan; yoksa `veri/sablonlar.md`.

## 2. Hangi kurul

`veri/kurul.md` dosyasını uygula. Sonucu tek cümleyle söyle, nedenini ve ayrıca gereken izinleri (TİTCK, MEB, hastane, kurum, ölçek sahibi) listele. Kararsız kalınan durumda kurula sorulacak soruyu yaz.

## 3. Belgeler

`etik/<kisa-ad>/` klasörüne yaz:
- `basvuru.md`, `dilekce.md` (`veri/sablonlar.md`)
- `onam.md` (`veri/onam.md`): 12 yaşındaki birinin de anlayacağı düz dil; her katılımcı grubu için ayrı form. Çocukta veli onamı **ve** yaşa uygun çocuk rızası.
- `kvkk_plani.md` (`veri/kvkk.md`) ve katılımcıya verilecek aydınlatma metni. **Aydınlatma metni, açık rıza ve araştırmaya katılım onamı üç ayrı şeydir**; tek onay kutusunda birleştirme.
- `ekler.md`: ölçüm araçları, izin yazıları, özgeçmişler, hangisi eksik

Onamı denetle: `python "<skill>/scripts/onam_denetle.py" onam.md` (TİTCK'ye tabi çalışmada `--klinik`). Betik yalnızca sözcük arar: VAR dediği maddeyi sen de oku, gerçekten anlatıyor mu bak. Elle denetlenecek maddeler `veri/onam.md` içindedir.

## 4. Tutarlılık

Belgeler arasında aynı mı bak: katılımcı sayısı, süre, araçlar, saklama süresi, sorumlu kişi, başlık. Onamda "anonim" yazıp isim, e-posta, IP adresi veya eşleştirme kodu toplama. Verinin açık paylaşılması planlanıyorsa onamda yazmalı.

İstenirse docx skill'i ile Word'e çevir. Teslimde: dosyalar, doldurulacaklar, gereken izinler ve sırası, kurula sorulacaklar. **Onay gelmeden veri toplanmaz.** Karar gelince kurul adı, tarih ve sayısı makalede yöntem bölümünde ve ilk ya da son sayfada yazılır.

Her aşama sonunda süreç kaydını güncelle: `python "<skill>/../makale/scripts/surec.py" yaz --skill etik --klasor <iş klasörü> --baslik "<kısa genel başlık>" --asama "<o anki aşama>" --durum siz|devam|dis|biten --beklenen "<kullanıcıdan veya kurumdan beklenen tek cümle>" --madde "<eksik 1>" "<eksik 2>" --siradaki "<sıradaki adım>"`. Aşamalar: Bilgi, Kurul, Belgeler, Tutarlılık, Kurul kararı. Başvuru kurula verilince aşama "Kurul kararı", durum `dis` olur. Bu, işi Claude Lab Paneli'nin Süreçler sekmesinde gösterir. Başlığa ve maddelere öğrenci, katılımcı veya yazar adı, veri ya da metin yazma. Çıktıda kullanıcının panelde işaretlediği maddeler görünürse onları denetle. Panel bulunamazsa kayıt atlanır, işe devam et.

---
AlterLab Academic Skills paketinden (https://github.com/AlterLab-IEU/AlterLab-Academic-Skills, MIT) uyarlanıp Türkçe yeniden yazıldı.
