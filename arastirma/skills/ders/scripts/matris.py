"""Ders ve program çıktı eşlemesini denetler.

  python matris.py ders olcme.csv        sütunlar: olcme, agirlik, sonra her öğrenme çıktısı (OC1, OC2...)
                                         hücre = o ölçmede çıktıya ayrılan yüzde (satır toplamı 100) ya da x
  python matris.py program matris.csv    ilk sütun ders, sonra program çıktıları (PC1...); hücre G/P/U (giriş, pekiştirme, ustalık), ölçülen yerde sonuna * (U*)
Yalnızca kapsamı denetler, içeriğin niteliğini değil. Çıkış: 0 tamam, 1 eksik var.
"""
import csv, re, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")


def oku(yol):
    m = Path(yol).read_text(encoding="utf-8-sig")
    bas = m.splitlines()[0]
    r = [[h.strip() for h in s] for s in csv.reader(m.splitlines(), delimiter=";" if bas.count(";") > bas.count(",") else ",") if any(h.strip() for h in s)]
    for i, s in enumerate(r[1:], 2):
        if len(s) != len(r[0]):
            sys.exit(f"HATA: {i}. satırda {len(s)} hücre var, başlıkta {len(r[0])}")
    return r[0], r[1:]


def sayi(s, yer):
    try:
        return float(s.replace("%", "").replace(",", "."))
    except ValueError:
        sys.exit(f"HATA: {yer}: '{s}' sayı değil")


def ders(b, r):
    sorun, pay = [], {k: 0.0 for k in b[2:]}
    nerede = {k: [] for k in b[2:]}
    top = sum(sayi(s[1], s[0]) for s in r)
    if abs(top - 100) > .01:
        sorun.append(f"Ağırlıklar toplamı {top:g}, 100 olmalı")
    for s in r:
        dolu = {k: h for k, h in zip(b[2:], s[2:]) if h}
        if not dolu:
            sorun.append(f"'{s[0]}' hiçbir öğrenme çıktısını ölçmüyor")
            continue
        esit = all(h.lower() == "x" for h in dolu.values())
        p = {k: 100 / len(dolu) if esit else sayi(h, s[0]) for k, h in dolu.items()}
        if abs(sum(p.values()) - 100) > .5:
            sorun.append(f"'{s[0]}' satırında çıktı payları {sum(p.values()):g}, 100 olmalı")
        for k, v in p.items():
            pay[k] += v * sayi(s[1], s[0]) / 100
            nerede[k].append(s[0])
    for k in pay:
        print(f"{k}: notun %{pay[k]:.1f}'i | {', '.join(nerede[k]) or 'ÖLÇÜLMÜYOR'}")
        if not nerede[k]:
            sorun.append(f"{k} hiç ölçülmüyor")
        elif len(nerede[k]) == 1:
            print(f"   not: {k} tek ölçmeye dayanıyor")
    return sorun


def program(b, r):
    sorun = []
    for j, k in enumerate(b[1:], 1):
        h = [(s[0], s[j].upper()) for s in r if s[j]]
        for d, x in h:
            if not re.fullmatch(r"[GPU]\*?", x):
                sys.exit(f"HATA: {d}/{k}: '{x}' geçersiz; G, P, U ve isteğe bağlı * kullanın")
        print(f"{k}: G {sum(x[0] == 'G' for _, x in h)}, P {sum(x[0] == 'P' for _, x in h)}, U {sum(x[0] == 'U' for _, x in h)} | ölçülen: {', '.join(d for d, x in h if '*' in x) or '-'}")
        if not h:
            sorun.append(f"{k} hiçbir derste yok")
        else:
            if not any("*" in x for _, x in h):
                sorun.append(f"{k} hiçbir derste ölçülmüyor")
            if not any(x[0] == "U" for _, x in h):
                sorun.append(f"{k} ustalık düzeyine ulaşmıyor")
    for s in r:
        if not any(s[1:]):
            sorun.append(f"'{s[0]}' dersi hiçbir çıktıya bağlı değil")
    return sorun


if len(sys.argv) != 3 or sys.argv[1] not in ("ders", "program"):
    sys.exit(__doc__)
try:
    b, r = oku(sys.argv[2])
except (OSError, IndexError) as e:
    sys.exit(f"HATA: {e}")
sorun = (ders if sys.argv[1] == "ders" else program)(b, r)
print("\nEKSİKLER:" if sorun else "\nKapsam tamam.")
for s in sorun:
    print("-", s)
sys.exit(bool(sorun))
