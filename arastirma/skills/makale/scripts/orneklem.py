"""Örneklem büyüklüğü, güç ve saptanabilir en küçük etki. İki yönlü testler; ağa çıkmaz.
python orneklem.py t2    --etki 0.3 0.5 0.8 [--oran 1] [--on-test-r 0.6] [--kume 25 --icc 0.10]   iki bağımsız grup (Cohen d)
python orneklem.py t1    --etki 0.3 0.5       eşleştirilmiş ölçüm veya tek örneklem (dz)
python orneklem.py anova --etki 0.1 0.25 --grup 3 [--on-test-r 0.6]   tek yönlü ANOVA (Cohen f)
python orneklem.py oran2 --p1 0.40 --etki 0.50 0.55 [--kume 25 --icc 0.05]   iki oran; --etki ikinci grubun oranı
python orneklem.py kor   --etki 0.2 0.3       korelasyon (r)
python orneklem.py reg   --etki 0.02 0.15 --yordayici 5 [--sinanan 2]   çoklu regresyon (f2)
python orneklem.py kikare --etki 0.1 0.3 --sd 2   ki-kare (w)
python orneklem.py anket --hata 0.05 [--evren 1200] [--p 0.5]   oran kestirimi, istenen hata payı
Ortak: --guc 0.80 0.90 --alfa 0.05 --test-sayisi 1 --kayip 0.15 --cikti orneklem.md
       --n N verilirse eldeki toplam örneklemle saptanabilir en küçük etkiyi yazar (--etki gerekmez).
Karma model, aracılık, düzenleyicilik, YEM, lojistik regresyon ve sağkalım bu betikte yoktur; benzetim gerekir."""
import argparse, math, sys
from pathlib import Path
from statistics import NormalDist

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
N = NormalDist()
SINIR = 5_000_000


