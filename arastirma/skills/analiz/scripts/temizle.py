"""Veri dosyasındaki yazım ve biçim sorunlarını bulur, yalnızca onaylananları yeni bir dosyada düzeltir. Ağa çıkmaz.
python temizle.py bul    veri.xlsx --klasor temizlik [--kimlik no] [--aralik "m1:1-5" "yas:18-65"] [--eksik 99 -1]
    oneriler.csv (onay sütunu boş) ve oneriler.md yazar; veriye dokunmaz
python temizle.py uygula veri.xlsx --klasor temizlik --cikti veri_temiz.csv
    yalnızca onay = evet satırlarını uygular; her hücreyi degisiklikler.csv dosyasına yazar
oneriler.csv içinde 'yeni' değeri düzeltilebilir; boş 'yeni' hücreyi eksik yapar. satir = Excel'deki satır numarası."""
import argparse, collections, csv, datetime, difflib, hashlib, json, re, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
try:
    import pandas as pd
except ImportError:
    sys.exit("HATA: pandas kurulu değil. Kullanıcı onaylarsa: python -m pip install pandas openpyxl")

BASLIK = ["no", "kural", "guven", "sutun", "eski", "yeni", "adet", "satirlar", "gerekce", "onay"]
YOKLAR = {"", "-", "--", ".", "?", "na", "n/a", "nan", "null", "none", "yok", "boş", "bos", "cevap yok", "belirtilmemiş", "#n/a", "#yok"}
class Ham(str):
    """Dosyada zaten sayı olarak duran hücre: yazımı belirsiz sayılmaz"""


kucuk = lambda t: t.replace("İ", "i").replace("I", "ı").lower()


def oku(yol):
    """Bütün hücreleri dosyada göründüğü metin olarak okur; boş hücre ''"""
    u = yol.suffix.lower()
    if u in (".xlsx", ".xlsm", ".xls"):
        d = pd.read_excel(yol, dtype=object, keep_default_na=False)
    elif u == ".sav":
        d = pd.read_spss(yol).astype(object)
    else:
        for k in ("utf-8-sig", "cp1254"):
            try:
                ilk = yol.read_text(encoding=k).splitlines()[0]
                break
            except UnicodeDecodeError:
                continue
        d = pd.read_csv(yol, sep=max(";\t,", key=ilk.count), encoding=k, dtype=str, keep_default_na=False)

    def metin(x):
        if x is None or (not isinstance(x, str) and pd.isna(x)):
            return ""
        if isinstance(x, (datetime.datetime, pd.Timestamp)):
            return x.strftime("%Y-%m-%d") if (x.hour, x.minute, x.second) == (0, 0, 0) else x.strftime("%Y-%m-%d %H:%M:%S")
        if isinstance(x, float) and x.is_integer():
            return Ham(int(x))
        return Ham(x) if isinstance(x, (int, float)) else str(x)
    d.columns = [str(c) for c in d.columns]
    if d.columns.duplicated().any():
        raise ValueError(f"aynı adlı sütunlar var: {list(d.columns[d.columns.duplicated()])}")
    return d.apply(lambda s: s.map(metin)).astype(object)


def sayi(t):
    """(değer, belirsiz) ya da None. 1.234 gibi yazımlar binlik mi ondalık mı belli değildir."""
    t = re.sub(r"[\s\u00a0]", "", t)
    if re.fullmatch(r"[+-]?\d+", t):
        return (t.lstrip("+"), False)
    if re.fullmatch(r"[+-]?\d*[.,]\d+", t):
        return (re.sub(r"^([+-]?)\.", r"\g<1>0.", t.replace(",", ".")), bool(re.fullmatch(r"[+-]?[1-9]\d{0,2}[.,]\d{3}", t)))
    if re.fullmatch(r"[+-]?\d{1,3}(\.\d{3})+,\d+", t):
        return (t.replace(".", "").replace(",", "."), False)
    if re.fullmatch(r"[+-]?\d{1,3}(,\d{3})+\.\d+", t):
        return (t.replace(",", ""), False)
    return None


