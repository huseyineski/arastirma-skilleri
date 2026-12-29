"""Metinde bildirilen istatistiklerin kendi içinde tutarlı olup olmadığına bakar. Ağa çıkmaz, metni değiştirmez.
python istatistik.py p taslak.md [--alfa 0.05] [--cikti istatistik.md]
    t, F, ki-kare, r ve z değerlerinden p'yi yeniden hesaplar. t(28) = 2,20, p = ,036 ve t = 2,20, sd = 28, p < 0,05 yazımlarını tanır.
python istatistik.py ortalama --ort 3,47 --n 28 [--ss 1,12] [--madde 1] [--aralik 1 5]
python istatistik.py ortalama tablo.csv      sütunlar: ad;ort;ss;n;madde;min;max (ss, madde, min, max boş olabilir)
    tam sayılı veride (Likert, sayım) bu ortalama ve standart sapma bu n ile olanaklı mı (GRIM, GRIMMER)
python istatistik.py yuzde taslak.md [--n 120 118]
    tablolardaki ve metindeki sayı-yüzde çiftleri aynı toplamı veriyor mu
Sonuç 'tutarsız' demektir, 'hatalı' veya 'uydurma' demek değildir. Çıkış kodu: 0 tutarlı, 1 tutarsız, 3 denetlenecek bir şey bulunamadı."""
import argparse, collections, csv, math, re, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
SY = r"[-+]?(?:\d+(?:[.,]\d+)?|[.,]\d+)"
f = lambda s: float(s.replace(",", "."))
basamak = lambda s: len(re.split(r"[.,]", s)[1]) if re.search(r"[.,]", s) else 0
tr = lambda x, n=4: f"{x:.{n}f}".replace(".", ",")


# --- Dağılımlar (yalnızca standart kütüphane)
def beta_oran(a, b, x):
    """Düzenlenmiş tamamlanmamış beta, sürekli kesir (Lentz)"""
    if x <= 0 or x >= 1:
        return float(x >= 1)
    if x > (a + 1) / (a + b + 2):
        return 1 - beta_oran(b, a, 1 - x)
    on = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)) / a
    k = lambda v: v if abs(v) > 1e-300 else 1e-300
    c, d = 1.0, 1 / k(1 - (a + b) * x / (a + 1)); h = d
    for m in range(1, 2000):
        for u in (m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)), -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))):
            d = 1 / k(1 + u * d); c = k(1 + u / c); h *= c * d
        if abs(c * d - 1) < 1e-14:
            break
    return on * h


def gama_ust(a, x):
    """Üst tamamlanmamış gama oranı Q(a, x)"""
    if x <= 0:
        return 1.0
    on = math.exp(-x + a * math.log(x) - math.lgamma(a))
    if x < a + 1:
        t = s = 1 / a; n = a
        while abs(t) > abs(s) * 1e-16:
            n += 1; t *= x / n; s += t
        return 1 - s * on
    b = x + 1 - a; c = 1e300; d = 1 / b; h = d
    for i in range(1, 5000):
        u = -i * (i - a); b += 2; d = 1 / (u * d + b); c = b + u / c; h *= c * d
        if abs(c * d - 1) < 1e-15:
            break
    return on * h


def p_hesap(tur, x, d1, d2):
    x = abs(x)
    if tur == "t":
        return beta_oran(d1 / 2, .5, d1 / (d1 + x * x))
    if tur == "F":
        return beta_oran(d2 / 2, d1 / 2, d2 / (d2 + d1 * x))
    if tur == "ki-kare":
        return gama_ust(d1 / 2, x / 2)
    if tur == "r":
        return 0.0 if x >= 1 else p_hesap("t", x * math.sqrt(d1 / (1 - x * x)), d1, None)
    return math.erfc(x / math.sqrt(2))


# --- p denetimi
def duzle(t):
    t = re.sub(r"```.*?```", " ", t, flags=re.S)
    for a, b in (("−", "-"), ("–", "-"), ("\u00a0", " "), ("\u2009", " "), ("≤", "<="), ("≥", ">="), ("²", "2"), ("&lt;", "<"), ("&gt;", ">")):
        t = t.replace(a, b)
    t = re.sub(r"\\(?:chi|text|mathrm|mathit)\b", lambda m: "χ" if "chi" in m[0] else "", t)
    return re.sub(r"[*_$\\{}^]", "", t)


