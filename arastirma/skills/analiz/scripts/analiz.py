"""İstatistik testlerini varsayım denetimi, etki büyüklüğü ve güven aralığıyla yapar; her çalıştırmayı günlüğe yazar. Ağa çıkmaz.
python analiz.py betim veri.csv [--sutun a b] [--grup g]
python analiz.py fark  veri.csv --y puan --grup yontem [--sirali]            bağımsız gruplar (Welch; --sirali: Mann-Whitney/Kruskal-Wallis)
python analiz.py esli  veri.csv --y on son [izleme] [--sirali]               aynı kişilerin ölçümleri (sütun başına bir ölçüm)
python analiz.py iliski veri.csv --y a b c [--sirali]                        Pearson veya Spearman
python analiz.py capraz veri.csv --y tur --grup cinsiyet                     ki-kare; beklenen sıklık küçükse Fisher
python analiz.py regresyon veri.csv --formul "y ~ x1 + C(grup)" [--lojistik] [--kume okul]
python analiz.py duzelt analiz_gunlugu.csv --aile H1 H2a [--yontem holm|fdr_bh]     çoklu test düzeltmesi
Hepsinde: --hipotez H1 (planda yoksa KESIF yazılır), --gunluk analiz_gunlugu.csv"""
import argparse, csv, datetime, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
try:
    import numpy as np, pandas as pd
    from scipy import optimize, stats
except ImportError as e:
    sys.exit(f"HATA: {e.name} kurulu değil. Kullanıcı onaylarsa: python -m pip install numpy scipy pandas statsmodels openpyxl")

v = lambda x, n=2: "-" if x is None or not np.isfinite(x) else f"{x:.{n}f}".replace(".", ",")
pf = lambda p: "p < 0,001" if p < .001 else "p = " + v(p, 3)
ga = lambda g, n=2: f"[{v(g[0], n)}; {v(g[1], n)}]"
SONUC, NOT = [], []


def yaz(a, test, n, metin, p, etki):
    print("\nSONUÇ:", metin); SONUC.append([datetime.datetime.now().isoformat(" ", "minutes"), a.hipotez, a.is_, test, " ".join(sys.argv[2:]), n, metin, f"{p:.6g}", etki])


def oku(yol):
    if yol.suffix.lower() in (".xlsx", ".xls"):
        return pd.read_excel(yol)
    if yol.suffix.lower() == ".sav":
        return pd.read_spss(yol)
    for k in ("utf-8-sig", "cp1254"):
        try:
            ay = max(";\t,", key=yol.read_text(encoding=k).splitlines()[0].count)
            return pd.read_csv(yol, sep=ay, encoding=k, decimal="," if ay != "," else ".")
        except UnicodeDecodeError:
            pass


def sec(d, s, sayi=()):
    yok = [x for x in s if x not in d]
    if yok:
        sys.exit(f"HATA: sütun yok: {yok}. Dosyadakiler: {list(d.columns)[:60]}")
    t = d[list(s)].dropna().copy()
    for x in sayi:
        try:
            t[x] = pd.to_numeric(t[x])
        except (ValueError, TypeError):
            sys.exit(f"HATA: {x} sayısal değil")
    if len(d) - len(t):
        NOT.append(f"{len(d) - len(t)} satır eksik veri nedeniyle çıktı (toplam {len(d)}).")
        if (len(d) - len(t)) / len(d) > .05:
            NOT.append("Eksik veri %5'i aşıyor: ileri.md eksik veri bölümüne bakın.")
    return t


def boot(f, n, B=2000):
    r = np.random.default_rng(1); return np.nanpercentile([f(r) for _ in range(B)], [2.5, 97.5])


def norm(x, ad):
    x = np.asarray(x, float); s, k = stats.skew(x, bias=False) if len(x) > 2 else np.nan, stats.kurtosis(x, bias=False) if len(x) > 3 else np.nan
    w = stats.shapiro(x) if 3 <= len(x) <= 5000 and x.std() > 0 else None
    z = np.abs(x - np.median(x)) / (1.4826 * stats.median_abs_deviation(x) or np.nan)
    print(f"  {ad}: n = {len(x)}, ort = {v(x.mean())}, SS = {v(x.std(ddof=1))}, ortanca = {v(np.median(x))}, çarpıklık = {v(s)}, basıklık = {v(k)}, Shapiro {pf(w.pvalue) if w else '-'}, uç değer (|z|>3,5) = {int((z > 3.5).sum())}")
    if abs(s) > 2:
        NOT.append(f"{ad}: çarpıklık 2'yi aşıyor.")