def beta_i(a, b, x):
    """Düzenli tamamlanmamış beta işlevi (sürekli kesir)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    if x > (a + 1) / (a + b + 2):
        return 1 - beta_i(b, a, 1 - x)
    on = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)) / a
    c, d = 1.0, 1 / max(1 - (a + b) * x / (a + 1), 1e-300)
    h = d
    for m in range(1, 20000):
        for t in (m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)), -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))):
            d = 1 + t * d
            d = 1 / (d if abs(d) > 1e-300 else 1e-300)
            c = 1 + t / c
            c = c if abs(c) > 1e-300 else 1e-300
            h *= c * d
        if abs(c * d - 1) < 1e-13:
            return on * h
    raise ValueError("beta işlevi yakınsamadı")


def gama_p(s, x):
    """Düzenli alt gama işlevi (seri)."""
    if x <= 0:
        return 0.0
    if x > s + 40 * math.sqrt(s + 1) + 200:
        return 1.0
    t = top = 1 / s
    k = s
    while t > top * 1e-15:
        k += 1
        t *= x / k
        top += t
    return min(1.0, top * math.exp(-x + s * math.log(x) - math.lgamma(s)))


def karisim(lam, f):
    """Merkezi olmayan dağılım: Poisson(lam/2) ağırlıklı toplam."""
    m = lam / 2
    if m == 0:
        return f(0)
    ort, yari = int(m), int(12 * math.sqrt(m) + 30)
    return sum(math.exp(-m + j * math.log(m) - math.lgamma(j + 1)) * f(j) for j in range(max(0, ort - yari), ort + yari + 1))


def ikiye(f, alt, ust, tur=100):
    for _ in range(tur):
        o = (alt + ust) / 2
        alt, ust = (o, ust) if f(o) < 0 else (alt, o)
    return ust


def guc_f(s1, s2, lam, alfa):
    if s2 < 1:
        return 0.0
    # x = s1 F / (s1 F + s2) ölçeğinde kritik değer
    x = ikiye(lambda v: beta_i(s1 / 2, s2 / 2, v) - (1 - alfa), 0.0, 1.0, 60)
    return 1 - karisim(lam, lambda j: beta_i(s1 / 2 + j, s2 / 2, x))


def guc_k(sd, lam, alfa):
    ust = sd + 100 * math.sqrt(sd) + 200
    k = ikiye(lambda v: gama_p(sd / 2, v / 2) - (1 - alfa), 0.0, ust, 60)
    return 1 - karisim(lam, lambda j: gama_p(sd / 2 + j, k / 2))


def guc_z(fark, sh0, sh1, alfa):
    z = N.inv_cdf(1 - alfa / 2)
    return N.cdf((fark - z * sh0) / sh1) + N.cdf((-fark - z * sh0) / sh1)


def guc(a, e, n, alfa):
    """n: t2, anova, oran2 için (birinci) grup büyüklüğü; kümeli desende grup başına küme; diğerlerinde toplam."""
    if a.test == "t2":
        if a.kume:
            etkin = n * a.kume / (1 + (a.kume - 1) * a.icc)
            return guc_f(1, 2 * (n - 1), e * e * etkin / 2, alfa)
        n2 = math.ceil(a.oran * n)
        r = 1 - a.on_test_r ** 2
        return guc_f(1, n + n2 - 2 - (a.on_test_r > 0), e * e / r * n * n2 / (n + n2), alfa)
    if a.test == "t1":
        return guc_f(1, n - 1, e * e * n, alfa)
    if a.test == "anova":
        return guc_f(a.grup - 1, a.grup * (n - 1) - (a.on_test_r > 0), e * e / (1 - a.on_test_r ** 2) * n * a.grup, alfa)
    if a.test == "oran2":
        etkin = n * a.kume / (1 + (a.kume - 1) * a.icc) if a.kume else n
        n2 = etkin * a.oran if a.kume else math.ceil(a.oran * n)
        p, q = a.p1, (a.p1 * etkin + e * n2) / (etkin + n2)
        return guc_z(abs(e - p), math.sqrt(q * (1 - q) * (1 / etkin + 1 / n2)), math.sqrt(p * (1 - p) / etkin + e * (1 - e) / n2), alfa)
    if a.test == "kor":
        return guc_z(abs(math.atanh(e)) * math.sqrt(n - 3), 1, 1, alfa) if n > 3 else 0.0
    if a.test == "reg":
        return guc_f(a.sinanan, n - a.yordayici - 1, e * n, alfa)
    return guc_k(a.sd, e * e * n, alfa)


def gereken(a, e, hedef, alfa):
    ust = 2
    while guc(a, e, ust, alfa) < hedef:
        ust *= 2
        if ust > SINIR:
            raise ValueError(f"etki {e} için örneklem {SINIR} sınırını aşıyor")
    alt = ust // 2
    while ust - alt > 1:
        o = (alt + ust) // 2
        alt, ust = (alt, o) if guc(a, e, o, alfa) >= hedef else (o, ust)
    return max(ust, 2)


def dagit(a, n):
    """Çözümlenecek toplam kişi ve dağılımının açıklaması."""
    if a.test in ("t2", "oran2"):
        if a.kume:
            return 2 * n * a.kume, f"grup başına {n} küme x {a.kume} kişi"
        n2 = math.ceil(a.oran * n)
        return n + n2, f"{n} + {n2}"
    if a.test == "anova":
        return n * a.grup, f"{a.grup} x {n}"
    return n, "çift" if a.test == "t1" else ""


def toplanacak(a, n):
    """Kayıp payı grup (veya küme) düzeyinde eklenir."""
    s = lambda x: math.ceil(x / (1 - a.kayip) - 1e-9)
    if a.test in ("t2", "oran2"):
        return 2 * n * s(a.kume) if a.kume else s(n) + s(math.ceil(a.oran * n))
    return a.grup * s(n) if a.test == "anova" else s(n)


def hesapla(a):
    alfa = a.alfa / a.test_sayisi
    ad = {"t2": "İki bağımsız grup, d", "t1": "Eşleştirilmiş/tek örneklem, dz", "anova": "Tek yönlü ANOVA, f", "oran2": f"İki oran, p1 = {a.p1}, p2",
          "kor": "Korelasyon, r (Fisher z yaklaşımı)", "reg": f"Çoklu regresyon, f2 ({a.sinanan} sınanan / {a.yordayici} yordayıcı)", "kikare": f"Ki-kare, w (sd = {a.sd})"}[a.test]
    c = ["# Örneklem hesabı", "", f"- Test ve etki ölçüsü: {ad}", f"- İki yönlü alfa: {a.alfa}" + (f"; {a.test_sayisi} test için Bonferroni ile {alfa:.4g}" if a.test_sayisi > 1 else "")]
    if a.on_test_r:
        c.append(f"- Ön test eş değişken, ön test-son test korelasyonu {a.on_test_r} varsayıldı (ANCOVA yaklaşımı)")
    if a.kume:
        c.append(f"- Kümeli desen: küme {a.kume} kişi, ICC = {a.icc}, desen etkisi {1 + (a.kume - 1) * a.icc:.2f}; eşit küme büyüklüğü varsayıldı")
    c.append(f"- Beklenen kayıp: %{100 * a.kayip:g}")
    if a.n:
        n = a.n
        if a.test in ("t2", "oran2"):
            n = a.n // (2 * a.kume) if a.kume else int(a.n / (1 + a.oran) + 1e-9)
        elif a.test == "anova":
            n = a.n // a.grup
        if n < 2:
            raise ValueError("örneklem bu desen için çok küçük")
        toplam, dag = dagit(a, n)
        c += ["", f"Çözümlenecek toplam {toplam} ({dag})" if dag else f"Çözümlenecek toplam {toplam}", "", "| Güç | Saptanabilir en küçük etki |", "|---|---|"]
        alt, ust = (a.p1, 1 - 1e-9) if a.test == "oran2" else (1e-9, 1 - 1e-9) if a.test == "kor" else (1e-9, 20.0)
        for g in a.guc:
            if guc(a, ust, n, alfa) < g:
                c.append(f"| {g} | bu örneklemle ulaşılamıyor |")
            else:
                c.append(f"| {g} | {ikiye(lambda e: guc(a, e, n, alfa) - g, alt, ust, 50):.3f} |")
    else:
        c += ["", "| Etki | Güç | Çözümlenecek toplam | Dağılım | Toplanacak (kayıp payıyla) | Ulaşılan güç |", "|---|---|---|---|---|---|"]
        for e in a.etki:
            for g in a.guc:
                n = gereken(a, e, g, alfa)
                toplam, dag = dagit(a, n)
                c.append(f"| {e} | {g} | {toplam} | {dag} | {toplanacak(a, n)} | {guc(a, e, n, alfa):.3f} |")
        if a.kume and any(gereken(a, e, g, alfa) < 10 for e in a.etki for g in a.guc):
            c += ["", "UYARI: grup başına 10'dan az küme var; sonuç kırılgandır, çözümleme küçük küme sayısına uygun olmalı."]
    return c + ["", "Etki büyüklüğünün dayanağı (en küçük anlamlı etki veya önceki çalışma, DOI): [EKSİK]"]


def anket(a):
    z = N.inv_cdf(1 - a.alfa / 2)
    n0 = z * z * a.p * (1 - a.p) / a.hata ** 2
    n = math.ceil((n0 / (1 + (n0 - 1) / a.evren) if a.evren else n0) - 1e-9)
    return ["# Anket örneklemi (oran kestirimi)", "", f"- Güven %{100 * (1 - a.alfa):g}, hata payı ±{a.hata}, beklenen oran {a.p}" + (f", evren {a.evren}" if a.evren else ""),
            f"- Çözümlenecek: {n}", f"- Dağıtılacak (kayıp/yanıtsızlık %{100 * a.kayip:g}): {math.ceil(n / (1 - a.kayip) - 1e-9)}", "",
            "Yalnızca basit rastgele örneklemde geçerlidir. Kolayda örneklemde hata payı yorumlanamaz. Grup karşılaştırması veya ilişki sınanacaksa ilgili testle ayrıca hesaplayın."]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("test", choices=["t2", "t1", "anova", "oran2", "kor", "reg", "kikare", "anket"])
    for ad, tur, vars_ in (("--oran", float, 1.0), ("--on-test-r", float, 0.0), ("--kume", int, None), ("--icc", float, None), ("--grup", int, None), ("--p1", float, None),
                           ("--yordayici", int, None), ("--sinanan", int, None), ("--sd", int, None), ("--hata", float, None), ("--evren", int, None), ("--p", float, 0.5),
                           ("--alfa", float, 0.05), ("--test-sayisi", int, 1), ("--kayip", float, 0.0), ("--n", int, None), ("--cikti", Path, None)):
        p.add_argument(ad, type=tur, default=vars_)
    p.add_argument("--etki", type=float, nargs="+"); p.add_argument("--guc", type=float, nargs="+", default=[0.80, 0.90])
    a = p.parse_args()
    try:
        gerek = {"anova": ["grup"], "oran2": ["p1"], "reg": ["yordayici"], "kikare": ["sd"], "anket": ["hata"]}.get(a.test, [])
        for g in gerek + (["icc"] if a.kume else []):
            if getattr(a, g) is None:
                raise ValueError(f"--{g} gerekli")
        if a.test != "anket" and not a.etki and not a.n:
            raise ValueError("--etki veya --n gerekli")
        if a.kume and (a.test not in ("t2", "oran2") or a.oran != 1 or a.on_test_r):
            raise ValueError("--kume yalnızca t2 ve oran2 ile, eşit gruplarda ve --on-test-r olmadan kullanılır")
        if a.on_test_r and a.test not in ("t2", "anova"):
            raise ValueError("--on-test-r yalnızca t2 ve anova içindir")
        a.sinanan = a.sinanan or a.yordayici
        dogru = [0 < a.alfa < 1, 0 <= a.kayip < 1, a.test_sayisi >= 1, a.oran > 0, 0 <= a.on_test_r < 1, all(0 < g < 1 for g in a.guc), a.grup is None or a.grup >= 2,
                 a.p1 is None or 0 < a.p1 < 1, a.icc is None or 0 <= a.icc < 1, a.kume is None or a.kume >= 2, a.sd is None or a.sd >= 1, 0 < a.p < 1,
                 a.hata is None or 0 < a.hata < 1, a.evren is None or a.evren > 0, a.sinanan is None or 1 <= a.sinanan <= a.yordayici]
        for e in a.etki or []:
            dogru.append(0 < e < 1 and e != a.p1 if a.test == "oran2" else 0 < abs(e) < 1 if a.test == "kor" else e > 0)
        if not all(dogru):
            raise ValueError("değerlerden biri geçerli aralıkta değil")
        metin = "\n".join(anket(a) if a.test == "anket" else hesapla(a)) + "\n"
        if a.cikti:
            a.cikti.parent.mkdir(parents=True, exist_ok=True)
            a.cikti.write_text(metin, encoding="utf-8")
        print(metin)
    except (ValueError, OSError, OverflowError) as e:
        print("HATA:", e); return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
