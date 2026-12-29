"""Makale metninde atıflı cümleleri ve sayıları denetim için ayıklar. Dışarıya veri göndermez.
python metin_denetle.py iddia taslak.md --kayit iddialar.json
    Atıflı her cümleyi kayda ekler. Cümle değiştiyse önceki karar düşer. Kararı boş veya sorunlu olanları listeler.
    karar: DESTEKLIYOR | KISMEN | DESTEKLEMIYOR | ERISILEMEDI ; dayanak: kaynaktan kısa alıntı ve yeri
python metin_denetle.py sayi taslak.md --analiz analiz
    Atıfsız cümlelerdeki sayıları analiz çıktılarında arar. Eşleşme ipucudur, doğruluk kanıtı değildir.
python metin_denetle.py iz taslak.md --analiz analiz --kayit sayilar.json [--cikti sayi_izi.md]
    Atıfsız cümle ve tablolardaki her sayıyı kayda ekler: olcum (değişken), grup, test, dosya, satir (çıktıdaki satırın aynısı).
    Satırın dosyada durduğunu ve sayıyı içerdiğini denetler; metin veya çıktı değişince kayıt düşer. Doğru satır mı kararı okuyanındır.
Çıkış kodu: 0 açık madde yok, 1 var, 2 kullanım hatası."""
import argparse, json, re, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
KARAR = {"DESTEKLIYOR", "KISMEN", "DESTEKLEMIYOR", "ERISILEMEDI"}
ATIF = re.compile(r"\[[^\]]*(?<![\w.])@[\w:-]+[^\]]*\]")
SAYI = re.compile(r"(?<![\w.,/@])\d*(?:[.,]?\d+)+(?![\w/]|[.,]\d)")
KISALTMA = re.compile(r"\b(et al|vd|vb|ve ark|bkz|örn|vs|Fig|Eq|Dr|Prof|No|cf|i\.e|e\.g|s|p)\.$", re.I)


def cumleler(metin):
    metin = re.sub(r"```.*?```", "", metin, flags=re.S)
    metin = re.sub(r"^\s*#.*$", "", metin, flags=re.M)
    metin = re.split(r"^\s*(?:Kaynakça|References)\s*$", metin, flags=re.M | re.I)[0]
    for par in re.split(r"\n\s*\n|\n(?=\s*(?:[-*|]|\d+\.)\s)", metin):
        par, bas = " ".join(par.split()), 0
        for m in re.finditer(r"[.!?][\"”’)]?\s+(?=[A-ZÇĞİÖŞÜ\"“(])", par):
            if KISALTMA.search(par[bas:m.start() + 1]):
                continue
            yield par[bas:m.end()].strip()
            bas = m.end()
        if par[bas:].strip():
            yield par[bas:].strip()


def iddia(a):
    eski = {}
    if a.kayit.exists():
        eski = {x["cumle"]: x for x in json.loads(a.kayit.read_text(encoding="utf-8-sig"))}
    liste, acik = [], []
    for c in dict.fromkeys(cumleler(a.metin.read_text(encoding="utf-8-sig"))):
        if not ATIF.search(c):
            continue
        x = eski.get(c) or {"cumle": c, "karar": "", "dayanak": "", "yazar_karari": ""}
        x["no"] = f"I{len(liste) + 1}"
        x["kaynaklar"] = re.findall(r"(?<![\w.])@([\w:-]+)", " ".join(ATIF.findall(c)))
        liste.append(x)
        if x["karar"] not in KARAR:
            acik.append((x, "denetlenmedi"))
        elif x["karar"] == "DESTEKLIYOR" and not str(x.get("dayanak", "")).strip():
            acik.append((x, "dayanak yazılmamış"))
        elif x["karar"] != "DESTEKLIYOR" and not str(x.get("yazar_karari", "")).strip():
            acik.append((x, x["karar"]))
    a.kayit.write_text(json.dumps(liste, ensure_ascii=False, indent=2), encoding="utf-8")
    for x, neden in acik:
        print(f"{x['no']} [{neden}] {', '.join(x['kaynaklar'])}: {x['cumle'][:160]}")
    print(f"\n{len(liste)} atıflı cümle, {len(acik)} açık madde")
    if not liste:
        print("UYARI: [@id] biçiminde atıf bulunamadı")
    return 1 if acik or not liste else 0


