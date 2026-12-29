"""Ölçek analizi: madde istatistikleri, güvenirlik, açımlayıcı ve doğrulayıcı faktör analizi, ölçme değişmezliği. Ağa çıkmaz.
python olcek.py madde veri.csv --maddeler M1-M10 [--ters M3 M7 --aralik 1 5]
python olcek.py afa   veri.csv --maddeler M1-M20 [--faktor 3] [--dondurme oblimin|varimax] [--polikorik]
python olcek.py dfa   veri.csv --model model.txt [--klasor cikti]
python olcek.py degismezlik veri.csv --model model.txt --grup cinsiyet [--serbest M3 M7]
model.txt: her satırda  Kaygi: M1, M2, M3
Eksik verisi olan satırlar çıkarılır ve sayısı yazılır. Tahmin: en çok olabilirlik (ML). numpy, scipy, pandas ister."""
import argparse, json, re, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
try:
    import numpy as np, pandas as pd
    from scipy import optimize, stats
except ImportError as e:
    sys.exit(f"HATA: {e.name} kurulu değil. Kullanıcı onaylarsa: python -m pip install numpy scipy pandas openpyxl")

U = []
v = lambda x, n=3: "-" if x is None or not np.isfinite(x) else f"{x:.{n}f}".replace(".", ",")
pf = lambda p: "p < 0,001" if p < .001 else "p = " + v(p)


def oku(yol):
    if yol.suffix.lower() in (".xlsx", ".xls"):
        return pd.read_excel(yol)
    for k in ("utf-8-sig", "cp1254"):
        try:
            ilk = yol.read_text(encoding=k).splitlines()[0]
            ay = max(";\t,", key=ilk.count)
            return pd.read_csv(yol, sep=ay, encoding=k, decimal="," if ay != "," else ".")
        except UnicodeDecodeError:
            pass


def ac(maddeler, sutun):
    c = []
    for m in maddeler:
        a = re.fullmatch(r"(.*?)(\d+)-(.*?)(\d+)", m)
        if m in sutun:
            c.append(m)
        elif a and a[1] == a[3]:
            c += [next((s for s in (f"{a[1]}{i}", f"{a[1]}{i:02d}") if s in sutun), f"{a[1]}{i}") for i in range(int(a[2]), int(a[4]) + 1)]
        else:
            c.append(m)
    yok = [x for x in c if x not in sutun]
    if yok:
        sys.exit(f"HATA: sütun yok: {yok}. Dosyadakiler: {list(sutun)[:60]}")
    return list(dict.fromkeys(c))


def hazirla(d, m, ters=(), aralik=None):
    try:
        x = d[m].apply(pd.to_numeric)
    except (ValueError, TypeError) as e:
        sys.exit(f"HATA: maddeler sayısal değil: {e}")
    if ters:
        if not aralik:
            sys.exit("HATA: --ters için --aralik EN_AZ EN_COK gerekir")
        x[list(ters)] = sum(aralik) - x[list(ters)]
    if aralik and ((x < aralik[0]) | (x > aralik[1])).any().any():
        sys.exit(f"HATA: aralık dışı değer: {[c for c in m if ((x[c] < aralik[0]) | (x[c] > aralik[1])).any()]}")
    t = x.dropna()
    print(f"n = {len(t)} (eksik verisi olan {len(x) - len(t)} satır çıkarıldı)")
    if len(x) and (len(x) - len(t)) / len(x) > .05:
        U.append("Satırların %5'inden fazlası eksik veri nedeniyle çıktı: çoklu atama veya FIML düşünün.")
    if len(t) <= len(m) + 1:
        sys.exit("HATA: madde sayısına göre çok az satır")
    sabit = [c for c in m if t[c].std() == 0]
    if sabit:
        sys.exit(f"HATA: hiç değişmeyen madde: {sabit}")
    return t


def alfa(R):
    k = len(R)
    return k / (k - 1) * (1 - np.trace(R) / R.sum())


def tek_faktor(R):
    return faktorle(R, 1)[0][:, 0]


