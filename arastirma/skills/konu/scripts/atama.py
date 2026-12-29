"""Katılımcıları veya kümeleri (sınıf, okul) gruplara kurayla atar; atamayı yinelenebilir biçimde kaydeder. Ağa çıkmaz.
python atama.py --liste katilimcilar.csv --kimlik no --gruplar deney kontrol [--oran 1 1] [--katman cinsiyet] [--esle on_test] --cikti atama.csv
python atama.py --liste katilimcilar.csv --kimlik no --kume sinif --gruplar deney kontrol --cikti atama.csv      kümeler bütün olarak atanır
python atama.py --n 60 --gruplar deney kontrol --cikti atama.csv      katılımcı sırayla geldikçe kullanılacak liste (değişken büyüklükte bloklar)
--esle: sayısal değişkene göre sıralanıp yakın puanlılar aynı bloğa konur (kümede ortalama). --tohum verilmezse rastgele üretilir ve kaydedilir.
Var olan atamanın üzerine yazmaz: kura beğenilmeyip yeniden çekilmez."""
import argparse, csv, datetime, hashlib, json, random, secrets, statistics, sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")


def oku(p):
    ham = p.read_bytes()
    for k in ("utf-8-sig", "cp1254"):
        try:
            metin = ham.decode(k)
            break
        except UnicodeDecodeError:
            pass
    else:
        raise ValueError("dosya kodlaması okunamadı; UTF-8 CSV olarak kaydedin")
    satirlar = metin.splitlines(True)
    if not satirlar:
        raise ValueError("liste boş")
    return list(csv.DictReader(satirlar, delimiter=max(",;\t", key=satirlar[0].count))), hashlib.sha256(ham).hexdigest()


def sayi(s, nerede):
    try:
        return float(str(s).strip().replace(",", "."))
    except ValueError:
        raise ValueError(f"{nerede}: sayı değil veya boş: {s!r}")


