"""Kodlayıcılar arası uyum: Krippendorff alfa (sınıf, sıra, aralık) + bootstrap %95 GA, Cohen kappa, kod bazında uyum.

  python uyum.py kodlama.csv [--duzey sinif|sira|aralik] [--ayrac ";"]
CSV: her satır bir birim, her sütun bir kodlayıcı, boş hücre = kodlanmamış. İlk sütunun adı "birim" ise kimlik sayılır.
Bir birime birden çok kod verildiyse her kodu ayrı dosyada var/yok (1/0) olarak denetleyin.
"""
import argparse, csv, itertools, sys
import numpy as np
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")


def fark2(deger, n_c, duzey):
    k = len(deger)
    if duzey == "sinif":
        return 1.0 - np.eye(k)
    if duzey == "aralik":
        x = np.array(deger, float)
        return (x[:, None] - x[None]) ** 2
    d = np.zeros((k, k))
    for i in range(k):
        for j in range(i + 1, k):
            d[i, j] = d[j, i] = (n_c[i:j + 1].sum() - (n_c[i] + n_c[j]) / 2) ** 2
    return d


def alfa(sayim, deger, duzey):
    """sayim: birim x değer sayım matrisi."""
    m = sayim.sum(1)
    s, m = sayim[m >= 2], m[m >= 2]
    if not len(s):
        return np.nan
    o = np.einsum("ui,uj,u->ij", s, s, 1 / (m - 1)) - np.diag((s / (m - 1)[:, None]).sum(0))
    n_c = o.sum(0)
    n, d = n_c.sum(), fark2(deger, n_c, duzey)
    beklenen = (np.outer(n_c, n_c) * d).sum()
    return np.nan if beklenen == 0 else 1 - (n - 1) * (o * d).sum() / beklenen


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("csv", type=Path)
    p.add_argument("--duzey", choices=("sinif", "sira", "aralik"), default="sinif")
    p.add_argument("--ayrac")
    a = p.parse_args()
    try:
        metin = a.csv.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeDecodeError) as e:
        sys.exit(f"HATA: {e}")
    if len(metin) < 2:
        sys.exit("HATA: başlık ve en az bir satır gerekli")
    ay = a.ayrac or (";" if metin[0].count(";") > metin[0].count(",") else ",")
    r = [[h.strip() for h in s] for s in csv.reader(metin, delimiter=ay) if any(h.strip() for h in s)]
    for i, s in enumerate(r, 1):
        if len(s) != len(r[0]):
            sys.exit(f"HATA: {i}. satırda {len(s)} hücre var, başlıkta {len(r[0])}")
    ilk = 1 if r[0][0].lower() in ("birim", "id", "no", "unit") else 0
    kisi, veri = r[0][ilk:], [s[ilk:] for s in r[1:]]
    if len(kisi) < 2:
        sys.exit("HATA: en az iki kodlayıcı sütunu gerekli")
    deger = sorted({h for s in veri for h in s if h})
    if a.duzey != "sinif":
        try:
            deger = sorted(deger, key=lambda h: float(h.replace(",", ".")))
            sayisal = [float(h.replace(",", ".")) for h in deger]
        except ValueError:
            sys.exit("HATA: sıra ve aralık düzeyinde değerler sayı olmalı")
    else:
        sayisal = deger
    S = np.array([[s.count(d) for d in deger] for s in veri], float)
    es = S.sum(1) >= 2
    cift = [(x, y) for s in veri for x, y in itertools.combinations([h for h in s if h], 2)]
    if not cift:
        sys.exit("HATA: en az iki kişinin kodladığı birim yok")
    print(f"Kodlayıcı: {', '.join(kisi)} | birim: {len(veri)}, ortak kodlanan: {int(es.sum())} (%{100 * es.mean():.0f})")
    print(f"Yüzde uyum: {100 * np.mean([x == y for x, y in cift]):.1f}")
    al = alfa(S, sayisal, a.duzey)
    if np.isnan(al):
        print("Krippendorff alfa hesaplanamaz: bütün kodlar aynı. Yüzde uyumu ve kod dağılımını yazın.")
        return
    rng = np.random.default_rng(1)
    b = np.array([alfa(S[rng.integers(0, len(S), len(S))], sayisal, a.duzey) for _ in range(2000)])
    alt, ust = np.nanpercentile(b, [2.5, 97.5])
    print(f"Krippendorff alfa ({a.duzey}) = {al:.3f}, %95 GA [{alt:.3f}; {ust:.3f}]")
    print("Yorum:", "güvenilir (0,80 ve üstü)" if al >= .8 else "yalnızca geçici sonuç (0,667-0,80)" if al >= .667 else "yetersiz (0,667 altı): kod tanımlarını düzeltip yeniden kodlayın",
          "" if alt >= .667 else "| aralığın alt ucu 0,667'nin altında, daha çok ortak birim gerekir")
    if len(kisi) == 2 and a.duzey == "sinif":
        n = len(cift)
        po = np.mean([x == y for x, y in cift])
        pe = sum(sum(x == d for x, _ in cift) * sum(y == d for _, y in cift) for d in deger) / n ** 2
        if pe < 1:
            print(f"Cohen kappa = {(po - pe) / (1 - pe):.3f}")
    if a.duzey == "sinif" and len(deger) > 2:
        print("Kod bazında alfa (o kod / diğerleri), en zayıf önce:")
        for x, d, n in sorted(((alfa(np.c_[S[:, i], S.sum(1) - S[:, i]], [1, 0], "sinif"), d, int(S[:, i].sum())) for i, d in enumerate(deger)), key=lambda q: (np.isnan(q[0]), q[0])):
            print(f"  {d}: {x:.3f} (kullanım {n})" + (" seyrek, dikkatle yorumlayın" if n < 10 else ""))
    ayri = [i + 2 for i, s in enumerate(veri) if len({h for h in s if h}) > 1]
    print(f"Görüşülecek ayrışma: {len(ayri)} birim, dosya satırları: {', '.join(map(str, ayri[:40]))}{' ...' if len(ayri) > 40 else ''}")


main()