SD = r"(?:sd|df|s\.d\.|d\.f\.)"
AD = r"(?<![A-Za-zÇĞİÖŞÜçğıöşü])(?P<ad>t|F|r|z|Z|[χΧ𝜒]2?|[Kk]i-?\s?kare|X2|x2)"
KUYRUK = r"(?P<ara>[^.;:!?\n]{0,60}?|[^\n]{0,60}?)(?<![A-Za-z])p\s*(?P<po><=|>=|<|>|=)\s*(?P<p>\d*[.,]\d+|0|1)(?!\d)"
PAR = re.compile(AD + rf"\s*\(\s*(?:{SD}\s*=\s*)?(?P<d1>\d+(?:[.,]\d+)?)(?:\s*[,;]\s*(?:N|n)\s*=\s*[\d.,]+|\s*[,;/]\s*(?P<d2>\d+(?:[.,]\d+)?))?\s*\)\s*=\s*(?P<x>{SY})" + KUYRUK)
DUZ = re.compile(AD + rf"\s*=\s*(?P<x>{SY})\s*[,;(]\s*{SD}\s*=\s*(?P<d1>\d+(?:[.,]\d+)?)(?:\s*[,;/-]\s*(?P<d2>\d+(?:[.,]\d+)?))?" + KUYRUK)
ZET = re.compile(r"(?<![A-Za-zÇĞİÖŞÜçğıöşü])(?P<ad>[zZ])\s*=\s*(?P<x>" + SY + ")" + KUYRUK)


def test_adi(a):
    return a if a in ("t", "F", "r") else "z" if a in "zZ" else "ki-kare"