def tarih(t):
    """(ISO, belirsiz) ya da None. Gün önce varsayılır; 03/04/2025 gibi yazım belirsizdir."""
    t = t.strip()
    m = re.fullmatch(r"(\d{4})[-./](\d{1,2})[-./](\d{1,2})", t)
    if m:
        y, a, g, b = int(m[1]), int(m[2]), int(m[3]), False
    else:
        m = re.fullmatch(r"(\d{1,2})[-./](\d{1,2})[-./](\d{4}|\d{2})", t)
        if not m:
            return None
        g, a, y, b = int(m[1]), int(m[2]), int(m[3]), False
        if a > 12 >= g:
            g, a = a, g
            b = True
        elif g <= 12 and g != a:
            b = True
        if y < 100:
            y += 2000 if y <= datetime.date.today().year % 100 else 1900
            b = True
    try:
        return datetime.date(y, a, g).isoformat(), b
    except ValueError:
        return None


def bul(a, d):
    o = []

    def ekle(kural, guven, sutun, eski, yeni, satir, gerekce):
        o.append([len(o) + 1, kural, guven, sutun, eski, yeni, len(satir), " ".join(str(i + 2) for i in satir), gerekce, ""])

    aralik = {}
    for x in a.aralik:
        m = re.fullmatch(r"(.+):(-?[\d.]+)-(-?[\d.]+)", x)
        if not m or m[1] not in d:
            raise ValueError(f"--aralik anlaşılmadı veya sütun yok: {x}")
        aralik[m[1]] = (float(m[2]), float(m[3]))
    if a.kimlik and a.kimlik not in d:
        raise ValueError(f"kimlik sütunu yok: {a.kimlik}")
    for s in d.columns:
        yer = collections.defaultdict(list)
        for i, x in enumerate(d[s]):
            yer[x].append(i)
        yer.pop("", None)
        if not yer:
            ekle("bos_sutun", "bilgi", s, "", "", [], "sütun tamamen boş")
            continue
        tek = lambda x: re.sub(r"[\s\u00a0]+", " ", x).strip()
        dolu = {x: v for x, v in yer.items() if kucuk(tek(x)) not in YOKLAR}
        for x, v in yer.items():
            if x not in dolu:
                ekle("eksik", "belirsiz", s, x, "", v, "eksik veri işareti gibi duruyor")
        n = sum(map(len, dolu.values()))
        sy, tr = {x: sayi(x) for x in dolu}, {x: tarih(x) for x in dolu}
        oran = lambda q: sum(len(dolu[x]) for x in dolu if q[x]) / max(n, 1)
        if s == a.kimlik:
            for x, v in yer.items():
                if len(v) > 1:
                    ekle("yinelenen_kimlik", "sorun", s, x, "", v, "aynı kimlik birden çok satırda; hangisinin geçerli olduğuna siz karar verin")
            continue
        if oran(tr) >= .8 and oran(tr) > oran(sy):
            for x, v in dolu.items():
                if not tr[x]:
                    ekle("tarih", "sorun", s, x, x, v, "tarih olarak okunamadı")
                elif tr[x][0] != x:
                    ekle("tarih", "belirsiz" if tr[x][1] else "kesin", s, x, tr[x][0], v, "gün/ay sırası veya yüzyıl belirsiz; önerilen tarihe bakın" if tr[x][1] else "tek tarih biçimi")
            continue
        if oran(sy) >= .8:
            deger = {}
            # Sütunda başka ondalık yazım varsa 1.250 de ondalıktır
            ondalik = {m[1] for x in dolu if (m := re.fullmatch(r"\s*[+-]?\d*([.,])(\d+)\s*", x)) and len(m[2]) != 3}
            for x, v in dolu.items():
                if not sy[x]:
                    ekle("sayi", "sorun", s, x, x, v, "sayı sütununda sayı değil")
                    continue
                deger[x] = float(sy[x][0])
                if sy[x][1] and not isinstance(x, Ham) and not ondalik & set(x):
                    ekle("sayi", "belirsiz", s, x, re.sub(r"[.,\s]", "", x), v, f"binlik ayırıcı varsayıldı; ondalıksa 'yeni' değerini {sy[x][0]} yapın")
                elif sy[x][0] != x:
                    ekle("sayi", "kesin", s, x, sy[x][0], v, "sayı metin olarak girilmiş")
            # Eksik kodu: listede ve diğer değerlerden açıkça kopuk
            kod = {k for k in a.eksik} | {-99., -9., -1., 99., 999., 9999.}
            normal = [q for q in deger.values() if q not in kod]
            for x, q in deger.items():
                uzak = normal and ((q < 0 <= min(normal)) or q > 3 * max(max(normal), 1))
                if q in a.eksik or (q in kod and uzak):
                    ekle("eksik", "belirsiz", s, x, "", dolu[x], "eksik veri kodu gibi duruyor" + ("" if q not in a.eksik else " (siz verdiniz)"))
                elif s in aralik and not aralik[s][0] <= q <= aralik[s][1]:
                    ekle("aralik", "sorun", s, x, x, dolu[x], f"{aralik[s][0]:g}-{aralik[s][1]:g} aralığı dışında")
            continue
        if s in aralik:
            ekle("aralik", "sorun", s, "", "", [], "sütun sayısal değil, aralık denetlenemedi")
        # Kategori: az sayıda farklı değer varsa yazım birleştirme; değilse yalnızca boşluk
        grup = collections.defaultdict(list)
        for x in dolu:
            grup[re.sub(r"[^\w+]+", " ", kucuk(tek(x))).strip() or tek(x)].append(x)
        if len(grup) <= max(20, n * .2) and n > len(grup):
            asil = {}
            for g, xs in grup.items():
                top = collections.Counter()
                for x in xs:
                    top[tek(x)] += len(dolu[x])
                asil[g] = top.most_common(1)[0][0]
                for x in xs:
                    if x != asil[g]:
                        ekle("kategori" if tek(x) != asil[g] else "bosluk", "kesin", s, x, asil[g], dolu[x], "aynı kategorinin farklı yazımı")
            sirali = sorted(grup, key=lambda g: sum(len(dolu[x]) for x in grup[g]))
            for i, g in enumerate(sirali):
                for h in reversed(sirali[i + 1:]):
                    if len(g) > 3 and not re.search(r"\d", g + h) and difflib.SequenceMatcher(None, g, h).ratio() >= .8:
                        for x in grup[g]:
                            ekle("kategori", "belirsiz", s, x, asil[h], dolu[x], "yazım hatası olabilir; ayrı kategoriyse hayır deyin")
                        break
        else:
            for x, v in dolu.items():
                if tek(x) != x:
                    ekle("bosluk", "kesin", s, x, tek(x), v, "fazla boşluk")
    kopya = [i for i, k in enumerate(d.duplicated()) if k]
    if kopya:
        ekle("yinelenen_satir", "belirsiz", "", "", "SIL", kopya, "bütün sütunları önceki bir satırla aynı; ilki kalır. Kimlik sütunu yoksa farklı kişiler de olabilir")
    a.klasor.mkdir(parents=True, exist_ok=True)
    hedef = a.klasor / "oneriler.csv"
    if hedef.exists():
        raise ValueError(f"{hedef} var; onaylarınız silinmesin diye üzerine yazılmadı. Başka klasör verin veya dosyayı kaldırın.")
    with hedef.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";"); w.writerow(BASLIK); w.writerows(o)
    (a.klasor / "kaynak.json").write_text(json.dumps({"dosya": a.veri.name, "sha256": ozet(a.veri), "satir": len(d), "sutun": len(d.columns)}, ensure_ascii=False), encoding="utf-8")
    g = lambda x: str(x).replace("|", "/")[:60]
    c = [f"# Temizlik önerileri: {a.veri.name}", "", f"{len(d)} satır, {len(d.columns)} sütun, {len(o)} öneri. Hiçbir şey değiştirilmedi.", ""]
    for t, ac in (("kesin", "anlamı değiştirmeyen düzeltmeler"), ("belirsiz", "tek tek karar ister"), ("sorun", "otomatik düzeltilemez; doğru değeri kaynaktan bulun"), ("bilgi", "")):
        x = [q for q in o if q[2] == t]
        if x:
            c += [f"## {t} ({len(x)}) {ac}", "", "| No | Kural | Sütun | Eski | Yeni | Adet | Satırlar | Gerekçe |", "|---|---|---|---|---|---|---|---|"]
            c += [f"| {q[0]} | {q[1]} | {g(q[3])} | `{g(q[4])}` | `{g(q[5])}` | {q[6]} | {g(q[7])} | {q[8]} |" for q in x] + [""]
    (a.klasor / "oneriler.md").write_text("\n".join(c), encoding="utf-8")
    print(f"{len(o)} öneri:", dict(collections.Counter(q[2] for q in o)), "->", a.klasor / "oneriler.md")