def betim(a, d):
    s = a.sutun or list(d.columns); sec(d, s); NOT.clear()
    print(f"{len(d)} satır, {len(s)} değişken, yinelenen satır: {int(d.duplicated().sum())}")
    for x in s:
        e = int(d[x].isna().sum()); et = f"[{x}] eksik = {e} (%{v(100 * e / len(d), 1)})"
        if pd.api.types.is_numeric_dtype(d[x]) and d[x].nunique() > 2:
            print(et)
            for g, y in ([("tümü", d[x])] if not a.grup else d.groupby(a.grup)[x]):
                norm(y.dropna(), str(g)) if y.notna().sum() > 1 else print(f"  {g}: veri yok")
        else:
            c = d[x].value_counts(); print(et, "; ".join(f"{k}: {n} (%{v(100 * n / c.sum(), 1)})" for k, n in c.head(12).items()))


def hedges(x, y):
    """Hedges g ve merkezî olmayan t ile güven aralığı"""
    n, m = len(x), len(y); sd = n + m - 2; s = np.sqrt(((n - 1) * x.var(ddof=1) + (m - 1) * y.var(ddof=1)) / sd)
    k = np.sqrt(n * m / (n + m)); t = (x.mean() - y.mean()) / s * k; j = 1 - 3 / (4 * sd - 1)
    def c(d):
        z = stats.nct.cdf(t, sd, d); return z if np.isfinite(z) else float(d < t)  # uçta nct NaN dönebiliyor
    f = lambda q: optimize.brentq(lambda d: c(d) - q, t - 10 - abs(t), t + 10 + abs(t))
    return j * t / k, [j * f(.975) / k, j * f(.025) / k]