def faktorle(R, m):
    """MINRES: köşegen dışı artıkların kareleri en küçük"""
    p, dis = len(R), ~np.eye(len(R), dtype=bool)
    w, V = np.linalg.eigh(R); L0 = V[:, -m:][:, ::-1] * np.sqrt(np.maximum(w[-m:][::-1], .05)) * .8
    def f(x):
        L = x.reshape(p, m); E = (R - L @ L.T) * dis
        return (E**2).sum() / 2, (-2 * E @ L).ravel()
    c = optimize.minimize(f, L0.ravel(), jac=True, method="L-BFGS-B", options={"maxiter": 5000, "ftol": 1e-14, "gtol": 1e-9})
    L = c.x.reshape(p, m)
    w, V = np.linalg.eigh(L.T @ L); L = L @ V[:, ::-1]
    L = L * np.where(L.sum(0) < 0, -1, 1)
    return L, 1 - (L**2).sum(1)


def dondur(L, tur):
    """GPA (Bernaards ve Jennrich, 2005), Kaiser normalleştirmesiyle. Yük örüntüsü ve faktör korelasyonları"""
    p, m = L.shape
    if m == 1:
        return L, np.eye(1)
    h = np.sqrt((L**2).sum(1))[:, None]; A = L / h
    N = np.ones((m, m)) - np.eye(m)
    def olcut(B):
        if tur == "varimax":
            Q = B**2 - (B**2).mean(0); return -(Q**2).sum() / 4, -B * Q
        return ((B**2) * (B**2 @ N)).sum() / 4, B * (B**2 @ N)
    en, rng = None, np.random.default_rng(1)
    for d in range(10):
        T = np.eye(m) if d == 0 else np.linalg.qr(rng.normal(size=(m, m)))[0]
        a = 1.0
        hesap = (lambda T: A @ T) if tur == "varimax" else (lambda T: A @ np.linalg.inv(T).T)
        B = hesap(T); f, G_ = olcut(B)
        for _ in range(3000):
            G = A.T @ G_ if tur == "varimax" else -(B.T @ G_ @ np.linalg.inv(T)).T
            if tur == "varimax":
                M = T.T @ G; Gp = G - T @ (M + M.T) / 2
            else:
                Gp = G - T * (T * G).sum(0)
            s = np.sqrt((Gp**2).sum())
            if s < 1e-7:
                break
            a *= 2
            for _ in range(30):
                X = T - a * Gp
                if tur == "varimax":
                    u, _, w = np.linalg.svd(X); Tn = u @ w
                else:
                    Tn = X / np.sqrt((X**2).sum(0))
                B = hesap(Tn); fn, G_ = olcut(B)
                if fn < f - .5 * s**2 * a:
                    break
                a /= 2
            T, f = Tn, fn
        if en is None or f < en[0] - 1e-9:
            en = (f, B * h, np.eye(m) if tur == "varimax" else T.T @ T)
    _, L, F = en
    s = np.where(L.sum(0) < 0, -1, 1); L = L * s; F = F * np.outer(s, s)
    o = np.argsort(-(L**2).sum(0))
    return L[:, o], F[np.ix_(o, o)]


