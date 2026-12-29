"""Meta-analiz: etki büyüklüklerini hesaplar, birleştirir, orman ve huni grafiği çizer. Ağa çıkmaz. numpy, scipy, matplotlib ister.
python meta.py veri.csv --olcu smd|md|or|rr|r|genel --klasor meta [--alt-grup sutun] [--model rastgele|sabit] [--yon "Uygulama lehine"]
Sütunlar (ilk sütun: calisma):
  smd, md: n1 ort1 ss1 n2 ort2 ss2   (1 uygulama, 2 karşılaştırma)
  or, rr : olay1 n1 olay2 n2
  r      : r n
  genel  : etki sh                   (hazır etki; oran ise logaritması)
Virgül veya noktalı virgülle ayrılmış CSV okunur; ondalık virgül kabul edilir."""
import argparse, csv, json, math, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
try:
    import numpy as np
    from scipy import optimize, stats
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except ImportError as e:
    sys.exit(f"HATA: {e.name} kurulu değil. Kullanıcı onaylarsa: python -m pip install numpy scipy matplotlib")

GEREK = {"smd": "n1 ort1 ss1 n2 ort2 ss2", "md": "n1 ort1 ss1 n2 ort2 ss2", "or": "olay1 n1 olay2 n2", "rr": "olay1 n1 olay2 n2", "r": "r n", "genel": "etki sh"}
AD = {"smd": "Hedges g", "md": "Ortalama farkı", "or": "Olasılık oranı (OR)", "rr": "Risk oranı (RR)", "r": "Korelasyon (r)", "genel": "Etki"}


def etki(o, s):
    """(etki, varyans) analiz ölçeğinde: oranlar log, r Fisher z"""
    if o in ("smd", "md"):
        n1, m1, s1, n2, m2, s2 = s
        if min(n1, n2) < 2 or min(s1, s2) <= 0:
            raise ValueError("n en az 2, SS sıfırdan büyük olmalı")
        if o == "md":
            return m1 - m2, s1**2 / n1 + s2**2 / n2
        sd = n1 + n2 - 2
        d = (m1 - m2) / math.sqrt(((n1 - 1) * s1**2 + (n2 - 1) * s2**2) / sd)
        j = math.exp(math.lgamma(sd / 2) - math.lgamma((sd - 1) / 2)) / math.sqrt(sd / 2)
        g = j * d
        return g, 1 / n1 + 1 / n2 + g**2 / (2 * (n1 + n2))
    if o in ("or", "rr"):
        a, n1, c, n2 = s
        if not (0 <= a <= n1 and 0 <= c <= n2 and n1 > 0 and n2 > 0):
            raise ValueError("olay sayısı 0 ile n arasında olmalı")
        if (a == 0 and c == 0) or (a == n1 and c == n2):
            raise ValueError("iki grupta da olay yok veya herkeste var: oran hesaplanamaz")
        b, d = n1 - a, n2 - c
        if min(a, b, c, d) == 0:
            a, b, c, d = a + .5, b + .5, c + .5, d + .5
        if o == "or":
            return math.log(a * d / (b * c)), 1 / a + 1 / b + 1 / c + 1 / d
        return math.log((a / (a + b)) / (c / (c + d))), 1 / a - 1 / (a + b) + 1 / c - 1 / (c + d)
    if o == "r":
        r, n = s
        if not (-1 < r < 1 and n > 3):
            raise ValueError("r -1 ile 1 arasında, n 3'ten büyük olmalı")
        return math.atanh(r), 1 / (n - 3)
    if s[1] <= 0:
        raise ValueError("sh sıfırdan büyük olmalı")
    return s[0], s[1] ** 2