def fark(a, d):
    t = sec(d, [a.y[0], a.grup], [a.y[0]]); g = {k: x.values.astype(float) for k, x in t.groupby(a.grup)[a.y[0]]}
    if len(g) < 2 or min(map(len, g.values())) < 2:
        sys.exit("HATA: en az iki grup ve grup başına iki kişi gerekir")
    for k, x in g.items():
        norm(x, str(k))
        if len(x) < 15:
            NOT.append(f"{k}: n = {len(x)}, küçük örneklem; dağılım varsayımı sınanamaz.")
    X, ad = list(g.values()), list(g)
    L = stats.levene(*X, center="median"); print(f"  Varyanslar (Brown-Forsythe): F = {v(L.statistic)}, {pf(L.pvalue)}")
    if len(X) == 2:
        x, y = X
        if a.sirali:
            r = stats.mannwhitneyu(x, y); rb = 2 * r.statistic / (len(x) * len(y)) - 1
            c = boot(lambda q: 2 * stats.mannwhitneyu(q.choice(x, len(x)), q.choice(y, len(y))).statistic / (len(x) * len(y)) - 1, 0, 1000)
            yaz(a, "Mann-Whitney U", len(t), f"{ad[0]} (ortanca = {v(np.median(x))}) ile {ad[1]} (ortanca = {v(np.median(y))}): U = {v(r.statistic, 1)}, {pf(r.pvalue)}, sıra çift serili r = {v(rb)}, %95 GA {ga(c)}", r.pvalue, f"r_rb={rb:.3f}")
        else:
            r = stats.ttest_ind(x, y, equal_var=False); c = r.confidence_interval(); h, hg = hedges(x, y)
            yaz(a, "Welch t", len(t), f"{ad[0]} (ort = {v(x.mean())}, SS = {v(x.std(ddof=1))}) ile {ad[1]} (ort = {v(y.mean())}, SS = {v(y.std(ddof=1))}): t({v(r.df, 1)}) = {v(r.statistic)}, {pf(r.pvalue)}, fark = {v(x.mean() - y.mean())}, %95 GA {ga(c)}, Hedges g = {v(h)}, %95 GA {ga(hg)}", r.pvalue, f"g={h:.3f}")
        return
    n, m, s = (np.array([f(x) for x in X]) for f in (len, np.mean, lambda x: x.var(ddof=1))); k = len(X); N = n.sum()
    if a.sirali:
        r = stats.kruskal(*X); e = r.statistic * (N + 1) / (N**2 - 1)
        yaz(a, "Kruskal-Wallis", N, f"H({k - 1}) = {v(r.statistic)}, {pf(r.pvalue)}, epsilon² = {v(e, 3)}", r.pvalue, f"eps2={e:.3f}")
        rk = stats.rankdata(np.concatenate(X)); par = np.split(rk, np.cumsum(n)[:-1]); _, tk = np.unique(rk, return_counts=True)
        V = N * (N + 1) / 12 - (tk**3 - tk).sum() / (12 * (N - 1)); c = []
        for i in range(k):
            for j in range(i):
                z = (par[j].mean() - par[i].mean()) / np.sqrt(V * (1 / n[i] + 1 / n[j])); c.append((f"{ad[j]} - {ad[i]}", z, 2 * stats.norm.sf(abs(z))))
        for (q, z, _), p in zip(c, holm([x[2] for x in c])):
            print(f"  {q}: Dunn z = {v(z)}, Holm {pf(p)}")
        return
    if (s == 0).any():
        sys.exit("HATA: bir grupta hiç değişkenlik yok")
    w = n / s; W = w.sum(); mw = (w * m).sum() / W; lam = ((1 - w / W) ** 2 / (n - 1)).sum()
    F = ((w * (m - mw) ** 2).sum() / (k - 1)) / (1 + 2 * (k - 2) / (k**2 - 1) * lam); s2 = (k**2 - 1) / (3 * lam); p = stats.f.sf(F, k - 1, s2)
    ka = ((n - 1) * s).sum() / (N - k); ga_ = (n * (m - (n * m).sum() / N) ** 2).sum(); om = max(0, (ga_ - (k - 1) * ka) / (ga_ + (n - 1) @ s + ka))
    yaz(a, "Welch ANOVA", N, f"F({k - 1}; {v(s2, 1)}) = {v(F)}, {pf(p)}, omega² = {v(om, 3)}", p, f"omega2={om:.3f}")
    print("  İkili karşılaştırma (Games-Howell, kendi içinde düzeltilmiş):")
    for i in range(k):
        for j in range(i):
            se = s[i] / n[i] + s[j] / n[j]; sd = se**2 / ((s[i] / n[i]) ** 2 / (n[i] - 1) + (s[j] / n[j]) ** 2 / (n[j] - 1)); f = m[j] - m[i]; q = np.sqrt(se / 2)
            y = stats.studentized_range.ppf(.95, k, sd) * q; h, hg = hedges(X[j], X[i])
            print(f"  {ad[j]} - {ad[i]}: fark = {v(f)}, %95 GA {ga([f - y, f + y])}, {pf(stats.studentized_range.sf(abs(f) / q, k, sd))}, g = {v(h)}")


