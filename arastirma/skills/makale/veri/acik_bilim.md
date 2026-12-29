# Ön baskı ve açık veri

Yüklemeyi kullanıcı yapar; sen sunucuyu önerir, üst veriyi ve dosyaları hazırlarsın. Ön baskı geri alınamaz: yayımlanan sürüm silinmez, en fazla "geri çekildi" diye işaretlenir. Bunu kullanıcıya söyle.

## Ön baskı

1. **Önce dergi.** Hedef derginin ön baskı kuralına bak: https://openpolicyfinder.jisc.ac.uk (dergi adı veya ISSN). Gönderilen, kabul edilen ve yayımlanan sürüm ayrı kurallara bağlıdır. Kör hakemlik yapan dergide ön baskının kimliği açık edebileceğini söyle.
2. **Ortak yazarların hepsi onaylamış olmalı.** Tezden üretilen makalede danışman ve öğrenci dahil.
3. **Sunucu:**

| Alan | Sunucu | Dikkat |
|---|---|---|
| Fizik, matematik, bilgisayar, istatistik, ekonomi | arXiv | İlk gönderimde kefil gerekebilir; bilgisayar biliminde derleme ve görüş yazısı ancak hakemden geçtiyse; İngilizce tam metin şart |
| Biyoloji | bioRxiv | Dergi kabul etmeden önce |
| Sağlık, klinik | medRxiv | Etik onay, onam, kayıt ve veri beyanı ister; olgu sunumu almaz |
| Kimya | ChemRxiv | |
| Psikoloji, eğitim, sosyal bilimler | PsyArXiv, SocArXiv, OSF | |
| İktisat, hukuk, işletme | SSRN | |
| Her alan | Research Square, OSF | |

4. Tek sunucu seç; aynı metni ikisine yükleme. Kural ve lisans seçeneklerini sunucunun sayfasından doğrula.
5. **Lisans:** CC BY en açık olanıdır; derginin veya fon verenin istediğine bak. Emin değilse kullanıcıya sor, sonradan daraltılamaz.
6. Yayımlanınca ön baskı kaydına derginin DOI'si eklenir.

## Açık veri

- [ ] Etik onay ve onam metni paylaşıma izin veriyor. Vermiyorsa paylaşma, gerçek nedeni veri beyanına yaz.
- [ ] Kişisel veri yok. Kod ad yetmez: yaş, ilçe, unvan gibi alanlar bir araya gelince kişi bulunabilir (`/etik`, anonimleştirme bölümü).
- [ ] Kullanılan ölçeğin maddeleri telifliyse çıkarıldı.
- [ ] CSV gibi açık biçim, değişken sözlüğü, README, analiz kodu, lisans (veri için CC BY 4.0 yaygındır).
- [ ] Kalıcı depo ve DOI: Zenodo, OSF, Figshare; TÜBİTAK destekliyse Aperta (`/proje`).

**Veri beyanı:** "Bu çalışmanın verileri [depo] üzerinde [DOI] ile erişilebilir." veya "Veriler [gerçek neden] nedeniyle açık paylaşılamamaktadır; [koşul] ile sorumlu yazardan istenebilir."

---
AlterLab Academic Skills paketinden (https://github.com/AlterLab-IEU/AlterLab-Academic-Skills, MIT) uyarlandı.
