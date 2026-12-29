# Raporlama ve ileri konular

## Uyum ölçütleri

CFI ve TLI 0,95 ve üzeri iyi, 0,90 kabul edilebilir; RMSEA 0,06 ve altı iyi, 0,08 kabul edilebilir (%90 güven aralığıyla); SRMR 0,08 ve altı. Bunlar kesin sınır değil rehberdir (Hu ve Bentler, 1999). Ki-kare her zaman yazılır. Tek bir indeksin iyi çıkması uyum demek değildir. Çok az serbestlik derecesinde RMSEA yanıltır.

AVE 0,50 ve omega 0,70 yaygın ölçüttür. HTMT 0,85'in (yakın kavramlarda 0,90) altında beklenir.

## Metin kalıbı

"[n] kişilik örneklemde [k] faktörlü model ML yöntemiyle sınanmıştır. Uyum: χ²([sd]) = [..], p = [..]; CFI = [..]; TLI = [..]; RMSEA = [..], %90 GA [..; ..]; SRMR = [..]. Standart yükler [..] ile [..] arasındadır. McDonald omega [alt boyut] için [..]."

Yaz: yazılım ve sürüm, tahmin yöntemi, eksik veri işlemi, dağılım, çıkarılan maddeler, eklenen hata kovaryansları ve gerekçesi, sınanan bütün modeller.

## Betiğin yapmadıkları

| Gereksinim | Yol |
|---|---|
| Sıralı madde için WLSMV, dağılıma dayanıklı MLR | R `lavaan` (`ordered = TRUE`, `estimator = "MLR"`). Bu bilgisayarda R yok; kodu yaz, kullanıcı çalıştırsın, sonuç uydurma |
| Eksik veride FIML | `lavaan` (`missing = "fiml"`); semopy'de `obj="FIML"` |
| Çapraz yük, ikinci düzey veya bifaktör | semopy veya `lavaan` |
| Madde tepki kuramı | R `mirt` |

## Yapısal eşitlik modeli (semopy, kurulu)

```python
import pandas as pd, semopy
m = semopy.Model("""
Destek =~ d1 + d2 + d3
Tukenme =~ t1 + t2 + t3
Niyet =~ n1 + n2 + n3
Tukenme ~ Destek
Niyet ~ Tukenme + Destek
""")
m.fit(pd.read_csv("veri.csv").dropna()); print(semopy.calc_stats(m).T); print(m.inspect(std_est=True))
```
- Önce ölçme modeli (DFA), sonra yapısal model. Ölçme modeli uymuyorsa yolları yorumlama.
- semopy SRMR vermez, bilgi ölçütlerini (AIC, BIC) farklı hesaplar; ki-kare, CFI, TLI ve RMSEA `olcek.py dfa` ile aynı çıkar.
- **Aracılık:** dolaylı etki a×b için en az 1000 bootstrap ile güven aralığı; Sobel testi yetersizdir. Kesitsel veride aracılık nedensel kanıt değildir, bunu yaz.
- Aynı uyumu veren başka modeller vardır; okların yönünü veri değil kuram ve desen belirler.
- Modifikasyon indeksine bakarak model düzeltildiyse keşifseldir, yeni örneklemde sınanır.

---
AlterLab Academic Skills paketinden (https://github.com/AlterLab-IEU/AlterLab-Academic-Skills, MIT) uyarlanıp Türkçe yeniden yazıldı.