def esli(a, d):
    t = sec(d, a.y, a.y); X = t.values.astype(float); n, k = X.shape
    if k < 2 or n < 3:
        sys.exit("HATA: en az iki ölçüm ve üç kişi gerekir")
    for i, c in enumerate(a.y):
        norm(X[:, i], c)
    if k == 2:
        f = X[:, 1] - X[:, 0]; norm(f, "fark")
        if a.sirali:
            r = stats.wilcoxon(f); q = f[f != 0]; R = stats.rankdata(np.abs(q)); rb = (R[q > 0].sum() - R[q < 0].sum()) / R.sum()
            yaz(a, "Wilcoxon", n, f"{a.y[0]} - {a.y[1]}: W = {v(r.statistic, 1)}, {pf(r.pvalue)}, eşli sıra çift serili r = {v(rb)}, ortanca fark = {v(np.median(f))}", r.pvalue, f"r_rb={rb:.3f}"); return
        r = stats.ttest_rel(X[:, 1], X[:, 0]); c = r.confidence_interval(); j = 1 - 3 / (4 * (n - 1) - 1); dz = f.mean() / f.std(ddof=1)
        dav = j * f.mean() / np.sqrt(X.var(0, ddof=1).mean())
        b = boot(lambda q: (lambda Y: j * (Y[:, 1] - Y[:, 0]).mean() / np.sqrt(Y.var(0, ddof=1).mean()))(X[q.integers(0, n, n)]), 0)
        yaz(a, "Eşli t", n, f"{a.y[1]} - {a.y[0]}: t({n - 1}) = {v(r.statistic)}, {pf(r.pvalue)}, fark = {v(f.mean())}, %95 GA {ga(c)}, g_av = {v(dav)}, %95 GA {ga(b)} (d_z = {v(dz)})", r.pvalue, f"g_av={dav:.3f}")
        NOT.append("Karşılaştırma grubu yoksa ön test-son test farkı uygulamanın etkisi diye yorumlanamaz."); return
    if a.sirali:
        r = stats.friedmanchisquare(*X.T); w = r.statistic / (n * (k - 1))
        yaz(a, "Friedman", n, f"χ²({k - 1}) = {v(r.statistic)}, {pf(r.pvalue)}, Kendall W = {v(w)}", r.pvalue, f"W={w:.3f}"); ik = lambda i, j: stats.wilcoxon(X[:, i], X[:, j]).pvalue
    else:
        g = X.mean(); sa = n * ((X.mean(0) - g) ** 2).sum(); sk = k * ((X.mean(1) - g) ** 2).sum(); se = ((X - g) ** 2).sum() - sa - sk
        S = np.cov(X.T); C = np.eye(k) - 1 / k; Q = C @ S @ C; e = np.trace(Q) ** 2 / ((k - 1) * (Q**2).sum()); F = (sa / (k - 1)) / (se / ((n - 1) * (k - 1)))
        p = stats.f.sf(F, e * (k - 1), e * (k - 1) * (n - 1)); ges = sa / (sa + sk + se)
        yaz(a, "Tekrarlı ANOVA (GG)", n, f"F({v(e * (k - 1))}; {v(e * (k - 1) * (n - 1))}) = {v(F)}, {pf(p)}, genel eta² = {v(ges, 3)} (Greenhouse-Geisser epsilon = {v(e)})", p, f"ges={ges:.3f}"); ik = lambda i, j: stats.ttest_rel(X[:, i], X[:, j]).pvalue
    c = [(i, j) for j in range(k) for i in range(j)]
    for (i, j), p in zip(c, holm([ik(i, j) for i, j in c])):
        f = X[:, j] - X[:, i]; print(f"  {a.y[j]} - {a.y[i]}: fark = {v(f.mean())}, d_z = {v(f.mean() / f.std(ddof=1))}, Holm {pf(p)}")


def holm(p):
    p = np.asarray(p, float); o = np.argsort(p); q = np.minimum(1, np.maximum.accumulate(p[o] * (len(p) - np.arange(len(p))))); r = np.empty_like(q); r[o] = q
    return r


def iliski(a, d):
    c = [(x, y) for i, x in enumerate(a.y) for y in a.y[i + 1:]]
    if not c:
        sys.exit("HATA: en az iki değişken gerekir")
    ps = []
    for x, y in c:
        t = sec(d, [x, y], [x, y]); n = len(t)
        if n < 5 or t.std().min() == 0:
            sys.exit(f"HATA: {x}, {y}: yeterli veri yok")
        r = (stats.spearmanr if a.sirali else stats.pearsonr)(t[x], t[y]); q = float(r.statistic); s = np.sqrt((1 + q**2 / 2) / (n - 3)) if a.sirali else 1 / np.sqrt(n - 3)
        z = np.arctanh(np.clip(q, -.999999, .999999)); g = np.tanh([z - 1.96 * s, z + 1.96 * s]); ps.append(r.pvalue)
        yaz(a, "Spearman" if a.sirali else "Pearson", n, f"{x} - {y}: {'rho' if a.sirali else 'r'}({n - 2}) = {v(q)}, %95 GA {ga(g)}, {pf(r.pvalue)}", r.pvalue, f"r={q:.3f}")
        if not a.sirali and abs(stats.spearmanr(t[x], t[y]).statistic - q) > .1:
            NOT.append(f"{x} - {y}: Pearson ile Spearman farklı; saçılım grafiğine bakın (uç değer veya eğrisellik).")
    if len(c) > 1:
        print("\nHolm düzeltmeli:", "; ".join(f"{x}-{y} {pf(p)}" for (x, y), p in zip(c, holm(ps))))


