# Grafik ve şema

## Hangi grafik

| Gösterilen | Grafik | Kaçın |
|---|---|---|
| Grup karşılaştırma, küçük n | tek tek noktalar + ortalama ve GA | yalnızca çubuk (dağılımı saklar) |
| Grup karşılaştırma, büyük n | kutu veya keman | |
| Etki büyüklükleri | nokta ve GA (orman grafiği) | yıldızlı tablo |
| Zaman | çizgi, hata bandı | çubuk |
| İlişki | saçılım + eğri | yalnızca r değeri |
| Oran, sıklık | sıralı yatay çubuk, **eksen sıfırdan** | pasta, 3 boyut |
| Likert | ortalanmış yığılmış çubuk | |

## Kurallar

- `sys.path` içine `<skill>/scripts` ekle, `from gorsel import stil, kaydet, RENK`. Makale tek sütun `stil(8.5)`, çift `stil(17.5)`; slayt `stil(15, punto=16)`; poster `stil(30, punto=26)`. Türkçe metinde `virgul=True`.
- Yazı son boyutta en az 7 pt (makale), 16 pt (slayt). Grafiği sonradan küçültme, baştan doğru boyutta çiz.
- Hata çubuğunun ne olduğu (SS, SH, %95 GA) ve n açıklamada. Çift y ekseni yok.
- Bilgi yalnızca renkle verilmez: farklı işaret veya çizgi de kullan. Kırmızı-yeşil karşıtlığı yok; sıralı veride `viridis`, sıfır merkezlide `RdBu`.
- Doğrudan etiket, açıklama kutusundan iyidir. Başlık slaytta iddia taşır; makalede şekil altı yazısına bırakılır.
- **Veri denetimi:** çizilen nokta sayısı, en küçük ve en büyük değer veri dosyasıyla aynı mı? Dışarıda kalan değer var mı?
- Teslimden önce resmi aç ve bak; sonra `python "<skill>/../makale/scripts/sekil_denetle.py"` (renk körlüğü, çözünürlük, yazı boyu).
- Veriyi yapay zekâ görsel üretimiyle çizme; bilimsel şekilde üretilmiş görsel çoğu dergide yasaktır.

## Akış şeması

`python "<skill>/scripts/gorsel.py" akis akis.json -o sekil.pdf` (biçim betiğin başında). PRISMA, CONSORT, araştırma modeli, süreç. Sayılar birbirini tutmalı: her adımda kalan + çıkan = önceki.

## Bilgi görseli (infografik)

Tek ileti, 3-5 parça, her biri bir sayı ve bir kısa cümle. Hedef kitle sözlüğü. Mutlak sayı ver ("100 kişiden 8'i"). Kaynak ve tarih altta. PowerPoint'te `iki_sutun` veya `poster` düzeniyle üret (`boyut_cm`: [21, 29.7]).
