# TÜBİTAK veri yönetim planı ve Aperta

Okuma tarihi 2026-09-23. ARDEB başvurusunda PBS'ye yüklenir. Güncel form: 1001 sayfasındaki "Veri Yönetim Planı" bağlantısı (son görülen: https://tubitak.gov.tr/sites/default/files/2024-04/veri_yonetim_plani.docx).

## Beş soru

1. **Hangi veriler kullanılacak veya üretilecek?** Tür, biçim (CSV, TXT, TIFF), tahminî boyut, klasör ve dosya adlandırma, üst veri standardı, dışarıdan alınan veri.
2. **Paylaşıma ve yeniden kullanıma uygun mu? (Evet/Hayır)** Evet: nasıl bulunacak, koşullar, ne zaman. Hayır: gerekçe yaz ve yalnızca 5'i yanıtla.
3. **Araştırma sürerken nerede saklanacak?** Süre, yedekleme sıklığı ve biçimi, sorumlu kişi.
4. **Bittikten sonra uzun süre nasıl saklanacak ve paylaşılacak?** Depo (Aperta önerilir), erişim, süre. Gelişme ve sonuç raporunda güncellenebilir.
5. **Diğer:** etik kurul, KVKK, anonimleştirme, veri sahibi, lisans, şifreleme, patent veya dergi ambargosu nedeniyle gecikme.

İnsan verisi varsa 5. sorunun içeriği `/etik` skill'inin KVKK planından alınır; ikisi çelişmemeli.

## Açık Bilim Politikasının zorunlu kıldıkları

- TÜBİTAK desteğiyle (burs ve teşvik dahil) üretilen hakemli makalenin **kabul edilmiş sürümü, kabul edilir edilmez** Aperta'ya yüklenir; üst veri hemen açıktır (İlke 1).
- Tam metin en geç yayımdan **6 ay** (fen, teknoloji, mühendislik, matematik) veya **12 ay** (sosyal ve beşerî) sonra açılır (İlke 2). Derginin ambargosu daha uzunsa telif formunu imzalamadan söyle.
- Kapalı kalacak veri için gerekçe: kişisel veri, ticari, güvenlik, etik; kim nasıl isteyebilir (İlke 6).

## Aperta yüklemesi (https://aperta.ulakbim.gov.tr, kullanıcı yapar)

- [ ] Tür: makale veya veri seti
- [ ] Dosya: hakemden geçmiş yazar sürümü (yayıncının PDF'i ancak izin varsa)
- [ ] Başlık, yazarlar, ORCID, tarih, dil, özet, anahtar kelimeler
- [ ] TÜBİTAK proje numarası
- [ ] Lisans ve erişim: açık / ambargolu (bitiş tarihi yayım tarihinden hesaplanır) / kısıtlı
- [ ] DOI'yi (10.48623/...) sonuç raporuna yaz; yeni sürüm için yeni kayıt değil yeni sürüm aç

Kaydın durumunu denetleme: `https://aperta.ulakbim.gov.tr/api/records?q="başlık sözcükleri"&size=5`

---
AlterLab Academic Skills paketinden (https://github.com/AlterLab-IEU/AlterLab-Academic-Skills, MIT) uyarlanıp Türkçe yeniden yazıldı.
