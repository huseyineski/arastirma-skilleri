# Yapay zekâ kullanım beyanı

Bu makale sürecinde Claude, ChatGPT ve belki Gemini kullanıldı: çoğu yayıncıya göre bu, beyan gerektirir. Aşağıdaki tablo 2026-09-23'te okunan yayıncı sayfalarının özetidir. **Teslimden önce hedef derginin sayfasını yeniden aç**; derginin kendi kuralı yayıncınınkinden sıkı olabilir ve geçerli olan odur. Listede olmayan yayıncı için kuralı uydurma, sayfasını bul.

| Yayıncı | Nereye | Ne yazılır | Beyan gerekmeyen | Görsel | Sayfa |
|---|---|---|---|---|---|
| ICMJE (tıp dergileri) | Ön yazı **ve** metin: yazım desteği teşekkürde, veri/analiz/şekil yöntemde | Nasıl kullanıldığı | Belirtilmemiş | Yöntemde | icmje.org/recommendations |
| Elsevier | Kaynakçadan önce ayrı başlık: "Declaration of generative AI and AI-assisted technologies in the manuscript preparation process"; analiz veya kodda ise yöntem | Araç, amaç, insan denetimi; yöntemde sürüm de | Basit dil bilgisi ve yazım denetimi | Birincil araştırma görseli üretilemez, değiştirilemez; grafik özet için genel amaçlı araç kullanılamaz | elsevier.com/about/policies-and-standards/generative-ai-policies-for-journals |
| Springer Nature | Metinde "AI Declaration"; görselde altyazı da | Kullanım ve yazarın sorumluluğu | Yok, dil düzeltmesi de yazılır | Yalnızca doğrulanabilir girdiden | springernature.com/gp/policies/editorial-policies/ai-manuscript-preparation |
| Wiley | Teşekkür (yazım, çeviri); yöntem (veri, literatür); şekil altyazısı | Araç ve sürüm, tarih, rol, bölümler, denetim | Yazım, dil bilgisi, kısaltma, atıf biçimi | Fotoğraf ve kanıt görseli düzenlenemez | wiley.com/en-us/publish/article/ai-guidelines |
| Taylor & Francis | Makalede ayrı beyan | Tam ad ve **sürüm numarası**, nasıl, neden | Yok ("any use") | Sonuç veya örnek görseli üretilemez | taylorandfrancis.com/our-policies/ai-policy |
| SAGE | Yöntem veya teşekkür | Üretilen içerik ve kullanımı | Dil ve yapı düzelten yardımcı araçlar | Araştırma görseli gibi sunulamaz | sagepub.com/journals/publication-ethics-policies/artificial-intelligence-policy |
| IEEE | Teşekkür | Araç, etkilenen bölümler, kullanım düzeyi | Dil düzeltmesi (yine de önerilir) | Metin gibi beyan edilir | journals.ieeeauthorcenter.ieee.org |
| PLOS | Yöntem, teşekkür veya şekil altyazısı | Araç, nasıl, ne etkilendi, doğruluk nasıl denetlendi | Yazım ve ifade düzeltmesi | Sonucu yanlış göstermiyorsa | journals.plos.org/plosone/s/ethical-publishing-practice |
| Türkiye'deki dergi ve tezler (YÖK rehberi, Mayıs 2024) | Yapay zekâ kullanılan bölümler **yöntem kısmında** açıklanır | Araç, sürüm, aşama, amaç | Belirtilmemiş | | proje.yok.gov.tr/tr/page/635 |

Hiçbirinde yapay zekâ yazar olamaz.

## Yazma

1. Kullanımı `gonderim_gunlugu.csv`, `hakem/`, `iddialar.json` ve yapılan işlerden çıkar: arama, taslak, dil, kod, hakem gözüyle eleştiri. Hatırlamıyorsan kullanıcıya sor.
2. Olduğundan az gösterme. Taslağı Claude yazdıysa "yalnızca dil düzeltmesi" yazma. Kullanıcı böyle isterse yanlış beyan olacağını söyle ve doğru metni ver.
3. Araç ve sürüm adlarını günlükten al; bilinmeyen sürümü `[SÜRÜM: ...]` bırak.
4. Yazarın çıktıları denetlediğini, kullanıcı gerçekten denetlediyse yaz.

**Türkçe kalıp:** "Bu çalışmanın [aşama] aşamasında [araç, sürüm] [amaç] için kullanılmıştır. Yazarlar çıktıyı gözden geçirip düzenlemiştir ve içeriğin tüm sorumluluğunu üstlenir."
**İngilizce kalıp:** "During the preparation of this work the author(s) used [tool, version] in order to [purpose]. After using this tool, the author(s) reviewed and edited the content as needed and take(s) full responsibility for the content of the publication."

**Hakemlik yaparken:** başkasının makalesini hiçbir yapay zekâ aracına yükleme; yayıncıların çoğu yasaklar. TÜBİTAK değerlendiricileri hiç kullanamaz.

---
AlterLab Academic Skills paketinden (https://github.com/AlterLab-IEU/AlterLab-Academic-Skills, MIT) uyarlandı.