def polikorik(X):
    """İki aşamalı polikorik korelasyon; sıralı maddeler için"""
    from scipy.stats import multivariate_normal as mv
    n, p = X.shape; es, kod = [], []
    for j in range(p):
        d, k = np.unique(X[:, j], return_inverse=True)
        if len(d) > 10:
            sys.exit("HATA: polikorik için maddede en çok 10 seçenek olmalı")
        es.append(np.r_[-8, stats.norm.ppf(np.cumsum(np.bincount(k))[:-1] / n), 8]); kod.append(k)
    dugum, agir = np.polynomial.legendre.leggauss(24)
    def Phi2(a, b, r):  # Drezner: tek boyutlu integral
        t = (dugum + 1) * r / 2
        A, B = a[:, None, None], b[None, :, None]
        return stats.norm.cdf(a)[:, None] * stats.norm.cdf(b)[None] + (np.exp(-(A**2 - 2 * A * B * t + B**2) / (2 * (1 - t**2))) / np.sqrt(1 - t**2) * agir).sum(-1) * r / (4 * np.pi)
    R = np.eye(p)
    for i in range(p):
        for j in range(i):
            T = np.zeros((len(es[i]) - 1, len(es[j]) - 1)); np.add.at(T, (kod[i], kod[j]), 1)
            f = lambda r: -(T * np.log(np.maximum(np.diff(np.diff(Phi2(es[i], es[j], r), axis=0), axis=1), 1e-12))).sum()
            R[i, j] = R[j, i] = optimize.minimize_scalar(f, bounds=(-.98, .98), method="bounded").x
    w, V = np.linalg.eigh(R)
    if w[0] < 1e-6:
        U.append("Polikorik matris pozitif tanımlı değildi, düzeltildi (smoothing).")
        R = V * np.maximum(w, 1e-4) @ V.T; d = np.sqrt(np.diag(R)); R /= np.outer(d, d)
    return R


def carpiklik(t):
    s, k = stats.skew(t, bias=False), stats.kurtosis(t, bias=False)
    if (np.abs(s) > 2).any() or (np.abs(k) > 7).any():
        U.append("Çarpıklığı 2'yi veya basıklığı 7'yi aşan madde var: ML ki-kare ve standart hataları güvenilmez.")
    return s, k


def madde(a, d):
    m = ac(a.maddeler, d.columns); t = hazirla(d, m, ac(a.ters, d.columns) if a.ters else (), a.aralik)
    S, R = t.cov().values, t.corr().values
    s, k = carpiklik(t)
    print(f"\n{'madde':<14}{'ort':>7}{'SS':>7}{'çarp':>7}{'bas':>7}{'taban%':>8}{'tavan%':>8}{'düz.r':>7}{'silinirse alfa':>16}")
    for i, c in enumerate(m):
        kalan = [j for j in range(len(m)) if j != i]
        r = np.corrcoef(t[c], t.iloc[:, kalan].sum(axis=1))[0, 1]
        al = alfa(S[np.ix_(kalan, kalan)]) if len(kalan) > 1 else np.nan
        en, cok = (a.aralik or (t.min().min(), t.max().max()))
        print(f"{c:<14}{v(t[c].mean(), 2):>7}{v(t[c].std(), 2):>7}{v(s[i], 2):>7}{v(k[i], 2):>7}{v((t[c] == en).mean() * 100, 1):>8}{v((t[c] == cok).mean() * 100, 1):>8}{v(r, 2):>7}{v(al):>16}")
        if r < 0:
            U.append(f"{c}: madde-toplam ilişkisi eksi, ters puanlanması unutulmuş olabilir.")
        elif r < .3:
            U.append(f"{c}: madde-toplam ilişkisi 0,30'un altında.")
    al = alfa(S)
    if len(m) > 2:
        L = tek_faktor(S / np.outer(*[np.sqrt(np.diag(S))] * 2)) * np.sqrt(np.diag(S))
        rng = np.random.default_rng(1); X = t.values; b = []
        for _ in range(500):
            Y = X[rng.integers(0, len(X), len(X))]; sb = np.cov(Y.T); ss = np.sqrt(np.diag(sb))
            if (ss > 0).all():
                l = tek_faktor(sb / np.outer(ss, ss)) * ss
                b.append((alfa(sb), l.sum() ** 2 / sb.sum()))
        g = np.percentile(b, [2.5, 97.5], axis=0)
        print(f"\nCronbach alfa = {v(al)} [%95 GA {v(g[0, 0])}; {v(g[1, 0])}]\nMcDonald omega (tek faktör) = {v(L.sum() ** 2 / S.sum())} [{v(g[0, 1])}; {v(g[1, 1])}]  (500 bootstrap)")
    else:
        r = R[0, 1]; print(f"\nİki madde: alfa = {v(al)}, Spearman-Brown = {v(2 * r / (1 + r))}")
    U.append("Alfa ve omega tek boyutlu puan içindir: alt boyutları ayrı ayrı çalıştırın. Güvenirlik geçerlik kanıtı değildir.")


