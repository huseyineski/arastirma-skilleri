"""Kullanıcı dosyasını konu araştırması için okur. İnternete bağlanmaz, dosyayı değiştirmez.
python dosya_oku.py DOSYA_veya_KLASOR [...] [--cikti dosya_metni.md]
Metin (.docx .pptx .txt .md .tex): içeriği yazar.
Veri (.xlsx .xlsm .csv .tsv): yalnız sütun profili yazar; satırları ve metin yanıtlarını göstermez.
PDF ve görseller: listeler, Read aracıyla okunmalıdır."""
import argparse, collections, csv, io, re, sys, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "makale" / "scripts"))
sys.dont_write_bytecode = True
try:
    from dergi_bul import xlsx_sayfalari
except ImportError:
    sys.exit("HATA: makale skill'i bulunamadı; konu ile yan yana kurulu olmalı")

METIN, VERI = {".txt", ".md", ".tex"}, {".xlsx", ".xlsm", ".csv", ".tsv"}
READ = {".pdf", ".png", ".jpg", ".jpeg"}
CEVIR = {".doc": "Word'de .docx olarak kaydedin", ".ppt": ".pptx olarak kaydedin", ".xls": ".xlsx olarak kaydedin",
         ".sav": "SPSS'ten .csv veya .xlsx olarak dışa aktarın", ".dta": "Stata'dan .csv olarak dışa aktarın"}
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"


