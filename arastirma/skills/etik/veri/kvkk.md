# KVKK'ya uygun veri yönetim planı

Dayanak: 6698 sayılı Kanun, 7499 sayılı Kanunla değişik hâli (RG 12/3/2024, 32487; yürürlük 1/6/2024). Madde metinlerini teslimden önce mevzuat.gov.tr'den denetle. Yüksek riskli işlemede üniversitenin KVKK birimine danışılmasını öner.

## Altı karar

1. **Hukuki dayanak (m. 5, 6).** KVKK'da GDPR'deki gibi ayrı bir "bilimsel araştırma" dayanağı yoktur. Olağan yol **açık rıza**dır; başka dayanak kullanılacaksa m. 5/2'deki şıkkı yaz. Sağlık, genetik, biyometrik, din, etnik köken, sendika üyeliği gibi veriler özel niteliklidir (m. 6): ayrı dayanak ve Kurulun istediği yeterli önlemler gerekir.
2. **Anonimleştirme (m. 28/1-b).** Araştırma, planlama ve istatistik için **anonim hâle getirilmiş** veri Kanun kapsamı dışındadır. Anonimleşene kadar ham veri kapsam içindedir. m. 28/1-c bilimsel amaçla işlemeyi sınırlı koşullarla dışarıda bırakır; buna dayanmadan önce hukuk birimine sor.
3. **Saklama ve imha (m. 7).** Her veri türü için süre, tetikleyen olay ve yöntem (silme, yok etme, anonimleştirme).
4. **Başvuru (m. 13).** İletişim noktası; en geç **30 gün** içinde yanıt.
5. **Yurt dışına aktarım (m. 9).** Google Forms, yurt dışındaki bulut ve yapay zekâ hizmetleri buna girer. Yeterlilik kararı veya standart sözleşme gibi güvence gerekir; standart sözleşme imzadan sonra **beş iş günü** içinde Kurula bildirilir. Açık rıza yalnızca arızi aktarımda dayanaktır, düzenli veri akışını karşılamaz. En kolay yol: yurt içi sunucu veya aktarmadan önce anonimleştirme.
6. **VERBİS (m. 16).** Kayıt yükümlüsü kurumdur; üniversitenin durumunu sor ve yaz.

Kod ad (takma ad) anonimlik değildir: anahtar duruyorsa veri kişiseldir. Para cezası tutarı yazma, her yıl değişir.

## Anonimleştirme

| Yöntem | Örnek |
|---|---|
| Çıkarma | ad, T.C. kimlik no, telefon, e-posta, IP adresi, yüz ve ses |
| Genelleştirme | yaş yerine yaş aralığı, ilçe yerine il veya bölge |
| k-anonimlik | yaş + cinsiyet + branş + il birleşimi en az k kişide (sık kullanılan 5) |
| Bastırma | tek kalan kaydı veya değeri çıkarma, sayısını yazma |
| Gürültü, toplulaştırma | sayısal alana küçük rastgele değer; yalnızca grup sonucu |

Denetim: doğrudan tanımlayıcı kalmadı; anahtar yok edildi; birleşince tek kalan kişi yok; sosyal medya veya kurum listesiyle eşleştirilemez; nitel alıntılarda kişi, okul ve olay tanınmıyor. Biri sağlanmıyorsa "anonim" yazma.

## Planın başlıkları

1. Proje, sorumlu, kurum (veri sorumlusu kim)
2. Veri tablosu: tür | kişisel / özel nitelikli / anonim | nasıl toplanır | nerede | kim erişir
3. Hukuki dayanak
4. Aydınlatma ve açık rıza nasıl alınır, geri çekme
5. Güvenlik: şifreleme, yetki, yedek, anahtarın ayrı tutulması
6. Anonimleştirme yöntemi ve denetimi
7. Saklama süresi ve imha
8. Yurt içi ve yurt dışı aktarım
9. Başvuru yolu
10. VERBİS durumu
11. Veri paylaşımı ve depo

**Aydınlatma metni (m. 10):** veri sorumlusunun kimliği, işleme amacı, kime ve neden aktarılacağı, toplama yöntemi ve hukuki sebep, m. 11'deki haklar. Rıza cümlesi ayrı yazılır, belirli konuya ilişkin ve özgür olmalıdır.

TÜBİTAK projesinde ayrıca TÜBİTAK biçiminde veri yönetim planı istenir: `/proje`.

---
AlterLab Academic Skills paketinden (https://github.com/AlterLab-IEU/AlterLab-Academic-Skills, MIT) uyarlanıp Türkçe yeniden yazıldı.
