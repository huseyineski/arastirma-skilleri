# İleri analizler

Her sonucu `analiz_gunlugu.csv` dosyasına elle ekle. Kodu çalıştırmadan önce kurulu sürümün belgesine bak. "Kurulu değil" yazan paketi kurmadan önce kullanıcıya sor. R bu bilgisayarda yok: R gerekiyorsa kodu yaz, sonucu uydurma.

## Eksik veri

1. Neden eksik? Rastgele tam (MCAR), gözlenen değişkenlere bağlı (MAR), eksik değerin kendisine bağlı (MNAR). Bu bir varsayımdır, testle kanıtlanmaz. Eksik olan ve olmayanları karşılaştır.
2. %5'in altı ve MCAR makulse satır çıkarma kabul edilir. Diğerinde çoklu atama. **Ortalamayla doldurma ve tek atama kullanılmaz**: standart hatayı küçültür.
```python
from statsmodels.imputation import mice; import statsmodels.api as sm, numpy as np
np.random.seed(1)
imp = mice.MICEData(df[["y", "x1", "x2", "yardimci"]])      # sayısal sütunlar; analizdeki her değişken içinde olmalı
r = mice.MICE("y ~ x1 + x2", sm.OLS, imp).fit(n_burnin=10, n_imputations=30); print(r.summary())
```
Atama sayısı en az eksik satır yüzdesi kadar. Kategorik değişkeni 0/1 sütunlara çevir. Yaz: oran, varsayım, yöntem, atama sayısı, tam veriyle karşılaştırma. MNAR olasıysa duyarlılık analizi.

## Çok düzeyli model

Kümelenme yalnızca engelse kümeye dayanıklı hata (`--kume`, 40 ve üzeri küme). Soru kümeler arası farkla ilgiliyse veya küme azsa:
```python
import statsmodels.formula.api as smf
bos = smf.mixedlm("y ~ 1", df, groups="okul").fit(reml=True)
vk = float(bos.cov_re.iloc[0, 0]); print("ICC", vk / (vk + bos.scale))
m = smf.mixedlm("y ~ x_ic + x_okul + C(grup)", df, groups="okul", re_formula="~x_ic").fit(reml=True); print(m.summary(), m.converged)
```
`x_okul` = okul ortalaması, `x_ic` = x - okul ortalaması: iki düzeyin ilişkisi ayrılır. Uygulama okula atandıysa n okul sayısıdır. Sabit etkili modelleri karşılaştırırken `reml=False`. Yaz: düzeyler ve sayıları, merkezleme, rastgele etkiler, varyanslar, ICC, tahmin yöntemi, yakınsama. Yakınsamadıysa rastgele eğimi çıkar ve bunu yaz. İki değerli sonuç için R `glmer`.

## Nedensel çıkarım (rastgele atama yoksa)

Önce tek cümleyle belirleyici varsayımı ve nasıl savunulacağını yaz. Savunulamıyorsa sonuç ilişkidir.

| Desen | Varsayım | Kod | Zorunlu denetim |
|---|---|---|---|
| Farkların farkı | paralel eğilim | `smf.ols("y ~ grup*sonra", df).fit(cov_type="cluster", cov_kwds={"groups": df.birim})` | önceki dönem eğilimleri, sahte tarih |
| Kademeli uygulama | paralel eğilim, etkinin zamanla değişmesi | `pyfixest` (kurulu değil); iki yönlü sabit etki yanıltabilir | olay çalışması |
| Araç değişken | araç yalnızca uygulama yoluyla etkiler | `linearmodels` IV2SLS (kurulu değil) | birinci aşama F, dışlama savunması |
| Kesim puanı | kesimde süreklilik | `rdrobust` (kurulu değil) | yığılma testi, bant genişliği |
| Eğilim puanı | gözlenmeyen karıştırıcı yok | lojistik + ağırlık veya eşleştirme (statsmodels) | dengelenme (standart fark < 0,10), örtüşme, E-değeri |

Uygulamadan sonra ölçülen veya sonuçtan etkilenen değişken kontrol edilmez. En az bir çürütme denemesi raporlanır.

## Metin analizi

Amaç: keşif (konu modeli), ölçme (sözlük) veya sınıflama. Türkçe eklemeli dildir: kök bulma veya gövdeleme olmadan sayım yanıltır (`zeyrek`, `stanza`; kurulu değil). Konu modeli için sklearn `CountVectorizer` + `LatentDirichletAllocation(random_state=...)` veya `NMF`.
- Tek çalıştırma sonuç değildir: 10 ve üzeri farklı tohumla kararlılığı göster. Konu sayısını tutarlılık ve okunabilirlikle seç.
- Ölçüm olarak kullanılıyorsa insan kodlamasıyla doğrula (en az 100-200 metin; uyum için `/nitel`).
- Sınıflamada başarı ayrılmış veride, kesinlik-duyarlılık-F1 olarak.
- Kişilerin metinleri dış modele gönderilmez; sosyal medya verisi için kurallar ve etik onay.

## Ağ analizi

networkx kurulu. Bağın ne demek olduğunu, yönünü ve ağırlığını yaz. Ölçüyü iddiaya göre seç: doğrudan bağ `degree_centrality`, aracılık `betweenness_centrality`, yakınlık `closeness_centrality`, önemli kişilere bağlılık `eigenvector_centrality` veya `pagerank`. Topluluk: `nx.community.louvain_communities(G, seed=1)`, farklı tohumlarla kararlılık ve `modularity`. Eksik düğüm ve yanıtlamayanlar ağı çarpıtır.
Düğümler bağımsız değildir: merkezîliği sıradan regresyona sokup p okuma; permütasyon (QAP) kullan. Bağların neden kurulduğunu açıklayan ERGM yalnızca R `ergm` ile yapılır.

---
AlterLab Academic Skills paketinden (https://github.com/AlterLab-IEU/AlterLab-Academic-Skills, MIT) uyarlanıp Türkçe yeniden yazıldı.