def capraz(a, d):
    t = sec(d, [a.y[0], a.grup]); T = pd.crosstab(t[a.grup], t[a.y[0]]); print(T.to_string()); n = T.values.sum()
    if min(T.shape) < 2:
        sys.exit("HATA: iki değişkenin de en az iki düzeyi olmalı")
    r = stats.chi2_contingency(T, correction=False); V = np.sqrt(r.statistic / (n * (min(T.shape) - 1))); az = (r.expected_freq < 5).mean()
    ek = ""
    if T.shape == (2, 2):
        x = T.values + (.5 if (T.values == 0).any() else 0); o = np.log(x[0, 0] * x[1, 1] / (x[0, 1] * x[1, 0])); s = np.sqrt((1 / x).sum()); ek = f", OR = {v(np.exp(o))}, %95 GA {ga(np.exp([o - 1.96 * s, o + 1.96 * s]))}"
    if az > .2 or r.expected_freq.min() < 1:
        f = stats.fisher_exact(T) if T.shape == (2, 2) else stats.chi2_contingency(T, correction=False, method=stats.PermutationMethod(n_resamples=9999, rng=np.random.default_rng(1)))
        yaz(a, "Fisher" if T.shape == (2, 2) else "Permütasyon ki-kare", n, f"{'Fisher kesin testi' if T.shape == (2, 2) else 'permütasyon ki-karesi = ' + v(r.statistic)}: {pf(f.pvalue)}, Cramer V = {v(V)}{ek}", f.pvalue, f"V={V:.3f}")
        NOT.append("Beklenen sıklıkların %20'den fazlası 5'in altında: kesin test kullanıldı.")
    else:
        yaz(a, "Ki-kare", n, f"χ²({r.dof}; N = {n}) = {v(r.statistic)}, {pf(r.pvalue)}, Cramer V = {v(V)}{ek}", r.pvalue, f"V={V:.3f}")


def regresyon(a, d):
    try:
        import statsmodels.formula.api as smf
        from statsmodels.stats.outliers_influence import variance_inflation_factor as vif
        from statsmodels.stats.diagnostic import het_breuschpagan
    except ImportError:
        sys.exit("HATA: statsmodels kurulu değil")
    m0 = (smf.logit if a.lojistik else smf.ols)(a.formul, d); d2 = d.loc[m0.data.row_labels]
    if a.kume:
        d2 = d2.dropna(subset=[a.kume]); G = d2[a.kume].nunique(); kw = dict(cov_type="cluster", cov_kwds={"groups": pd.factorize(d2[a.kume])[0]}); print(f"Küme sayısı: {G}")
        if G < 40:
            NOT.append(f"{G} küme: kümeye dayanıklı hata 40'ın altında iyimser olabilir; çok düzeyli model düşünün.")
    else:
        kw = {} if a.lojistik else dict(cov_type="HC3")
    m = (smf.logit if a.lojistik else smf.ols)(a.formul, d2); r = m.fit(**kw, **({"disp": 0} if a.lojistik else {"use_t": True}))
    if len(d) - int(r.nobs):
        NOT.append(f"{len(d) - int(r.nobs)} satır eksik veri nedeniyle çıktı.")
    X = pd.DataFrame(m.exog, columns=m.exog_names); c = r.conf_int(); tahmin = len(X.columns) - 1
    print(f"n = {int(r.nobs)}; standart hata: {'kümeye dayanıklı' if a.kume else 'model' if a.lojistik else 'HC3 (dayanıklı)'}\n{'terim':<30}{'B':>9}{'SH':>8}{'OR %95 GA' if a.lojistik else '%95 GA':>18}{'p':>8}{'OR' if a.lojistik else 'VIF':>8}")
    for i, k in enumerate(X.columns):
        f = vif(X.values, i) if i and tahmin > 1 else np.nan
        print(f"{k:<30}{v(r.params[k], 3):>9}{v(r.bse[k], 3):>8}{ga(np.exp(c.loc[k].values) if a.lojistik else c.loc[k].values):>18}{('<0,001' if r.pvalues[k] < .001 else v(r.pvalues[k], 3)):>8}{v(np.exp(r.params[k]) if a.lojistik else f):>8}")
        if f > 5:
            NOT.append(f"{k}: VIF = {v(f)}, çoklu doğrusallık.")
    if a.lojistik:
        ol = min(m.endog.sum(), len(m.endog) - m.endog.sum()) / max(tahmin, 1); yaz(a, "Lojistik regresyon", int(r.nobs), f"{a.formul}: LR χ²({int(r.df_model)}) = {v(r.llr)}, {pf(r.llr_pvalue)}, McFadden R² = {v(r.prsquared)}", r.llr_pvalue, f"R2={r.prsquared:.3f}")
        if ol < 10:
            NOT.append(f"Yordayıcı başına {v(ol, 1)} olay: kestirim kararsız olabilir.")
        return
    f = r.f_test(np.eye(len(X.columns))[1:]) if tahmin else None
    yaz(a, "Doğrusal regresyon", int(r.nobs), f"{a.formul}: F({tahmin}; {v(f.df_denom, 0)}) = {v(float(np.squeeze(f.fvalue)))}, {pf(float(f.pvalue))}, R² = {v(r.rsquared)}, düzeltilmiş R² = {v(r.rsquared_adj)}", float(f.pvalue), f"R2={r.rsquared:.3f}")
    e = r.resid; print(f"  Artıklar: çarpıklık = {v(stats.skew(e))}, Breusch-Pagan {pf(het_breuschpagan(e, X.values)[1])}; Cook uzaklığı 4/n'yi aşan = {int((r.get_influence().cooks_distance[0] > 4 / len(e)).sum())}")
    if r.nobs / max(tahmin, 1) < 15:
        NOT.append("Yordayıcı başına 15'ten az kişi: kestirim kararsız olabilir.")
    NOT.append("Doğrusallığı artık-tahmin grafiğinde gözle denetleyin. Gözlemsel veride katsayı etki diye yazılmaz.")


