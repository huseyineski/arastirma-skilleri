# Raporlama kılavuzları ve istatistik kontrol listesi

Kılavuzların tam ve güncel maddeleri https://www.equator-network.org adresindedir. Aşağıdaki tablo yalnızca doğru kılavuzu seçmek içindir: kullanmadan önce güncel sürümü oradan aç, maddeleri hafızadan doldurma. Hedef derginin istediği kılavuz farklıysa o geçerlidir.

| Araştırma türü | Kılavuz |
|---|---|
| Anket, kesitsel, kohort, olgu-kontrol | STROBE; anket çalışmasında ayrıca CROSS |
| Randomize deney | CONSORT |
| Randomize olmayan müdahale | TREND (davranış ve halk sağlığı müdahaleleri); diğerlerinde türe özgü kılavuzu ara, kendiliğinden STROBE seçme |
| Görüşme, odak grup | COREQ |
| Diğer nitel desenler | SRQR |
| Karma yöntem | GRAMMS |
| Sistematik derleme, meta-analiz | PRISMA; kapsam derlemesinde PRISMA-ScR; ağ meta-analizinde PRISMA-NMA |
| Tanı doğruluğu | STARD |
| Tahmin modeli (istatistik veya makine öğrenmesi) | TRIPOD+AI |
| Olgu sunumu | CARE |
| Hayvan deneyi | ARRIVE |
| Kalite iyileştirme | SQUIRE |
| Ekonomik değerlendirme | CHEERS |

Sağlık dışı alanlarda (eğitim, mühendislik) dergi kılavuz istemeyebilir. O zaman en yakın kılavuzu eksik bilgi bulmak için kullan, metinde "uyuldu" diye yazma. Mühendislik ve bilgisayar çalışmalarında ayrıca: veri kümesi ve bölünmesi, karşılaştırılan yöntemlerin aynı koşulda çalıştırılması, tekrar sayısı ve yayılım, donanım ve sürüm, kod ve veri erişimi.

## Ön kayıt

| Çalışma | Ön kayıt |
|---|---|
| Klinik deney | Zorunlu; ilk katılımcıdan önce |
| Sistematik derleme | Beklenir (sağlıkta PROSPERO, diğer alanlarda OSF) |
| Hipotez sınayan deney veya anket | Önerilir (OSF, AsPredicted); veri toplanmadan veya bakılmadan önce |
| Var olan veriyle hipotez sınama | Önerilir; veriye ne kadar bakıldığı açıkça yazılır |
| Keşfedici, nitel, kuramsal | Gerekmez; keşfedici olduğu yazılır |

Geriye dönük kayıt, ön kayıt gibi sunulmaz.

## İstatistik (nicel çalışmada her biri için: var / yok / uygulanamaz)

1. Toplam ve grup örneklem sayıları; başlangıçtan analize kayıplar ve nedeni.
2. Sürekli değişkenlerde ortalama ve standart sapma (veya ortanca ve çeyrekler açıklığı); kategoriklerde sayı ve yüzde.
3. Her test için: testin adı, istatistik, serbestlik derecesi, kesin p değeri. `p = .000` yazılmaz, `p < .001` yazılır.
4. Etki büyüklüğü ve %95 güven aralığı; büyüklüğün alandaki anlamı.
5. Örneklem büyüklüğünün gerekçesi. Sonradan hesaplanan "gözlenen güç" kanıt sayılmaz; saptanabilir en küçük etki yazılabilir.
6. Eksik verinin miktarı, olası nedeni ve nasıl ele alındığı.
7. Varsayımların denetimi; iç içe veri (öğrenci-sınıf gibi) bağımsızmış gibi çözümlenmemiş.
8. Çoklu karşılaştırma düzeltmesi veya neden yapılmadığı.
9. Ölçeklerde geçerlik ve bu örneklemdeki güvenirlik.
10. Yapılan bütün analizler, anlamsız çıkanlar dahil; önceden planlanan ile sonradan yapılan ayrılmış.
11. Yazılım ve sürümü.