def p(a):
    metin = duzle(a.metin.read_text(encoding="utf-8-sig"))
    metin = re.split(r"^\s*#*\s*(?:Kaynakça|Kaynaklar|References)\s*$", metin, flags=re.M | re.I)[0]
    bul, yer = [], []
    for kalip in (PAR, DUZ, ZET):
        bas_ = 0
        while m := kalip.search(metin, bas_):
            bas_ = m.start() + 1
            # Arada başka bir test varsa p ona aittir
            if re.search(AD.replace("?P<ad>", "?:") + r"\s*[(=]", m["ara"]) or any(s < m.end() and m.start() < e for s, e in yer):
                continue
            yer.append(m.span()); bul.append((m.start(), m))
    satir, say = [], collections.Counter()
    for bas, m in sorted(bul, key=lambda q: q[0]):
        g = m.groupdict(); tur = test_adi(g["ad"].strip()); d1, d2 = (f(g[k]) if g.get(k) else None for k in ("d1", "d2"))
        if tur == "F" and d2 is None or tur in ("t", "r") and d2 is not None or tur == "ki-kare" and d2 is not None:
            say["OKUNAMADI"] += 1; satir.append(("OKUNAMADI", m[0], "serbestlik derecesi biçimi beklenen gibi değil")); continue
        if any(d is not None and d <= 0 for d in (d1, d2)):
            say["OKUNAMADI"] += 1; satir.append(("OKUNAMADI", m[0], "serbestlik derecesi 0")); continue
        x, yari = abs(f(g["x"])), .5 * 10 ** -basamak(g["x"])
        if tur == "r" and x > 1:
            say["TUTARSIZ"] += 1; satir.append(("TUTARSIZ", m[0], "r 1'den büyük")); continue
        ust, alt = p_hesap(tur, max(x - yari, 0), d1, d2), p_hesap(tur, min(x + yari, 1) if tur == "r" else x + yari, d1, d2)
        orta = p_hesap(tur, x, d1, d2)
        pv, py, po = f(g["p"]), .5 * 10 ** -basamak(g["p"]), g["po"]
        def uyar(lo, hi):
            if po == "=":
                return lo <= pv + py + 1e-12 and hi >= pv - py - 1e-12
            return lo < pv + 1e-12 if po[0] == "<" else hi > pv - 1e-12
        nt = f"yeniden hesaplanan p = {tr(orta)} (yuvarlama aralığı {tr(alt)}-{tr(ust)})"
        if uyar(alt, ust):
            d = "TUTARLI"
            if pv == 0:
                nt += "; p sıfır olamaz, 'p < ,001' yazın"
        else:
            anlamli = pv <= a.alfa if po in ("=", "<=") else pv <= a.alfa if po == "<" else False
            belirsiz = po[0] == "<" and pv > a.alfa or po[0] == ">" and pv < a.alfa
            ters = not belirsiz and (anlamli and alt > a.alfa or not anlamli and ust <= a.alfa)
            d = "KARAR DEĞİŞİYOR" if ters else "TUTARSIZ"
            if tur in ("t", "z", "r") and uyar(alt / 2, ust / 2):
                nt += "; tek yönlü test ise tutarlı"
        say[d] += 1; satir.append((d, m[0], nt))
    # Serbestlik derecesi verilmeyenler
    eksik = [m for m in re.finditer(AD.replace("|z|Z", "") + r"\s*=\s*" + SY, metin) if not any(s <= m.start() < e for s, e in yer)]
    temiz = lambda s: re.sub(r"\s+", " ", s).replace("|", "/")
    c = [f"# İstatistik tutarlılığı: {a.metin.name}", "", f"Denetlenen test: {len(satir)}. " + ", ".join(f"{k}: {n}" for k, n in say.items()), ""]
    if satir:
        c += ["| Durum | Metinde | Not |", "|---|---|---|"] + [f"| {d} | {temiz(s)} | {n} |" for d, s, n in sorted(satir, key=lambda q: ["KARAR DEĞİŞİYOR", "TUTARSIZ", "OKUNAMADI", "TUTARLI"].index(q[0]))]
    if eksik:
        c += ["", f"Serbestlik derecesi veya p okunamadığı için denetlenmeyen {len(eksik)} değer: " + "; ".join(temiz(m[0]) for m in eksik[:20])]
    c += ["", "Tablodaki testler, düzeltilmiş p değerleri (Bonferroni, Holm), Welch ve Greenhouse-Geisser'de yuvarlanmış sd elle denetlenir."]
    yaz(c, a.cikti)
    return 3 if not satir else int(bool(say["TUTARSIZ"] + say["KARAR DEĞİŞİYOR"]))


# --- GRIM ve GRIMMER
def sinirlar(s):
    h = .5 * 10 ** -basamak(s); return f(s) - h - 1e-9, f(s) + h + 1e-9


def ortalama_denetle(ort, n, ss=None, madde=1, mn=None, mx=None):
    N, (lo, hi) = n * madde, sinirlar(ort)
    if mn is not None and hi < mn or mx is not None and lo > mx:
        return "TUTARSIZ", "ortalama ölçek aralığının dışında"
    toplamlar = range(math.ceil(lo * N - 1e-6), math.floor(hi * N + 1e-6) + 1)
    if not len(toplamlar):
        a = math.floor(f(ort) * N)
        return "TUTARSIZ", f"GRIM: {n} kişi{f' x {madde} madde' if madde > 1 else ''} ile olanaklı en yakın ortalamalar {tr(a / N, basamak(ort) + 1)} ve {tr((a + 1) / N, basamak(ort) + 1)}"
    grim = N < 10 ** basamak(ort)
    if ss is None:
        return ("TUTARLI", "GRIM") if grim else ("SINANAMAZ", f"n x madde = {N}, {basamak(ort)} ondalıkla her ortalama olanaklı")
    if n < 2:
        return "SINANAMAZ", "n = 1"
    slo, shi = max(sinirlar(ss)[0], 0), sinirlar(ss)[1]
    # Kişi puanı k/madde; k tam sayı. Kareler toplamı Q tam sayıdır ve toplamla aynı tekliktedir.
    for S in toplamlar:
        Slar = [S]
        for s in Slar:
            q0, q1 = (n - 1) * (slo * madde) ** 2 + s * s / n, (n - 1) * (shi * madde) ** 2 + s * s / n
            for Q in range(math.ceil(q0 - 1e-6), min(math.floor(q1 + 1e-6), math.ceil(q0) + 3) + 1):
                if (Q - s) % 2 == 0 and Q * n >= s * s - 1e-6:
                    if mn is not None and mx is not None:
                        # Verilen toplamda en büyük kareler toplamı: değerler uçlara yığılır
                        b, t = round(mn * madde), round(mx * madde)
                        if t > b:
                            k, kalan = divmod(s - n * b, t - b)
                            if s < n * b or s > n * t or Q > k * t * t + (n - k - (1 if kalan else 0)) * b * b + ((b + kalan) ** 2 if kalan else 0):
                                continue
                    return "TUTARLI", "GRIM ve GRIMMER" if grim else "yalnızca standart sapma sınandı (GRIMMER); ortalama için n büyük"
    return "TUTARSIZ", "GRIMMER: bu ortalama ve n ile bu standart sapma olanaklı değil" + (" (ölçek aralığı dahil)" if mn is not None else "")