def duzelt(a):
    from statsmodels.stats.multitest import multipletests
    s = [x for x in csv.DictReader(a.veri.open(encoding="utf-8-sig")) if x["hipotez"] in a.aile]; yok = set(a.aile) - {x["hipotez"] for x in s}
    if yok or not s:
        sys.exit(f"HATA: günlükte yok: {sorted(yok)}")
    q = multipletests([float(x["p"]) for x in s], method=a.yontem)[1]
    print(f"Aile: {len(s)} test, yöntem: {a.yontem}")
    for x, p in zip(s, q):
        print(f"  {x['hipotez']} {x['test']}: ham {pf(float(x['p']))} -> düzeltilmiş {pf(p)} | {x['sonuc'][:90]}")
    if len(s) > len(a.aile):
        print("UYARI: aynı hipotez için birden çok çalıştırma var; hepsi aileye girdi. Raporda hepsini açıklayın.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); alt = p.add_subparsers(dest="is_", required=True)
    for ad in ("betim", "fark", "esli", "iliski", "capraz", "regresyon", "duzelt"):
        x = alt.add_parser(ad); x.add_argument("veri", type=Path)
        if ad == "duzelt":
            x.add_argument("--aile", nargs="+", required=True); x.add_argument("--yontem", choices=["holm", "fdr_bh", "bonferroni"], default="holm"); continue
        x.add_argument("--hipotez", default="KESIF"); x.add_argument("--gunluk", type=Path, default=Path("analiz_gunlugu.csv"))
        if ad == "betim":
            x.add_argument("--sutun", nargs="+")
        if ad == "regresyon":
            x.add_argument("--formul", required=True); x.add_argument("--lojistik", action="store_true"); x.add_argument("--kume")
        elif ad != "betim":
            x.add_argument("--y", nargs=1 if ad in ("fark", "capraz") else "+", required=True)
        if ad in ("betim", "fark", "capraz"):
            x.add_argument("--grup", required=ad != "betim")
        if ad in ("fark", "esli", "iliski"):
            x.add_argument("--sirali", action="store_true")
    a = p.parse_args()
    if a.is_ == "duzelt":
        return duzelt(a)
    kod = 0
    try:
        globals()[a.is_](a, oku(a.veri))
    except Exception as e:  # formül ve ayrışma hataları farklı kütüphanelerden gelir
        print("HATA:", type(e).__name__, e); kod = 2
    finally:  # hesap yarıda kalsa da görülen her sonuç günlüğe girer
        if SONUC:
            yeni = not a.gunluk.exists()
            with a.gunluk.open("a", newline="", encoding="utf-8-sig" if yeni else "utf-8") as f:
                w = csv.writer(f)
                if yeni:
                    w.writerow(["zaman", "hipotez", "komut", "test", "ayrinti", "n", "sonuc", "p", "etki"])
                w.writerows(SONUC)
            print(f"Günlüğe yazıldı: {a.gunluk} ({a.hipotez})")
    if NOT:
        print("\nNOTLAR\n" + "\n".join("- " + x for x in dict.fromkeys(NOT)))
    return kod


if __name__ == "__main__":
    sys.exit(main())
