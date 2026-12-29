# Dergi bilgisi ve öncelik puanı

Dergi önerisinin 3. adımında oku. Öne çıkan 5-8 dergi için `dergi_bilgi.json` yaz, sonra `dergi_puan.py` çalıştır.

**Kural:** Her bilginin kaynağı ve bakıldığı tarih yazılır. Açılmayan sayfadaki bilgi `null` kalır; hafızadan, benzer dergiden veya üçüncü taraf listeden doldurulmaz. Bot denetimi çıkan sayfada (ör. scimagojr.com) denetimi aşmaya çalışma, bilgiyi boş bırak.

## Biçim

```json
[{"ad": "", "issn": "1234-5678", "eissn": "", "yayinci": "SAGE, hibrit", "grup": "SCIE / SSCI", "hedef": false,
  "dizin": ["SSCI"], "wos_ceyrek": null, "scopus_ceyrek": "Q1 (%89)", "etki_faktoru": 2.9,
  "kabul_gun": 85, "sure_notu": "İlk karar 0, hakem kararı 34 gün", "kabul_orani": 2.2,
  "ucret_gbp": 0, "ucret": "Ücretsiz (kapalı erişim)", "ucret_notu": "Açık erişim anlaşmayla 200 GBP",
  "uyum": "yuksek|orta|orta-dusuk|dusuk", "neden": "", "risk": "", "disarida": "",
  "baglantilar": {"dergi": "", "scopus": "", "wos": "", "trdizin": ""},
  "kaynaklar": [{"bilgi": "Süreler ve kabul oranı", "kaynak": "Derginin ölçüt sayfası", "adres": "", "tarih": "2026-12-28"}]}]
```
- `hedef`: kullanıcının seçtiği dergi. Seçimi kullanıcı yapar.
- `disarida`: dergi sıralamaya girmeyecekse nedeni ("Başvuruya kapalı", "Türkçe almıyor"). Dizini doğrulanmayanı betik kendisi dışarıda bırakır.
- `ucret_gbp`: yazarın ödeyeceği **en ucuz** yolun tutarı; kapalı erişim ücretsizse 0, doğrulanamadıysa `null`. Başka para birimini çevirdiysen kuru ve tarihini `ucret_notu` içine yaz.
- TR Dizin dergilerini ayrı `grup` olarak yaz; uluslararası dergilerle aynı sırada yarıştırma.
- `uyum`: kapsam sayfasına ve derginin son iki yıldaki benzer makalelerine göre. Yüksek: aynı konu ve aynı yöntem yayımlanmış. Orta: konu kapsamda, yöntem veya örneklem seyrek. Orta-düşük: yalnızca dolaylı kapsam. Düşük: kapsam zorlama. `neden` içinde örnek makaleyi DOI ile göster.

## Nereden bakılır (uygulama içi tarayıcı; curl çoğunda 403 alır)

| Bilgi | Kaynak |
|---|---|
| Dizin (SCIE/SSCI/ESCI) | `https://mjl.clarivate.com/search-results?issn=<ISSN>&hide_exact_match_fl=true`; sayfa 6-9 saniyede dolar |
| Scopus çeyreği | `https://www.scopus.com/sources`: açılır listeden ISSN seç, tek ISSN ara; her dergi için sayfayı yeniden yükle. Yüzdelik 75+ Q1, 50-74 Q2, 25-49 Q3, altı Q4. Bağlantı: `https://www.scopus.com/sourceid/<numara>` |
| WoS çeyreği, etki faktörü | `dergi_puan.py`, kullanıcının panele yüklediği JCR listesinden kendisi doldurur (ISSN veya `eissn` ile; en iyi çeyrek puana girer, bütün kategoriler gösterilir). Listede yoksa yayıncı sayfasında açıkça yazanı al, o da yoksa `null` bırak. JCR'a sen girme ve siteyi tarama; betiğin verdiği eksik ISSN'leri kullanıcıya söyle, JCR'dan indirdiği dosyayı panelde yüklesin |
| SAGE süreleri, kabul oranı | `https://journals.sagepub.com/overview-metric/<kod>` |
| Taylor & Francis | `https://www.tandfonline.com/journals/<kod>/about-this-journal` |
| Elsevier | ScienceDirect'te derginin ana sayfası |
| Gönderim-kabul süresi yayımlanmamışsa | Crossref'teki kabul/gönderim tarihlerinden ortanca; "hesaplandı" diye yaz ve makale sayısını belirt |
| TR Dizin | `tr_ara.py dergi "<ISSN>"`; süreler DergiPark dergi sayfasındaki istatistikte |

## Sakarya Üniversitesi için ücret

Güncel liste: https://kutuphane.sakarya.edu.tr/tr/icerik/25300/163150/oku-yayimla . 28.12.2026'da BMC, Cambridge, De Gruyter, IOP, OUP, RSC, SAGE, Springer ve Wiley vardı. **Her seferinde yeniden bak**; kota ve koşul değişir.
- SAGE: hibrit dergide açık erişim 200 GBP; sorumlu yazar SAÜ'den olmalı ve kurumsal e-posta kullanmalı. Kapalı erişim ücretsiz.
- Springer: hibrit, WoS Q1-Q2; 2026 kotası dolmuştu. Wiley: 2026-2028, Q1-Q2; 2026 kotaları dolmuştu, 1 Ocak 2027'den sonraki kabuller için yeni kota.
- Listede olmayan yayıncıda anlaşma varsayma. Hibrit dergide kapalı erişim genellikle ücretsizdir; dergi sayfasından doğrula.

## Puan (100)

| Ölçüt | Ağırlık | Tam puanın payı |
|---|---|---|
| Uyum | 35 | yüksek 100, orta 60, orta-düşük 40, düşük 20 |
| Kabul oranı | 20 | ≥%40 100; %20-40 75; %10-20 50; %5-10 25; <%5 10 |
| Çeyrek (WoS, yoksa Scopus) | 20 | Q1 100, Q2 80, Q3 60, Q4 40 |
| Gönderimden kabule | 15 | ≤90 gün 100; ≤180 75; ≤270 50; üstü 25 |
| Ücret | 10 | ücretsiz 100; ≤200 GBP 80; ≤1000 GBP 40; üstü 10 |

Bilinmeyen ölçüt puana katılmaz; kalan ağırlık üzerinden hesaplanır ve "%90 veriyle" diye yazılır. Uyum yazılmadan puan verilmez. Puan sıralama önerisidir, kabul olasılığı değildir. Ağırlıkları kullanıcı istemeden değiştirme; panel de aynı ağırlıkları kullanır.