def ortalama(a):
    if a.tablo:
        ham = a.tablo.read_text(encoding="utf-8-sig"); r = list(csv.DictReader(ham.splitlines(), delimiter=max(";\t,", key=ham.splitlines()[0].count)))
    else:
        if not a.ort or not a.n:
            raise ValueError("--ort ve --n ya da tablo gerekli")
        r = [dict(ad="-", ort=a.ort, ss=a.ss, n=a.n, madde=a.madde, min=a.aralik[0] if a.aralik else None, max=a.aralik[1] if a.aralik else None)]
    al = lambda x, k: (str(x.get(k)).strip() or None) if x.get(k) is not None else None
    c, kotu, sinanan = ["| Ad | Ort | SS | n | Durum | Not |", "|---|---|---|---|---|---|"], 0, 0
    for x in r:
        s = lambda k: f(al(x, k)) if al(x, k) else None
        d, nt = ortalama_denetle(al(x, "ort"), int(al(x, "n")), al(x, "ss"), int(al(x, "madde") or 1), s("min"), s("max"))
        kotu += d == "TUTARSIZ"; sinanan += d != "SINANAMAZ"
        c.append(f"| {al(x, 'ad')} | {al(x, 'ort')} | {al(x, 'ss') or ''} | {al(x, 'n')} | {d} | {nt} |")
    yaz(c + ["", "Yalnızca tam sayılı veride geçerli (Likert maddesi, sayım). Yaş, süre, faktör puanı gibi sürekli değişkende kullanılmaz. n, o hücrenin gerçek n'i olmalı (eksik veri çıkınca değişir)."], a.cikti)
    return 1 if kotu else 0 if sinanan else 3


# --- Sayı-yüzde
def olasi(n, y, d):
    h = .5 * 10 ** -d + 1e-9
    return (math.ceil(100 * n / (y + h)), math.floor(100 * n / (y - h)) if y > h else 10 ** 9)