def afa(a, d):
    m = ac(a.maddeler, d.columns); t = hazirla(d, m, ac(a.ters, d.columns) if a.ters else (), a.aralik)
    n, p = t.shape; carpiklik(t)
    R = polikorik(t.values) if a.polikorik else t.corr().values
    print("Korelasyon:", "polikorik" if a.polikorik else "Pearson")
    if not a.polikorik and t.nunique().max() <= 5:
        U.append("Maddeler en çok 5 seçenekli: --polikorik ile de çalıştırıp karşılaştırın.")
    T = np.linalg.inv(R); q = T / np.sqrt(np.outer(np.diag(T), np.diag(T))); np.fill_diagonal(q, 0)
    r2 = R - np.eye(p); kmo = (r2**2).sum() / ((r2**2).sum() + (q**2).sum())
    msa = (r2**2).sum(0) / ((r2**2).sum(0) + (q**2).sum(0))
    ki = -(n - 1 - (2 * p + 5) / 6) * np.linalg.slogdet(R)[1]; sd = p * (p - 1) // 2
    print(f"KMO = {v(kmo, 2)} (en düşük madde: {m[msa.argmin()]} {v(msa.min(), 2)}); Bartlett χ²({sd}) = {v(ki, 2)}, {pf(stats.chi2.sf(ki, sd))}")
    if kmo < .6:
        U.append("KMO 0,60'ın altında: veri faktör analizine uygun değil.")
    if n < 200:
        U.append(f"n = {n}: yükler düşükse çözüm kararsız olabilir.")
    oz = np.linalg.eigvalsh(R)[::-1]; rng = np.random.default_rng(1)
    P = np.percentile([np.linalg.eigvalsh(np.corrcoef(rng.normal(size=(n, p)).T))[::-1] for _ in range(500)], 95, axis=0)
    say = int(np.argmin(np.r_[oz > P, False]))
    ko = []
    for k in range(0, min(p - 1, p // 2 + 1)):
        w, V = np.linalg.eigh(R); C = V[:, ::-1][:, :k] * np.sqrt(w[::-1][:k]); K = R - C @ C.T; dd = np.sqrt(np.maximum(np.diag(K), 1e-9)); K = K / np.outer(dd, dd)
        ko.append(((K**2).sum() - p) / (p * (p - 1)))
    print("Özdeğer / paralel analiz %95:", "; ".join(f"{v(x, 2)}/{v(y, 2)}" for x, y in list(zip(oz, P))[:min(p, 8)]))
    print(f"Önerilen faktör sayısı: paralel analiz {say}, MAP {int(np.argmin(ko))}")
    k = a.faktor or max(1, say)
    if (p - k) ** 2 - (p + k) < 0:
        sys.exit(f"HATA: {p} maddeyle {k} faktör kestirilemez")
    L, u = faktorle(R, k); L, F = dondur(L, a.dondurme)
    h = np.einsum("ij,jk,ik->i", L, F, L)
    print(f"\n{k} faktör, MINRES, {a.dondurme if k > 1 else 'döndürme yok'}\n{'madde':<14}" + "".join(f"{'F' + str(i + 1):>8}" for i in range(k)) + f"{'h²':>8}")
    for i, c in enumerate(m):
        print(f"{c:<14}" + "".join(f"{v(x, 2) + ('*' if abs(x) >= .4 else ' '):>8}" for x in L[i]) + f"{v(h[i], 2):>8}")
        x = np.sort(np.abs(L[i]))[::-1]
        if x[0] < .4:
            U.append(f"{c}: hiçbir faktörde 0,40'a ulaşmıyor.")
        elif k > 1 and x[1] >= .3 and x[0] - x[1] < .2:
            U.append(f"{c}: iki faktöre birden yükleniyor.")
    print("Açıklanan toplam varyans: %" + v(h.sum() / p * 100, 1))
    if k > 1 and a.dondurme != "varimax":
        print("Faktör korelasyonları:\n" + "\n".join("  " + " ".join(f"{v(x, 2):>6}" for x in s) for s in F))
    if h.max() >= 1:
        U.append("Heywood durumu (ortak varyans 1'i aşıyor): faktör sayısını azaltın veya maddeyi inceleyin.")
    U.append("DFA'yı bu örneklemde değil yeni bir örneklemde yapın.")


def modeloku(p, sutun):
    f = {}
    for s in p.read_text(encoding="utf-8-sig").splitlines():
        if s.strip() and not s.strip().startswith("#"):
            a, _, b = s.partition(":" if ":" in s else "=~"); f[a.strip()] = ac([x.strip() for x in re.split(r"[,+;]", b) if x.strip()], sutun)
    h = [x for y in f.values() for x in y]
    if not f or len(set(h)) < len(h):
        sys.exit("HATA: model boş veya bir madde iki faktörde (çapraz yük desteklenmiyor)")
    az = [a for a, b in f.items() if len(b) < 3]
    if az and len(f) == 1 or any(len(b) < 2 for b in f.values()):
        sys.exit("HATA: faktör başına en az iki, tek faktörde en az üç madde gerekir")
    if az:
        U.append(f"İki maddeli faktör: {az}. Çözüm kırılgan olur.")
    return f, h


def kestir(gr, f, h, duzey="yapisal", serbest=()):
    """Çok gruplu DFA, ML, ortalama yapısıyla. gr: [(n, S, ort)] ; S, n'e bölünür"""
    p, m, G = len(h), len(f), len(gr); hangi = np.array([i for i, b in enumerate(f.values()) for _ in b])
    sr, ic = [h.index(x) for x in serbest], np.arange(p)
    ust = np.triu_indices(m, 1); es = ["yapisal", "metrik", "skaler", "kati"].index(duzey)
    # Dizinler: her grubun yük, sabit, hata varyansı, faktör varyansı, kovaryansı, ortalaması
    n_, ix = 0, []
    def yeni(k):
        nonlocal n_
        n_ += k; return np.arange(n_ - k, n_)
    for g in range(G):
        o = {}
        for ad, s in (("L", 1), ("nu", 2), ("te", 3)):
            if g and es >= s:
                o[ad] = ix[0][ad].copy(); o[ad][sr] = yeni(len(sr))
            else:
                o[ad] = yeni(p)
        o["cov"] = yeni(m * (m - 1) // 2)
        o["psi"] = yeni(m) if g and es >= 1 else None
        o["al"] = yeni(m) if g and es >= 2 else None
        ix.append(o)
    N = sum(g[0] for g in gr); x0 = np.zeros(n_)
    for o, (n, S, mu) in zip(ix, gr):
        x0[o["L"]] = .7 * np.sqrt(np.diag(S)); x0[o["te"]] = .5 * np.diag(S); x0[o["nu"]] = mu; x0[o["cov"]] = .3
        if o["psi"] is not None:
            x0[o["psi"]] = 1
    ld = [np.linalg.slogdet(g[1])[1] for g in gr]
    # Yük işareti: her faktörün ilk maddesiyle ilişkisine göre
    for a in range(m):
        i = np.where(hangi == a)[0]; x0[ix[0]["L"][i]] *= np.where(gr[0][1][i[0], i] < 0, -1, 1)
    def acik(x, o):
        L = np.zeros((p, m)); L[ic, hangi] = x[o["L"]]
        F = np.eye(m) if o["psi"] is None else np.diag(x[o["psi"]]); F[ust] = x[o["cov"]]; F.T[ust] = x[o["cov"]]
        return L, F, x[o["te"]], x[o["nu"]], np.zeros(m) if o["al"] is None else x[o["al"]]
    def amac(x):
        top, gd = 0, np.zeros(n_)
        for o, (n, S, mu), l in zip(ix, gr, ld):
            L, F, te, nu, al = acik(x, o); Si = L @ F @ L.T + np.diag(te)
            try:
                C = np.linalg.cholesky(Si)
            except np.linalg.LinAlgError:
                return 1e10, np.zeros(n_)
            I = np.linalg.inv(Si); d = mu - nu - L @ al; w = n / N
            top += w * (2 * np.log(np.diag(C)).sum() + (S * I).sum() - l - p + d @ I @ d)
            D = I - I @ (S + np.outer(d, d)) @ I; r = -2 * I @ d
            gL = 2 * D @ L @ F + np.outer(r, al); gF = L.T @ D @ L
            for k, q in (("L", gL[ic, hangi]), ("te", np.diag(D)), ("nu", r), ("cov", 2 * gF[ust]), ("psi", np.diag(gF)), ("al", L.T @ r)):
                if o[k] is not None:
                    np.add.at(gd, o[k], w * q)
        return top, gd
    # ölçekleme için iki aşama
    c = optimize.minimize(amac, x0, jac=True, method="BFGS", options={"maxiter": 3000, "gtol": 1e-7})
    c = optimize.minimize(amac, c.x, jac=True, method="BFGS", options={"maxiter": 3000, "gtol": 1e-8})
    if np.abs(c.jac).max() > 1e-4 or c.fun > 1e9:
        raise RuntimeError(f"{duzey} modeli yakınsamadı: örneklem küçük veya model veriye uymuyor")
    ki = N * c.fun; sd = G * p * (p + 3) // 2 - n_
    kib = sum(n * (np.log(np.diag(S)).sum() - l) for (n, S, _), l in zip(gr, ld)); sdb = G * p * (p - 1) // 2
    fark = max(ki - sd, 0); tb = max(kib - sdb, fark, 1e-12)
    r = {"chi2": ki, "sd": sd, "p": float(stats.chi2.sf(ki, sd)) if sd else np.nan, "CFI": 1 - fark / tb,
         "TLI": ((kib / sdb) - (ki / sd)) / ((kib / sdb) - 1) if sd else np.nan, "RMSEA": np.sqrt(G * fark / (sd * N)) if sd else 0}
    def nc(q):
        if not sd or stats.chi2.cdf(ki, sd) < q:
            return 0
        return np.sqrt(G * optimize.brentq(lambda l: stats.ncx2.cdf(ki, sd, l) - q if l else stats.chi2.cdf(ki, sd) - q, 0, ki * 5 + 100) / (sd * N))
    r["RMSEA_GA"] = [nc(.95), nc(.05)]
    sr_ = 0
    for o, (n, S, mu) in zip(ix, gr):
        L, F, te, nu, al = acik(c.x, o); Si = L @ F @ L.T + np.diag(te); s = np.sqrt(np.diag(S))
        E = (S - Si) / np.outer(s, s); e = (mu - nu - L @ al) / s
        sr_ += n / N * np.sqrt(((E[np.tril_indices(p)]**2).sum() + (e**2).sum()) / (p * (p + 1) / 2 + (p if G > 1 else 0)))
    r["SRMR"] = sr_; r["par"] = n_; r["N"] = N
    return r, c.x, ix, acik, amac


def goster(r):
    return (f"χ²({r['sd']}) = {v(r['chi2'])}, {pf(r['p']) if r['sd'] else ''}; CFI = {v(r['CFI'])}; TLI = {v(r['TLI'])}; "
            f"RMSEA = {v(r['RMSEA'])} [%90 GA {v(r['RMSEA_GA'][0])}; {v(r['RMSEA_GA'][1])}]; SRMR = {v(r['SRMR'])}")


def ozet(t):
    X = t.values.astype(float); return len(X), np.cov(X.T, bias=True), X.mean(0)


def dfa(a, d):
    f, h = modeloku(a.model, d.columns); t = hazirla(d, h); carpiklik(t); p, m = len(h), len(f)
    if t.nunique().max() < 5:
        U.append("Maddeler 5'ten az seçenekli: ML uygun değil, sıralı veri için WLSMV gerekir (R lavaan).")
    elif t.nunique().max() == 5:
        U.append("5 seçenekli maddelerde ML kabul edilir ama çarpık dağılımda WLSMV veya MLR (R lavaan) daha güvenlidir.")
    r, x, ix, acik, amac = kestir([ozet(t)], f, h)
    # Standart hatalar: beklenen değil gözlenen bilgi, gradyan farkından
    H = np.zeros((len(x),) * 2)
    for i in range(len(x)):
        e = np.zeros(len(x)); e[i] = 1e-5 * max(1, abs(x[i])); H[i] = (amac(x + e)[1] - amac(x - e)[1]) / (2 * e[i])
    V = np.linalg.inv(r["N"] / 2 * (H + H.T) / 2)
    L, F, te, *_ = acik(x, ix[0]); hangi = L.nonzero()[1]; l = x[ix[0]["L"]]; z = l / np.sqrt(l**2 + te)
    print("\nUyum:", goster(r), "\n")
    print(f"{'faktör':<14}{'madde':<12}{'yük':>8}{'SH':>8}{'z':>8}{'std.yük':>9}{'R²':>7}")
    ad = list(f)
    for i, c in enumerate(h):
        sh = np.sqrt(V[ix[0]["L"][i], ix[0]["L"][i]])
        print(f"{ad[hangi[i]]:<14}{c:<12}{v(l[i]):>8}{v(sh):>8}{v(l[i] / sh, 2):>8}{v(z[i], 2):>9}{v(z[i]**2, 2):>7}")
        if te[i] <= 0:
            U.append(f"{c}: hata varyansı eksi (Heywood): model sorunlu.")
        elif abs(z[i]) < .4:
            U.append(f"{c}: standart yük 0,40'ın altında.")
    R = np.abs(t.corr().values); o = {}
    print(f"\n{'faktör':<14}{'alfa':>7}{'omega/CR':>10}{'AVE':>7}")
    for k, b in f.items():
        i = [h.index(q) for q in b]; ave = (z[i] ** 2).mean(); w = l[i].sum() ** 2 / (l[i].sum() ** 2 + te[i].sum())
        o[k] = {"alfa": alfa(t[b].cov().values), "omega": w, "AVE": ave}; print(f"{k:<14}{v(o[k]['alfa'], 2):>7}{v(w, 2):>10}{v(ave, 2):>7}")
        if ave < .5:
            U.append(f"{k}: AVE 0,50'nin altında, yakınsak geçerlik zayıf.")
    if m > 1:
        print("\nFaktör korelasyonu (HTMT)")
    for q in range(m):
        for s in range(q):
            i, j = [h.index(y) for y in f[ad[q]]], [h.index(y) for y in f[ad[s]]]
            ic = lambda k: R[np.ix_(k, k)][np.triu_indices(len(k), 1)].mean(); ht = R[np.ix_(i, j)].mean() / np.sqrt(ic(i) * ic(j))
            print(f"  {ad[s]} - {ad[q]}: {v(F[q, s], 2)} ({v(ht, 2)})")
            if ht > .85:
                U.append(f"{ad[s]} ile {ad[q]}: HTMT 0,85'i aşıyor, ayırt edici geçerlik zayıf.")
            if abs(F[q, s]) > 1:
                U.append(f"{ad[s]} - {ad[q]}: korelasyon 1'i aşıyor, model sorunlu.")
    Si = L @ F @ L.T + np.diag(te); S = ozet(t)[1]; s = np.sqrt(np.diag(S)); E = np.tril((S - Si) / np.outer(s, s), -1)
    en = np.argsort(-np.abs(E).ravel())[:5]
    print("\nEn büyük artık korelasyonlar:", "; ".join(f"{h[i]}-{h[j]} {v(E[i, j], 2)}" for i, j in zip(*np.unravel_index(en, E.shape))))
    U.append("Uyumu düzeltmek için kuramsal gerekçe olmadan hata kovaryansı ekleme; eklenirse hepsi raporlanır.")
    if a.klasor:
        a.klasor.mkdir(parents=True, exist_ok=True)
        (a.klasor / "dfa.json").write_text(json.dumps({"uyum": r, "std_yuk": dict(zip(h, z)), "guvenirlik": o}, ensure_ascii=False, indent=1, default=float), encoding="utf-8")


def degismezlik(a, d):
    f, h = modeloku(a.model, d.columns)
    if a.grup not in d:
        sys.exit(f"HATA: sütun yok: {a.grup}")
    dd = d.dropna(subset=[a.grup]); t = hazirla(dd, h); g = dd.loc[t.index, a.grup]; gr, serbest = [], ac(a.serbest, h) if a.serbest else []
    for k, y in t.groupby(g):
        print(f"  {a.grup} = {k}: n = {len(y)}")
        if len(y) <= len(h) + 1:
            sys.exit("HATA: grupta madde sayısına göre çok az kişi var")
        if len(y) < 100:
            U.append(f"{k} grubunda n < 100.")
        gr.append(ozet(y))
    if len(gr) < 2:
        sys.exit("HATA: en az iki grup gerekir")
    if serbest:
        print("Serbest bırakılan (kısmi değişmezlik):", serbest)
    once, bitti, son = None, False, None
    for ad, k in (("Yapısal", "yapisal"), ("Metrik", "metrik"), ("Skaler", "skaler"), ("Katı", "kati")):
        r = kestir(gr, f, h, k, serbest)[0]
        s = f"\n{ad}: {goster(r)}"
        if once:
            dk, ds, dc, dr = r["chi2"] - once["chi2"], r["sd"] - once["sd"], once["CFI"] - r["CFI"], r["RMSEA"] - once["RMSEA"]
            ok = dc <= .01 and dr <= .015
            s += f"\n   Δχ²({ds}) = {v(dk)}, {pf(stats.chi2.sf(max(dk, 0), ds))}; CFI düşüşü = {v(dc)}; RMSEA artışı = {v(dr)} -> {'sağlandı' if ok else 'SAĞLANMADI'}"
            bitti |= not ok
        else:
            bitti = r["CFI"] < .9 or r["RMSEA"] > .1
            if bitti:
                s += "\n   Temel modelin uyumu yetersiz: önce model düzeltilmeli."
        if not bitti:
            son = ad
        print(s); once = r
        if bitti:
            print("   Sonraki düzeyler sınanmadı."); break
    print(f"\nUlaşılan düzey: {son or 'yok'}. " + {"Yapısal": "Ortalamalar da ilişkiler de karşılaştırılamaz.", "Metrik": "İlişkiler karşılaştırılabilir, ortalamalar karşılaştırılamaz.",
          "Skaler": "Örtük ortalamalar karşılaştırılabilir.", "Katı": "Gözlenen puanlar da karşılaştırılabilir."}.get(son, "Gruplar karşılaştırılamaz."))
    U.append("Ölçütler: CFI düşüşü en çok 0,010, RMSEA artışı en çok 0,015 (Chen, 2007). Küçük örneklemde yumuşaktır.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); alt = p.add_subparsers(dest="is_", required=True)
    for ad in ("madde", "afa", "dfa", "degismezlik"):
        x = alt.add_parser(ad); x.add_argument("veri", type=Path)
        if ad in ("madde", "afa"):
            x.add_argument("--maddeler", nargs="+", required=True); x.add_argument("--ters", nargs="+"); x.add_argument("--aralik", type=float, nargs=2)
        else:
            x.add_argument("--model", type=Path, required=True)
        if ad == "afa":
            x.add_argument("--faktor", type=int); x.add_argument("--dondurme", choices=["oblimin", "varimax"], default="oblimin"); x.add_argument("--polikorik", action="store_true")
        if ad == "dfa":
            x.add_argument("--klasor", type=Path)
        if ad == "degismezlik":
            x.add_argument("--grup", required=True); x.add_argument("--serbest", nargs="+")
    a = p.parse_args()
    try:
        globals()[a.is_](a, oku(a.veri))
    except (OSError, RuntimeError, np.linalg.LinAlgError, pd.errors.ParserError) as e:
        print("HATA:", e); return 2
    print("\nNOTLAR\n" + "\n".join("- " + x for x in U))


if __name__ == "__main__":
    sys.exit(main())