def deger(s):
    """Metindeki sayının olası değerleri ve ondalık basamağı (1.234 hem binlik hem ondalık olabilir)."""
    v = []
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", s):
        v.append((float(re.sub(r"[.,]", "", s)), 0))
    if len(re.findall(r"[.,]", s)) <= 1:
        t = s.replace(",", ".")
        v.append((float(t), len(t.split(".")[1]) if "." in t else 0))
    return v


def sayi(a):
    if not a.analiz.is_dir():
        print("Analiz klasörü yok:", a.analiz); return 2
    cikti = {}
    for f in sorted(a.analiz.rglob("*")):
        if f.suffix.lower() in {".txt", ".md", ".csv", ".json", ".log", ".tsv"} and f.stat().st_size < 5_000_000:
            ham = f.read_text(encoding="utf-8-sig", errors="replace")
            # Çıktılarda virgül çoğunlukla ayraçtır; iki okuma da denenir
            for s in set(re.findall(r"\d*\.?\d+(?:[eE][-+]?\d+)?", ham)) | {x.replace(",", ".") for x in re.findall(r"(?<!\d)\d+,\d+(?!\d)", ham)}:
                try:
                    cikti.setdefault(float(s), f.name)
                except ValueError:
                    pass
    yok = bulundu = atlandi = 0
    for c in cumleler(a.metin.read_text(encoding="utf-8-sig")):
        if ATIF.search(c):
            continue  # Kaynaktan gelen sayılar iddia denetimine girer
        for m in SAYI.finditer(c):
            s, once, sonra = m.group(), c[:m.start()].rstrip(), c[m.end():m.end() + 1]
            tam = s.isdigit()
            if (tam and (int(s) <= 10 or 1900 <= int(s) <= 2100)) or once.endswith("<"):
                atlandi += 1
                continue
            adaylar = deger(s)
            if sonra == "%" or once.endswith("%"):
                adaylar += [(v / 100, d + 2) for v, d in adaylar]
            if any(abs(o - v) <= 0.5 * 10 ** -d + 1e-9 for v, d in adaylar for o in cikti):
                bulundu += 1
            else:
                yok += 1
                print(f"ÇIKTIDA YOK  {s}: {c[:160]}")
    print(f"\n{bulundu} sayı çıktıda var, {yok} yok; {atlandi} atlandı (10 ve altı, yıl, '<' eşiği): bunlara elle bak")
    return 1 if yok else 0


def sayilar_(c):
    for m in SAYI.finditer(c):
        s, once, sonra = m.group(), c[:m.start()].rstrip(), c[m.end():m.end() + 1]
        if (s.isdigit() and (int(s) <= 10 or 1900 <= int(s) <= 2100)) or once.endswith("<"):
            yield m, None
        else:
            adaylar = deger(s)
            yield m, adaylar + ([(v / 100, d + 2) for v, d in adaylar] if sonra == "%" or once.endswith("%") else [])