def coz(yol):
    b = yol.read_bytes()
    for k in ("utf-8-sig", "utf-16" if b[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8", "cp1254"):
        try:
            return b.decode(k)
        except UnicodeDecodeError:
            pass
    return b.decode("latin-1")


def kendi_metni(e):
    """Paragrafın metni; içindeki metin kutusu paragrafları ayrıca okunduğundan atlanır."""
    c = []
    for x in e:
        if x.tag == W + "p" or x.tag.endswith("}Fallback"):
            continue
        c.append("\t" if x.tag == W + "tab" else (x.text or "") if x.tag == W + "t" else kendi_metni(x))
    return "".join(c)


def docx(yol):
    with zipfile.ZipFile(yol) as z:
        def oku(ad):
            c = []
            kok = ET.fromstring(z.read(ad))
            for ust in list(kok.iter()):  # Fallback, metin kutusunun eski Word için kopyasıdır
                for alt in [x for x in ust if x.tag.endswith("}Fallback")]:
                    ust.remove(alt)
            for p in kok.iter(W + "p"):
                # Silinmiş değişiklikler w:delText içinde olduğundan alınmaz
                t = kendi_metni(p).strip()
                stil = p.find(f"{W}pPr/{W}pStyle")
                s = stil.get(W + "val", "") if stil is not None else ""
                m = re.match(r"(?:Heading|Balk|Başlık)\s?(\d)", s)
                if t:
                    c.append("#" * min(int(m[1]) + 1, 6) + " " + t if m else t)
            return c
        c = oku("word/document.xml")
        if "word/footnotes.xml" in z.namelist():
            d = oku("word/footnotes.xml")
            c += (["", "Dipnotlar:"] + d) if d else []
    return "\n".join(c)


def pptx(yol):
    c = []
    with zipfile.ZipFile(yol) as z:
        s = [a for a in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", a)]
        for no, a in sorted((int(re.search(r"(\d+)\.xml", x)[1]), x) for x in s):
            c.append(f"\nSlayt {no}:")
            for p in ET.fromstring(z.read(a)).iter(A + "p"):
                t = "".join(x.text or "" for x in p.iter(A + "t")).strip()
                if t:
                    c.append(t)
    return "\n".join(c)


def sayi(x):
    x = x.strip().replace("\u00a0", "")
    if re.fullmatch(r"-?\d+,\d+", x):
        x = x.replace(",", ".")
    try:
        return float(x)
    except ValueError:
        return None


KISISEL = re.compile(r"\b(ad|adı|adi|isim|soyad\w*|tc|tckn|kimlik\w*|e-?posta|e-?mail|mail|telefon|tel|gsm|adres|address|"
                     r"name|surname|phone|ip|öğrenci no|ogrenci no|sicil\w*|doğum tarihi|dogum tarihi)\b", re.I)


EKSIK = {"", "NULL", "NA", "N/A", "#NULL!", "#N/A", "NAN", ".", "-"}


def profil(ad, satirlar):
    satirlar = [r for r in satirlar if any(h.strip() for h in r)]
    if len(satirlar) < 2:
        return [f"### {ad}", "Boş veya tek satırlı."]
    bas, veri = satirlar[0], satirlar[1:]
    n = max(map(len, satirlar))
    c = [f"### {ad}", f"{len(veri)} satır, {n} sütun. İlk satır başlık varsayıldı.", "",
         "| Sütun | Dolu | Farklı değer | Tür ve aralık |", "|---|---|---|---|"]
    for i in range(n):
        b = (bas[i] if i < len(bas) else "").strip() or f"(sütun {i + 1})"
        d = [r[i].strip() for r in veri if i < len(r) and r[i].strip().upper() not in EKSIK]
        s = [v for v in map(sayi, d) if v is not None]
        f = len(set(d))
        # e_posta, OGRENCI_NO ve ogrenciNo gibi yazımlar da yakalansın
        duz = re.sub(r"(?<=[a-zçğıöşü])(?=[A-ZÇĞİÖŞÜ])", " ", b)
        if KISISEL.search(re.sub(r"[_\-.]+", " ", duz)) or KISISEL.search(b) or any("@" in v for v in d):
            t = "**KİŞİSEL OLABİLİR**, içerik gösterilmedi"
        elif len(s) >= 20 and all(v == int(v) for v in s if abs(v) < 1e15) and (
                f == len(d) or max(map(abs, s)) >= 1e8):
            t = "kimlik veya telefon numarası olabilir, içerik gösterilmedi"
        elif d and len(s) >= 0.9 * len(d):
            t = f"sayı, {min(s):g} – {max(s):g}"
        elif d and f <= 12 and len(d) >= 5 * f and max(map(len, d)) <= 40:
            t = "kategori: " + ", ".join(f"{k} ({v})" for k, v in collections.Counter(d).most_common())
        else:
            t = "metin, içerik gösterilmedi" if d else "boş"
        c.append(f"| {b[:80]} | {len(d)}/{len(veri)} | {f} | {t} |".replace("\n", " "))
    return c


def veri_oku(yol):
    if yol.suffix.lower() in (".xlsx", ".xlsm"):
        c = []
        for no, sayfa in enumerate(xlsx_sayfalari(yol), 1):
            harf = sorted({k for r in sayfa for k in r}, key=lambda k: (len(k), k))
            c += profil(f"Sayfa {no}", [[r.get(h, "") for h in harf] for r in sayfa]) + [""]
        return "\n".join(c)
    m = coz(yol)
    ilk = m.split("\n", 1)[0]
    ayrac = max("\t;,", key=ilk.count)
    return "\n".join(profil("Tablo", list(csv.reader(io.StringIO(m), delimiter=ayrac))))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("yollar", nargs="+", type=Path)
    p.add_argument("--cikti", type=Path)
    a = p.parse_args()
    dosyalar, kod, c = [], 0, []
    for y in a.yollar:
        if y.is_dir():
            # Yalnız bu klasör; alt klasörler ve Office geçici dosyaları alınmaz
            dosyalar += sorted(f for f in y.iterdir() if f.is_file() and not f.name.startswith(("~$", ".")))
        else:
            dosyalar.append(y)
    for f in dosyalar:
        e = f.suffix.lower()
        c += ["", f"## {f.name}"]
        try:
            if not f.is_file():
                raise OSError("dosya bulunamadı")
            if e in READ:
                c.append(f"Read aracıyla okuyun: {f.resolve()}")
                continue
            if e == ".docx":
                m = docx(f)
            elif e == ".pptx":
                m = pptx(f)
            elif e in METIN:
                m = coz(f)
            elif e in VERI:
                m = veri_oku(f)
            else:
                c.append("OKUNMADI: " + CEVIR.get(e, f"desteklenmeyen tür ({e or 'uzantısız'})"))
                kod = 1
                continue
            c.append(m if m.strip() else "Metin çıkmadı; dosya boş veya taranmış görüntü olabilir.")
        except (OSError, KeyError, ValueError, ET.ParseError, zipfile.BadZipFile, csv.Error) as h:
            c.append(f"OKUNAMADI: {h}")
            kod = 1
    metin = "\n".join(c).strip() + "\n"
    if a.cikti:
        a.cikti.parent.mkdir(parents=True, exist_ok=True)
        a.cikti.write_text(metin, encoding="utf-8")
        print(f"Yazıldı: {a.cikti} ({len(metin)} karakter, {len(dosyalar)} dosya)")
        for s in metin.splitlines():
            if s.startswith(("OKUNMADI", "OKUNAMADI", "Read aracıyla", "Metin çıkmadı")):
                print("-", s)
    else:
        print(metin)
    return kod


if __name__ == "__main__":
    sys.exit(main())
