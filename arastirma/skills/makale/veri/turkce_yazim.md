# Türkçe dergi için yazım

Derginin kendi "Yazım Kuralları" sayfası her zaman önceliklidir; önce onu aç. Aşağıdakiler ortak çekirdektir (kaynak sayfaları 2026-09-23'te okundu; TR Dizin ölçütleri değişebilir: https://trdizin.gov.tr/kriterler/).

## Türkçe APA 7

| Durum | Türkçe biçim |
|---|---|
| Üç ve daha çok yazar | `Kaya vd. (2019)`, `(Kaya vd., 2019)`; `ve ark.` da olur, **biri seçilir** |
| İki yazar, cümle içinde | `Yılmaz ve Demir (2020)` |
| İki yazar, ayraçta ve kaynakçada | `(Yılmaz & Demir, 2020)` |
| Sayfa | `s. 45`, `ss. 12-15` |
| Tarihsiz | `(Aydın, t.y.)` |
| İkincil kaynak | `(Yılmaz, 2018, aktaran Demir, 2021)`; kaynakçaya yalnızca okunan (Demir) girer |
| Çeviri, derleyen | `Çev.`; `Ed.` veya `Haz.` |
| Kitapta bölüm | `A. Yılmaz (Haz.), *Kitap adı* (ss. 75-98) içinde. Yayınevi.` |
| Tez | `Çelik, E. (2022). *Başlık* (Yayın No. 123456) [Doktora tezi, Üniversite]. YÖK Ulusal Tez Merkezi.` |
| Erişime kapalı tez | `Demir, B. (2019). *Başlık* [Yayımlanmamış yüksek lisans tezi]. Üniversite.` |

Tez no, yıl, yazar, üniversite ve tür YÖK kaydından aynen alınır; YÖK'ün hazır atıf metni APA 7 ile birebir aynı değildir. İ/ı, Ş, Ğ, Ç, Ö, Ü korunur. `scripts/tr_ara.py tezkunye <ayrıntı adresi>` bu kalıbı kayıttan kurar. Tez no'su olmayan (hazırlanan) tez kaynak gösterilmez.

## TR Dizin'in istedikleri (dergiye değil dizine ait kurallar)

- Makale türü (araştırma, derleme, olgu) ilk sayfada yazılır.
- İlk sayfada gönderim ve kabul tarihi, bütün yazarların kurumu, iletişim bilgisi ve ORCID.
- Etik kurul izni gerekiyorsa kurul adı, tarih ve sayı **yöntem bölümünde ve ilk ya da son sayfada**; olgu sunumunda onam formunun imzalatıldığı bilgisi.
- Makale sonunda araştırmacıların katkı oranı, varsa destek ve teşekkür, çatışma beyanı.
- Özet için dergi bir sözcük sınırı koyar; sayıyı TR Dizin değil dergi belirler. "200-250 sözcük, 3-5 anahtar kelime" yaygın alışkanlıktır, kural diye yazma.
- Kaynakça Latin alfabesiyle ve derginin adını verdiği uluslararası biçimde.

Öz ile İngilizce abstract aynı sayıları ve aynı iddiayı taşır; sözcük sözcük çeviri yapma, her dilde doğal yaz.

DergiPark'ta bulunmak TR Dizin'de olmak demek değildir. Derginin kendi sitesindeki "dizinler" listesi de kanıt değildir: `tr_ara.py dergi` ile bak.

---
AlterLab Academic Skills paketinden (https://github.com/AlterLab-IEU/AlterLab-Academic-Skills, MIT) uyarlandı.