def yuzde(a):
    metin = duzle(a.metin.read_text(encoding="utf-8-sig")); bulgu, denetlenen = [], 0
    satirlar = metin.splitlines(); i = 0
    while i < len(satirlar):
        if not satirlar[i].lstrip().startswith("|"):
            i += 1; continue
        j = i
        while j < len(satirlar) and satirlar[j].lstrip().startswith("|"):
            j += 1
        t = [[h.strip() for h in s.strip().strip("|").split("|")] for s in satirlar[i:j]]
        bas, ilk = t[0], i + 1; i = j
        for k in range(len(bas) - 1):
            if not (re.fullmatch(r"(n|f|N|sayı|frekans|kişi).*", bas[k], re.I) and re.search(r"%|yüzde|percent", bas[k + 1], re.I)):
                continue
            cift = [(r[0], int(r[k]), f(m[0]), basamak(m[0])) for r in t[1:] if len(r) > k + 1 and r[k].isdigit() and (m := re.search(r"\d+(?:[.,]\d+)?", r[k + 1]))]
            v = [q for q in cift if q[1] > 0 and not re.match(r"toplam|total", q[0], re.I)]
            if len(v) < 2:
                continue
            denetlenen += len(v)
            aday = sorted({x for _, n, y, d in v for x in olasi(n, y, d) if x < 10 ** 9})
            # Çoğu satırın uyduğu toplam; eşitlikte yazılı toplama yakın olan
            yazili = [n for ad, n, *_ in cift if re.match(r"toplam|total", ad, re.I)]
            aday += yazili + (a.n or [])
            uyan = lambda N: sum(lo <= N <= hi for _, n, y, d in v for lo, hi in [olasi(n, y, d)])
            N = max(aday, key=lambda x: (uyan(x), x in yazili or x in (a.n or []), -x))
            for ad, n, y, d in v:
                lo, hi = olasi(n, y, d)
                if not lo <= N <= hi:
                    bulgu.append(f"Tablo (satır {ilk}), {ad}: n = {n}, %{tr(y, d)}; toplam {N} ise %{tr(100 * n / N, max(d, 1))} olmalı")
            top = 0
            for ad, n, y, d in cift:
                if re.match(r"toplam|total", ad, re.I):
                    if top and top % n:
                        bulgu.append(f"Tablo (satır {ilk}), {ad}: yazılan {n}, satırların toplamı {top}")
                    top = 0
                else:
                    top += n
    for m in re.finditer(r"(?<![\d.,])(\d+)\s*/\s*(\d+)\s*[(,;]\s*%?\s*(\d+(?:[.,]\d+)?)\s*%?\s*\)?", metin):
        if "%" in m[0] and int(m[2]):
            denetlenen += 1; lo, hi = olasi(int(m[1]), f(m[3]), basamak(m[3]))
            if not lo <= int(m[2]) <= hi:
                bulgu.append(f"Metin: {m[0]}; doğrusu %{tr(100 * int(m[1]) / int(m[2]), max(basamak(m[3]), 1))}")
    if a.n:
        for m in re.finditer(r"(?<![\d.,/])(\d+)\s*(?:kişi|öğrenci|öğretmen|katılımcı|kadın|erkek|participants)?\s*\(\s*(?:%\s*(\d+(?:[.,]\d+)?)|(\d+(?:[.,]\d+)?)\s*%)\s*\)", metin):
            y = m[2] or m[3]; denetlenen += 1; lo, hi = olasi(int(m[1]), f(y), basamak(y))
            if int(m[1]) and not any(lo <= N <= hi for N in a.n):
                bulgu.append(f"Metin: {m[0]}; verilen toplamların ({', '.join(map(str, a.n))}) hiçbirine uymuyor")
    yaz([f"# Sayı-yüzde tutarlılığı: {a.metin.name}", "", f"Denetlenen çift: {denetlenen}, tutarsız: {len(bulgu)}", ""] + [f"- {b}" for b in bulgu], a.cikti)
    return 1 if bulgu else 0 if denetlenen else 3


def yaz(c, yol):
    m = "\n".join(c) + "\n"
    if yol:
        yol.parent.mkdir(parents=True, exist_ok=True); yol.write_text(m, encoding="utf-8")
    print(m)


def main():
    q = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    alt = q.add_subparsers(dest="is_", required=True)
    x = alt.add_parser("p"); x.add_argument("metin", type=Path); x.add_argument("--alfa", type=float, default=.05)
    y = alt.add_parser("ortalama"); y.add_argument("tablo", type=Path, nargs="?"); y.add_argument("--ort"); y.add_argument("--ss"); y.add_argument("--n"); y.add_argument("--madde", default="1"); y.add_argument("--aralik", nargs=2)
    z = alt.add_parser("yuzde"); z.add_argument("metin", type=Path); z.add_argument("--n", type=int, nargs="+")
    for s in (x, y, z):
        s.add_argument("--cikti", type=Path)
    a = q.parse_args()
    try:
        return {"p": p, "ortalama": ortalama, "yuzde": yuzde}[a.is_](a)
    except (OSError, ValueError, KeyError, TypeError) as e:
        print("HATA:", e); return 2


if __name__ == "__main__":
    sys.exit(main())