def birlestir(y, v, model="rastgele"):
    k, w = len(y), 1 / v
    sabit = (w * y).sum() / w.sum()
    Q = float((w * (y - sabit) ** 2).sum())
    t2 = 0.0
    if model == "rastgele" and k > 1:
        def reml(t):
            u = 1 / (v + t); m = (u * y).sum() / u.sum()
            return .5 * (np.log(v + t).sum() + math.log(u.sum()) + (u * (y - m) ** 2).sum())
        ust = max(10 * np.var(y, ddof=1), 10 * v.max(), 1e-6)
        c = optimize.minimize_scalar(reml, bounds=(0, ust), method="bounded", options={"xatol": 1e-10 * max(1, ust)})
        t2 = float(c.x) if c.fun < reml(0) - 1e-12 else 0.0
    u = 1 / (v + t2)
    m, sh = float((u * y).sum() / u.sum()), float(1 / math.sqrt(u.sum()))
    r = {"k": k, "etki": m, "sh": sh, "tau2": t2, "Q": Q, "Q_sd": k - 1, "Q_p": float(stats.chi2.sf(Q, k - 1)) if k > 1 else None}
    if model == "rastgele" and k > 1:
        # Hartung-Knapp; dar çıkmasın diye düzeltme çarpanı en az 1
        q = max(1.0, float((u * (y - m) ** 2).sum()) / (k - 1))
        sh2, t = sh * math.sqrt(q), stats.t.ppf(.975, k - 1)
        r.update(ga=[m - t * sh2, m + t * sh2], p=float(2 * stats.t.sf(abs(m / sh2), k - 1)), aralik="Hartung-Knapp (en az 1)")
        s2 = (k - 1) * w.sum() / (w.sum() ** 2 - (w**2).sum())
        r["I2"] = 100 * t2 / (t2 + s2)
        if k > 2:
            t = stats.t.ppf(.975, k - 2); g = math.sqrt(t2 + sh**2)
            r["ongoru"] = [m - t * g, m + t * g]
    else:
        r.update(ga=[m - 1.959964 * sh, m + 1.959964 * sh], p=float(2 * stats.norm.sf(abs(m / sh))), aralik="Wald",
                 I2=max(0.0, 100 * (Q - k + 1) / Q) if k > 1 and Q > 0 else 0.0)
    return r, u / u.sum() * 100


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("veri", type=Path); p.add_argument("--olcu", choices=GEREK, required=True); p.add_argument("--klasor", type=Path, required=True)
    p.add_argument("--alt-grup"); p.add_argument("--model", choices=["rastgele", "sabit"], default="rastgele"); p.add_argument("--yon", default="")
    a = p.parse_args()
    metin = a.veri.read_text(encoding="utf-8-sig")
    ilk = metin.splitlines()[0]
    ay = max(";\t,", key=ilk.count)
    satir, hata = [], []
    for i, s in enumerate(csv.DictReader(metin.splitlines(), delimiter=ay), 2):
        s = {(k or "").strip().lower(): (v or "").strip() if isinstance(v, str) else v for k, v in s.items()}
        try:
            x = [float(s[k].replace(",", ".")) for k in GEREK[a.olcu].split()]
            if not all(map(math.isfinite, x)):
                raise ValueError("sonlu sayı değil")
            y, v = etki(a.olcu, x)
            satir.append((s["calisma"], y, v, (s[a.alt_grup.lower()] or "belirtilmemiş") if a.alt_grup else ""))
        except KeyError as e:
            sys.exit(f"HATA: sütun yok: {e}. Gerekenler: calisma {GEREK[a.olcu]}")
        except (ValueError, AttributeError) as e:
            hata.append(f"satır {i} ({s.get('calisma')}): {e}")
    if hata:
        print("HATA: düzeltilmeden hesap yapılmadı (çalışmayı sessizce dışarıda bırakmamak için):", *hata, sep="\n  "); return 2
    if len(satir) < 2:
        sys.exit("HATA: en az iki çalışma gerekir")
    ad, y, v = [s[0] for s in satir], np.array([s[1] for s in satir]), np.array([s[2] for s in satir])
    uyari = []
    if len(set(ad)) < len(ad):
        uyari.append("Aynı çalışma birden çok satırda: etkiler bağımsız değil. Tek sonuç seçin, birleştirin veya çok düzeyli model kullanın.")
    geri = {"or": math.exp, "rr": math.exp, "r": math.tanh}.get(a.olcu, float)
    f = lambda x: f"{geri(x):.2f}".replace(".", ",")
    ar = lambda g: f"[{f(g[0])}; {f(g[1])}]"
    pf = lambda x: "p < 0,001" if x < .001 else f"p = {x:.3f}".replace(".", ",")
    r, agirlik = birlestir(y, v, a.model)
    k = len(y)
    o = {"olcu": a.olcu, "model": a.model, "analiz_olcegi": "log" if a.olcu in ("or", "rr") else "Fisher z" if a.olcu == "r" else "ham", "genel": r}
    s = ["# Meta-analiz", "", f"Ölçü: {AD[a.olcu]}. Model: {a.model} etki" + (", tau² REML ile" if a.model == "rastgele" else "") + f". Çalışma: {k}. Güven aralığı: {r['aralik']}.", "",
         f"- **Birleşik etki:** {f(r['etki'])}, %95 GA {ar(r['ga'])}, {pf(r['p'])}"]
    if "ongoru" in r:
        s.append(f"- **Öngörü aralığı:** {ar(r['ongoru'])} (yeni bir çalışmada beklenen gerçek etki)")
    s.append(f"- **Heterojenlik:** Q({k - 1}) = {r['Q']:.2f}, {pf(r['Q_p'])}; I² = %{r['I2']:.1f}; tau² = {r['tau2']:.4f}".replace(".", ","))
    if k < 5:
        uyari.append("5'ten az çalışma: tau² ve öngörü aralığı çok belirsiz.")
    s += ["", "| Çalışma | Etki | %95 GA | Ağırlık |", "|---|---|---|---|"]
    s += [f"| {n} | {f(e)} | {ar([e - 1.96 * math.sqrt(q), e + 1.96 * math.sqrt(q)])} | %{str(round(float(w), 1)).replace(".", ",")} |" for n, e, q, w in zip(ad, y, v, agirlik)]
    if k > 2:
        bir = [(n, birlestir(np.delete(y, i), np.delete(v, i), a.model)[0]) for i, n in enumerate(ad)]
        o["birini_cikar"] = {n: [x["etki"], *x["ga"]] for n, x in bir}
        s += ["", "## Birini çıkarma", "", "| Çıkarılan | Etki | %95 GA |", "|---|---|---|"] + [f"| {n} | {f(x['etki'])} | {ar(x['ga'])} |" for n, x in bir]
        anlam = (r["ga"][0] > 0) != (r["ga"][1] > 0)
        fark = [n for n, x in bir if ((x["ga"][0] > 0) != (x["ga"][1] > 0)) != anlam]
        if fark:
            uyari.append("Sonuç tek çalışmaya bağlı: şunlardan biri çıkınca aralığın sıfırı (oranlarda 1'i) içerip içermediği değişiyor: " + ", ".join(fark))
    gruplar = {}
    if a.alt_grup:
        s += ["", f"## Alt grup: {a.alt_grup}", "", "| Grup | k | Etki | %95 GA | I² |", "|---|---|---|---|---|"]
        for g in dict.fromkeys(x[3] for x in satir):
            m = np.array([x[3] == g for x in satir])
            gruplar[g] = birlestir(y[m], v[m], a.model)[0]
            x = gruplar[g]
            s.append(f"| {g} | {x['k']} | {f(x['etki'])} | {ar(x['ga'])} | {'-' if x['k'] < 2 else '%' + format(x['I2'], '.0f')} |")
        if len(gruplar) > 1:
            e, q = np.array([x["etki"] for x in gruplar.values()]), np.array([x["sh"] ** 2 for x in gruplar.values()])
            Qb = float(((e - (e / q).sum() / (1 / q).sum()) ** 2 / q).sum()); pb = float(stats.chi2.sf(Qb, len(e) - 1))
            o["alt_grup"] = {"Q_arasi": Qb, "sd": len(e) - 1, "p": pb, "gruplar": gruplar}
            s += ["", f"Gruplar arası fark: Q({len(e) - 1}) = {Qb:.2f}".replace(".", ",") + f", {pf(pb)}. Çalışmalar gruplara rastgele atanmadı: fark nedensel yorumlanmaz. Protokolde yoksa keşifsel diye yazılır."]
            if min(x["k"] for x in gruplar.values()) < 4:
                uyari.append("En az bir alt grupta 4'ten az çalışma var: karşılaştırma zayıf.")
    if k >= 10:
        z, c = y / np.sqrt(v), 1 / np.sqrt(v)
        X = np.column_stack([np.ones(k), c]); b, *_ = np.linalg.lstsq(X, z, rcond=None)
        s2 = ((z - X @ b) ** 2).sum() / (k - 2); se = math.sqrt(s2 * np.linalg.inv(X.T @ X)[0, 0]); pe = float(2 * stats.t.sf(abs(b[0] / se), k - 2))
        o["egger"] = {"kesim": float(b[0]), "sh": se, "p": pe}
        s += ["", f"**Egger testi:** kesim = {b[0]:.2f}, SH = {se:.2f}".replace(".", ",") + f", {pf(pe)}. Bakışımsızlık yayın yanlılığından başka nedenlerle de olur; p > 0,05 yanlılık olmadığını göstermez."]
        if a.olcu in ("or", "smd"):
            uyari.append("Egger testi OR ve SMD'de etki ile standart hata ilişkili olduğundan yanlış alarm verebilir.")
    else:
        s += ["", "**Yayın yanlılığı testi yapılmadı:** 10'dan az çalışmada gücü yetersizdir. Huni grafiği yalnızca göz atmak içindir."]
    if uyari:
        s += ["", "## Uyarılar", ""] + ["- " + u for u in uyari]
    a.klasor.mkdir(parents=True, exist_ok=True)
    (a.klasor / "sonuc.json").write_text(json.dumps(o, ensure_ascii=False, indent=1), encoding="utf-8")
    (a.klasor / "sonuc.md").write_text("\n".join(s) + "\n", encoding="utf-8")
    # Orman
    fig, ax = plt.subplots(figsize=(7.5, 1.6 + .34 * (k + 2)))
    for i, (e, q, w) in enumerate(zip(y, v, agirlik)):
        h = 1.96 * math.sqrt(q)
        ax.plot([geri(e - h), geri(e + h)], [k - i] * 2, color="#444", lw=1)
        ax.scatter(geri(e), k - i, s=15 + 5 * w, marker="s", color="#1f5a92", zorder=3)
        ax.text(1.02, k - i, f"{f(e)} {ar([e - h, e + h])}", transform=ax.get_yaxis_transform(), va="center", fontsize=8)
    g = r["ga"]
    ax.fill([geri(g[0]), geri(r["etki"]), geri(g[1]), geri(r["etki"])], [0, .28, 0, -.28], color="#b0413e", zorder=3)
    ax.text(1.02, 0, f"{f(r['etki'])} {ar(g)}", transform=ax.get_yaxis_transform(), va="center", fontsize=8, weight="bold")
    if "ongoru" in r:
        ax.plot([geri(x) for x in r["ongoru"]], [-.8] * 2, color="#b0413e", lw=2)
        ax.text(1.02, -.8, ar(r["ongoru"]), transform=ax.get_yaxis_transform(), va="center", fontsize=8)
    ax.set_yticks([k - i for i in range(k)] + [0] + ([-.8] if "ongoru" in r else []), ad + ["Birleşik"] + (["Öngörü aralığı"] if "ongoru" in r else []), fontsize=8)
    if a.olcu in ("or", "rr"):
        ax.set_xscale("log")
    ax.axvline(geri(0), color="#999", lw=.8, ls="--"); ax.set_ylim(-1.3, k + .8)
    ax.set_xlabel(AD[a.olcu] + (f"  ({a.yon})" if a.yon else "")); ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(a.klasor / "orman.png", dpi=300, bbox_inches="tight"); plt.close(fig)
    # Huni
    fig, ax = plt.subplots(figsize=(5, 4)); se = np.sqrt(v); t = np.linspace(0, se.max() * 1.1, 50)
    ax.plot(r["etki"] - 1.96 * t, t, "--", color="#999", lw=.8); ax.plot(r["etki"] + 1.96 * t, t, "--", color="#999", lw=.8)
    ax.axvline(r["etki"], color="#999", lw=.8); ax.scatter(y, se, color="#1f5a92", s=22); ax.invert_yaxis()
    ax.set_xlabel(AD[a.olcu] + (" (log)" if a.olcu in ("or", "rr") else " (Fisher z)" if a.olcu == "r" else "")); ax.set_ylabel("Standart hata"); ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(a.klasor / "huni.png", dpi=300, bbox_inches="tight"); plt.close(fig)
    print("\n".join(s))


if __name__ == "__main__":
    sys.exit(main())