def ozet(yol):
    return hashlib.sha256(yol.read_bytes()).hexdigest()


def uygula(a, d):
    if not a.cikti or a.cikti.resolve() == a.veri.resolve():
        raise ValueError("--cikti gerekli ve özgün dosyadan farklı olmalı")
    if a.cikti.suffix.lower() != ".csv":
        raise ValueError("--cikti .csv olmalı")
    k = json.loads((a.klasor / "kaynak.json").read_text(encoding="utf-8"))
    if k["sha256"] != ozet(a.veri):
        raise ValueError("özgün dosya önerilerden sonra değişmiş; 'bul' adımını yeni bir klasörle yineleyin")
    ham = (a.klasor / "oneriler.csv").read_bytes()
    try:
        metin = ham.decode("utf-8-sig")
    except UnicodeDecodeError:
        metin = ham.decode("cp1254")  # Excel'den kaydedilmişse
    o = list(csv.DictReader(metin.splitlines(True), delimiter=";" if metin.split("\n")[0].count(";") > 5 else ","))
    y, gunluk, sil, eslesmeyen = d.copy(), [], [], []
    bekleyen = [q["no"] for q in o if q["guven"] != "bilgi" and kucuk(q["onay"].strip()) not in ("evet", "hayır", "hayir")]
    degisen = set()
    for q in o:
        if kucuk(q["onay"].strip()) != "evet":
            continue
        satir = [int(i) - 2 for i in q["satirlar"].split()]
        if q["kural"] == "yinelenen_satir":
            sil += satir
            continue
        for i in satir:
            if d.at[i, q["sutun"]] != q["eski"]:
                eslesmeyen.append(q["no"])
            elif (i, q["sutun"]) in degisen:
                raise ValueError(f"satır {i + 2}, {q['sutun']} için iki ayrı onaylı öneri var (no {q['no']}); birini hayır yapın")
            elif q["yeni"] != q["eski"]:
                y.at[i, q["sutun"]] = q["yeni"]; degisen.add((i, q["sutun"]))
                gunluk.append([i + 2, q["sutun"], q["eski"], q["yeni"], q["kural"], q["no"]])
    if eslesmeyen:
        raise ValueError(f"'eski' değeri veriyle uyuşmayan öneriler: {sorted(set(eslesmeyen))}. 'eski' sütunu değiştirilmemeli; Excel tarih veya sayı biçimini bozmuş olabilir.")
    # Denetim: günlükte olmayan hiçbir hücre değişmemiş olmalı
    fark = {(i, s) for s in d.columns for i in range(len(d)) if d.at[i, s] != y.at[i, s]}
    assert fark == degisen, "günlük ile fark uyuşmuyor"
    gunluk += [[i + 2, "(satır)", "", "SILINDI", "yinelenen_satir", ""] for i in sorted(set(sil))]
    y = y.drop(index=sorted(set(sil)))
    a.cikti.parent.mkdir(parents=True, exist_ok=True)
    y.to_csv(a.cikti, sep=",", index=False, encoding="utf-8-sig")
    with (a.klasor / "degisiklikler.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";"); w.writerow(["satir", "sutun", "eski", "yeni", "kural", "oneri_no"]); w.writerows(gunluk)
    s = collections.Counter(g[4] for g in gunluk)
    print(f"{len(degisen)} hücre değişti, {len(set(sil))} satır silindi; {len(d)} satırdan {len(y)} kaldı.", dict(s))
    print("Özgün dosya değişmedi:", ozet(a.veri) == k["sha256"], "->", a.cikti)
    if bekleyen:
        print(f"UYARI: {len(bekleyen)} öneri karar bekliyor, uygulanmadı: {' '.join(bekleyen[:40])}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("is_", choices=["bul", "uygula"]); p.add_argument("veri", type=Path)
    p.add_argument("--klasor", type=Path, required=True); p.add_argument("--cikti", type=Path)
    p.add_argument("--kimlik"); p.add_argument("--aralik", nargs="+", default=[]); p.add_argument("--eksik", nargs="+", type=float, default=[])
    a = p.parse_args()
    try:
        {"bul": bul, "uygula": uygula}[a.is_](a, oku(a.veri))
    except (OSError, ValueError, KeyError) as e:
        print("HATA:", e)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