def ata(birimler, kollar, r):
    """birimler: [(ad, katman, puan)]. Katman içinde bloklar; artanlar tek havuzda bloklanır."""
    boy, sonuc, artan = len(kollar), {}, []

    def blokla(liste):
        for i in range(0, len(liste) - boy + 1, boy):
            for (ad, _, _), k in zip(liste[i:i + boy], r.sample(kollar, boy)):
                sonuc[ad] = k
        return liste[len(liste) // boy * boy:]

    for kat in sorted({b[1] for b in birimler}):
        grup = [b for b in birimler if b[1] == kat]
        r.shuffle(grup)
        grup.sort(key=lambda b: b[2])  # Eşit puanlıların sırası rastgele kalır
        artan += blokla(grup)
    for (ad, _, _), k in zip(blokla(artan), r.sample(kollar, boy)):
        sonuc[ad] = k
    return sonuc


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--liste", type=Path); p.add_argument("--n", type=int); p.add_argument("--kimlik")
    p.add_argument("--gruplar", nargs="+", required=True); p.add_argument("--oran", type=int, nargs="+")
    p.add_argument("--katman", nargs="+", default=[]); p.add_argument("--esle"); p.add_argument("--kume")
    p.add_argument("--tohum", type=int); p.add_argument("--cikti", type=Path, required=True)
    a = p.parse_args()
    kayit = a.cikti.with_name(a.cikti.stem + "_kaydi.json")
    try:
        if a.cikti.exists() or kayit.exists():
            raise ValueError(f"{a.cikti} veya {kayit.name} zaten var; atama bir kez yapılır")
        oran = a.oran or [1] * len(a.gruplar)
        if len(set(a.gruplar)) != len(a.gruplar) or len(a.gruplar) < 2 or len(oran) != len(a.gruplar) or min(oran) < 1:
            raise ValueError("en az iki farklı grup ve her gruba bir oran gerekir")
        if bool(a.liste) == bool(a.n):
            raise ValueError("--liste veya --n (yalnızca biri) gerekli")
        kollar = [g for g, o in zip(a.gruplar, oran) for _ in range(o)]
        tohum = a.tohum if a.tohum is not None else secrets.randbelow(2 ** 31)
        r, ozet, denge = random.Random(tohum), None, []
        if a.n:
            if a.katman or a.esle or a.kume or a.n < len(kollar):
                raise ValueError("--n ile katman, eşleme ve küme kullanılamaz; sayı da en az bir blok olmalı")
            sira = []
            while len(sira) < a.n:
                blok = kollar * r.choice((1, 2))
                r.shuffle(blok)
                sira += blok
            alanlar, satirlar = ["sira", "grup"], [{"sira": i, "grup": g} for i, g in enumerate(sira[:a.n], 1)]
            yontem = f"değişken büyüklükte permütasyon blokları ({len(kollar)} ve {2 * len(kollar)})"
            birim_say = Counter(s["grup"] for s in satirlar)
        else:
            satirlar, ozet = oku(a.liste)
            for s in [a.kimlik, *a.katman, a.esle, a.kume]:
                if s and (not satirlar or s not in satirlar[0]):
                    raise ValueError(f"listede '{s}' sütunu yok")
            if not a.kimlik:
                raise ValueError("--kimlik gerekli")
            if "grup" in satirlar[0]:
                raise ValueError("listede zaten 'grup' sütunu var")
            kimlik = [(s[a.kimlik] or "").strip() for s in satirlar]
            if "" in kimlik or len(set(kimlik)) != len(kimlik):
                raise ValueError("kimlik sütununda boş veya yinelenen değer var")
            anahtar = a.kume or a.kimlik
            uyeler = {}
            for s in satirlar:
                ad = (s[anahtar] or "").strip()
                if not ad or any(not (s[k] or "").strip() for k in a.katman):
                    raise ValueError(f"{s[a.kimlik]}: küme veya katman değeri boş")
                uyeler.setdefault(ad, []).append(s)
            birimler = []
            for ad, u in uyeler.items():
                kat = {tuple(s[k].strip() for k in a.katman) for s in u}
                if len(kat) > 1:
                    raise ValueError(f"{ad} kümesinde birden çok katman değeri var; katman küme düzeyinde olmalı")
                birimler.append((ad, kat.pop(), statistics.fmean(sayi(s[a.esle], s[a.kimlik]) for s in u) if a.esle else 0.0))
            if len(birimler) < len(kollar):
                raise ValueError("birim sayısı grup sayısına yetmiyor")
            sonuc = ata(birimler, kollar, r)
            for s in satirlar:
                s["grup"] = sonuc[s[anahtar].strip()]
            alanlar = list(satirlar[0])
            yontem = ("küme ataması, " if a.kume else "") + ("katmanlı " if a.katman else "") + ("eşleştirilmiş " if a.esle else "") + f"blok randomizasyon (blok {len(kollar)})"
            birim_say = Counter(sonuc.values())
            for k in a.katman:
                for v in sorted({s[k].strip() for s in satirlar}):
                    denge.append(f"{k}={v}: " + ", ".join(f"{g} {sum(s['grup'] == g and s[k].strip() == v for s in satirlar)}" for g in a.gruplar))
            if a.esle:
                for g in a.gruplar:
                    x = [sayi(s[a.esle], "") for s in satirlar if s["grup"] == g]
                    denge.append(f"{a.esle}, {g}: ortalama {statistics.fmean(x):.2f}" + (f", ss {statistics.stdev(x):.2f}" if len(x) > 1 else ""))
        a.cikti.parent.mkdir(parents=True, exist_ok=True)
        with a.cikti.open("x", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, alanlar, extrasaction="ignore")
            w.writeheader(); w.writerows(satirlar)
        bilgi = {"tarih": datetime.datetime.now().isoformat(timespec="seconds"), "yontem": yontem, "tohum": tohum, "gruplar": dict(zip(a.gruplar, oran)),
                 "birim": a.kume or "kişi", "birim_sayilari": birim_say, "kisi_sayilari": Counter(s["grup"] for s in satirlar),
                 "katman": a.katman, "esleme": a.esle, "denge": denge, "liste_sha256": ozet, "python": sys.version.split()[0]}
        kayit.write_text(json.dumps(bilgi, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(bilgi, ensure_ascii=False, indent=2))
        if a.kume and min(birim_say.values()) < 4:
            print("UYARI: grup başına 4'ten az küme var; küme etkisi uygulama etkisinden ayrılamaz.")
    except (OSError, ValueError) as e:
        print("HATA:", e); return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
