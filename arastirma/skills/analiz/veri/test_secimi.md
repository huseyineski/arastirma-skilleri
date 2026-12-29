# Test seçimi

Seçim sorunun ve verinin yapısına göre, sonuç görülmeden yapılır.

| Soru | Veri | Ana test | Sıralı veri veya ağır çarpıklık |
|---|---|---|---|
| İki ayrı grup farklı mı | sürekli sonuç | Welch t (`fark`) | Mann-Whitney (`--sirali`) |
| Üç ve daha çok ayrı grup | sürekli | Welch ANOVA + Games-Howell | Kruskal-Wallis + Dunn |
| Aynı kişiler, iki ölçüm | sürekli | eşli t (`esli`) | Wilcoxon |
| Aynı kişiler, üç ve daha çok ölçüm | sürekli | tekrarlı ANOVA, GG düzeltmesi | Friedman |
| Deney ve kontrol, ön test-son test | sürekli | son ~ ön + grup (`regresyon`) | |
| İki değişken ilişkili mi | sürekli | Pearson (`iliski`) | Spearman |
| İki kategorik değişken | sayım | ki-kare (`capraz`), seyrekse kesin test | |
| Birden çok yordayıcı | sürekli sonuç | doğrusal regresyon, HC3 | sıralı lojistik |
| Var/yok sonucu | iki değerli | lojistik regresyon | |
| Sayım sonucu | 0, 1, 2... | Poisson veya negatif iki terimli | |
| Sınıf, okul, ekip içinde kişiler | kümeli | çok düzeyli model veya `--kume` | |
| İki grubun eşdeğer olduğu | sürekli | eşdeğerlik testi (TOST), sınır önceden | |

## Varsayımlar

- **Welch varsayılandır.** Önce Levene sonra Student/Welch, önce Shapiro sonra t/Mann-Whitney seçimi hata oranını bozar (Zimmerman, 2004; Delacre ve ark., 2017). Betik bunları bilgi olarak yazar, seçimi değiştirmez.
- Normallik ham veride değil artıklarda veya grup içinde aranır; büyük örneklemde küçük sapma önemsizdir, küçük örneklemde test görmez. Çarpıklığa, grafiğe ve uç değere bak.
- Mann-Whitney ortancaları değil dağılımların sırasını karşılaştırır.
- **Bağımsızlık** en önemlisidir ve testle görülmez: aynı sınıftaki öğrenciler, aynı kişinin ölçümleri bağımsız değildir.
- Sürekli değişkeni ortancadan ikiye bölme.
- Tek Likert maddesi sıralıdır; birden çok maddenin toplamı sürekli sayılabilir.

## Çoklu test

Aile = aynı iddiayı destekleyebilecek testler. Doğrulayıcı hipotezlerde Holm; çok sayıda keşifsel testte Benjamini-Hochberg. Aile planda yazılır. Omnibus test anlamsızsa ikili testlerden sonuç çıkarma.

## Uç değer

Kural önceden: önce veri girişi hatası mı bak. Gerçek değer silinmez; dayanıklı yöntem veya onunla ve onsuz sonuç verilir.