def cikti_sayilari(satir):
    l = set()
    for s in set(re.findall(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", satir)) | {x.replace(",", ".") for x in re.findall(r"(?<!\d)\d*,\d+(?!\d)", satir)}:
        try:
            l.add(abs(float(s)))
        except ValueError:
            pass
    return l


def iz(a):
    if not a.analiz.is_dir():
        print("Analiz klasörü yok:", a.analiz); return 2
    dosya = {f.relative_to(a.analiz).as_posix(): f.read_text(encoding="utf-8-sig", errors="replace").splitlines() for f in sorted(a.analiz.rglob("*"))
             if f.suffix.lower() in {".txt", ".md", ".csv", ".json", ".log", ".tsv"} and f.stat().st_size < 5_000_000}
    endeks = [(ad, i, s, cikti_sayilari(s)) for ad, l in dosya.items() for i, s in enumerate(l) if s.strip()]
    eski = {}
    if a.kayit.exists():
        eski = {(x["cumle"], x["sayi"], x["sira"]): x for x in json.loads(a.kayit.read_text(encoding="utf-8-sig"))}
    uyar = lambda ad, l: any(abs(o - abs(v)) <= .5 * 10 ** -d + 1e-9 for v, d in ad for o in l)
    liste, acik, atlanan = [], [], 0
    for c in dict.fromkeys(cumleler(a.metin.read_text(encoding="utf-8-sig"))):
        if ATIF.search(c):
            continue
        for sira, (m, adaylar) in enumerate(sayilar_(c)):
            if adaylar is None:
                atlanan += 1; continue
            x = eski.get((c, m.group(), sira)) or {"cumle": c, "sayi": m.group(), "sira": sira, "olcum": "", "grup": "", "test": "", "dosya": "", "satir": "", "yazar_karari": ""}
            x["no"] = f"S{len(liste) + 1}"
            gecen = [(ad, i, s) for ad, i, s, l in endeks if uyar(adaylar, l)]
            x["gectigi_yer"] = len(gecen)
            liste.append(x)
            if str(x.get("yazar_karari") or "").strip():
                continue
            if not x["dosya"] or not x["satir"]:
                acik.append((x, "bağlanmadı" if gecen else "ÇIKTIDA YOK", gecen))
            elif x["dosya"] not in dosya or x["satir"].strip() not in (s.strip() for s in dosya[x["dosya"]]):
                acik.append((x, "yazılan satır artık çıktıda yok", gecen))
            elif not uyar(adaylar, cikti_sayilari(x["satir"])):
                acik.append((x, "yazılan satırda bu sayı yok", gecen))
            elif not (str(x.get("olcum") or "").strip() and str(x.get("grup") or "").strip() and str(x.get("test") or "").strip()):
                acik.append((x, "ölçüm, grup veya test boş (yoksa '-' yazın)", gecen))
    a.kayit.write_text(json.dumps(liste, ensure_ascii=False, indent=1), encoding="utf-8")
    for x, neden, gecen in acik:
        print(f"{x['no']} [{neden}] {x['sayi']}: {x['cumle'][:150]}")
        for ad, i, s in gecen[:3]:
            print(f"     aday {ad}:{i + 1}: {s.strip()[:160]}")
    if a.cikti:
        g = lambda t: str(t or "").replace("|", "/")
        c = ["# Sayıların izi", "", "Soldaki cümle ile sağdaki çıktı satırı aynı değişkeni, grubu ve testi mi anlatıyor?", "",
             "| No | Sayı | Cümle | Ölçüm / grup / test | Çıktı başlığı | Çıktı satırı | Kaç yerde geçiyor |", "|---|---|---|---|---|---|---|"]
        for x in liste:
            b = dosya.get(x["dosya"], [""])[0] if x["dosya"].endswith((".csv", ".tsv")) else ""
            c.append(f"| {x['no']} | {x['sayi']} | {g(x['cumle'])} | {g(x['olcum'])} / {g(x['grup'])} / {g(x['test'])} | {g(b)[:200]} | {g(x['dosya'])}: {g(x['satir'])} | {x['gectigi_yer']} |")
        a.cikti.write_text("\n".join(c) + "\n", encoding="utf-8")
    cok = sum(x["gectigi_yer"] > 1 for x in liste)
    print(f"\n{len(liste)} sayı, {len(acik)} açık; {cok} tanesi çıktıda birden çok yerde geçiyor, önce onlara bakın. {atlanan} atlandı (10 ve altı, yıl, '<' eşiği)")
    return 1 if acik or not liste else 0


def main():
    p = argparse.ArgumentParser()
    alt = p.add_subparsers(dest="is_", required=True)
    i = alt.add_parser("iddia"); i.add_argument("metin", type=Path); i.add_argument("--kayit", type=Path, required=True)
    s = alt.add_parser("sayi"); s.add_argument("metin", type=Path); s.add_argument("--analiz", type=Path, required=True)
    z = alt.add_parser("iz"); z.add_argument("metin", type=Path); z.add_argument("--analiz", type=Path, required=True); z.add_argument("--kayit", type=Path, required=True); z.add_argument("--cikti", type=Path)
    a = p.parse_args()
    try:
        return {"iddia": iddia, "sayi": sayi, "iz": iz}[a.is_](a)
    except (OSError, ValueError, KeyError, TypeError) as e:
        print("HATA:", e); return 2


if __name__ == "__main__":
    sys.exit(main())
