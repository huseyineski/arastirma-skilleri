"""Gönderim dosyalarını birbirine göre denetler. Ağa çıkmaz, dosyaları değiştirmez. .docx, .md, .txt, .pdf okur (PDF için pdftotext veya pypdf).
python paket_denetle.py --makale makale.docx [--mektup kapak.docx] [--baslik-sayfasi baslik.docx] [--kor makale_kor.docx ek1.docx]
    [--yazar "Ayşe Yılmaz" "Ali Kaya"] [--kurum "Sakarya Üniversitesi"] [--ozet-sinir 250] [--metin-sinir 8000] [--cikti paket.md]
Bakılanlar: Özet ve mektuptaki sayıların ana metinde geçmesi; "Tablo 2" diyen cümledeki ondalık sayıların Tablo 2'de geçmesi; anılmayan veya
olmayan tablo ve şekil; kör dosyada (--kor) yazar adı, kurum, e-posta, ORCID, dosya özellikleri, yorum ve izlenen değişiklik; sözcük sınırı; doldurulmamış yer.
Çıkış kodu: 0 bulgu yok, 1 bulgu var, 2 hata."""
import argparse, re, shutil, subprocess, sys, unicodedata, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
TABLO = "\x01"  # tablo satırı işareti


def sade(s):
    s = unicodedata.normalize("NFKD", s.replace("ı", "i").replace("İ", "I")).lower()
    return "".join(c for c in s if not unicodedata.combining(c))


def par_metni(p):
    c = []
    for e in p.iter():
        if e.tag == W + "t":
            c.append(e.text or "")
        elif e.tag in (W + "tab", W + "br"):
            c.append(" ")
    return "".join(c)


def docx(yol):
    """(gövde satırları, ek parçalar {ad: metin}, özellikler {ad: değer})"""
    with zipfile.ZipFile(yol) as z:
        ad = z.namelist(); govde, ek, oz = [], {}, {}
        for n in ad:
            if not re.fullmatch(r"(word/[^/]+|docProps/[^/]+)\.xml", n):
                continue
            ham = z.read(n)
            if b"<!DOCTYPE" in ham[:2000]:
                raise ValueError(f"{yol.name}: beklenmeyen XML ({n})")
            k = ET.fromstring(ham)
            if n == "word/document.xml":
                def gez(e):
                    for c in e:
                        if c.tag == W + "p":
                            s = c.find(f"{W}pPr/{W}pStyle")
                            b = s is not None and re.match(r"(heading|balk|başlık|title)", s.get(W + "val", ""), re.I)
                            govde.append(("# " if b else "") + par_metni(c))
                        elif c.tag == W + "tbl":
                            for r in c.iter(W + "tr"):
                                govde.append(TABLO + " | ".join(" ".join(par_metni(p) for p in h.iter(W + "p")) for h in r.findall(W + "tc")))
                            govde.append("")
                        elif c.tag in (W + "body", W + "sdt", W + "sdtContent"):
                            gez(c)
                gez(k)
            elif re.search(r"word/(header|footer|footnotes|endnotes|comments)", n):
                t = " ".join(par_metni(p) for p in k.iter(W + "p")).strip()
                if t:
                    ek[n[5:-4]] = t
            elif n.startswith("docProps/") and n != "docProps/thumbnail.xml":
                for e in k.iter():
                    if (e.text or "").strip() and e.tag.split("}")[-1] in ("creator", "lastModifiedBy", "Company", "Manager", "title", "subject", "keywords", "description", "lpwstr"):
                        oz[e.tag.split("}")[-1]] = e.text.strip()
            for e in k.iter():
                a = e.get(W + "author")
                if a:
                    oz.setdefault("yorum/değişiklik yazarı", set()).add(a)
        for n in ad:
            if n.startswith("word/media/"):
                ek.setdefault("resimler", ""); ek["resimler"] += " " + n[11:]
    return govde, ek, {k: ", ".join(sorted(v)) if isinstance(v, set) else v for k, v in oz.items()}


def oku(yol):
    u = yol.suffix.lower()
    if u == ".docx":
        return docx(yol)
    if u == ".pdf":
        oz, m = {}, None
        try:
            import pypdf
            r = pypdf.PdfReader(yol)
            oz = {k.strip("/"): str(v) for k, v in (r.metadata or {}).items() if k in ("/Author", "/Title", "/Subject", "/Keywords", "/Company") and v}
            m = "\n".join(p.extract_text() or "" for p in r.pages)
        except ImportError:
            oz = {"UYARI": "pypdf yok, PDF özellikleri okunamadı"}
        if shutil.which("pdftotext"):
            m = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(yol), "-"], capture_output=True).stdout.decode("utf-8", "replace")
        if not (m or "").strip():
            raise ValueError(f"{yol.name}: PDF'den metin çıkmadı")
        return m.splitlines(), {}, oz
    if u in (".md", ".txt"):
        return [TABLO + s.strip().strip("|") if s.lstrip().startswith("|") else s for s in yol.read_text(encoding="utf-8-sig").splitlines()], {}, {}
    raise ValueError(f"{yol.name}: bu tür okunmuyor (docx, pdf, md, txt)")


BOLUM = {"ozet": r"(öz|özet|abstract|summary|extended abstract|genişletilmiş özet)", "kaynakca": r"(kaynakça|kaynaklar|references|bibliography)",
         "giris": r"(giriş|introduction)", "ek": r"(ekler?|appendix|appendices|supplementary.*)"}


def bol(satirlar):
    b, simdi = {"on": [], "ozet": [], "govde": [], "kaynakca": [], "ek": []}, "on"
    for s in satirlar:
        t = re.sub(r"^[#\s*_\d.]+|[*_:\s]+$", "", s)
        tur = next((k for k, d in BOLUM.items() if not s.startswith(TABLO) and re.fullmatch(d, t.replace("İ", "i").replace("I", "ı") if "ı" in t else t, re.I)), None)
        if tur:
            simdi = "govde" if tur == "giris" else tur; continue
        # Özet başlıkla aynı satırda: "Özet: ..."
        m = re.match(r"[#*_\s]*(öz|özet|abstract)[*_]*\s*[:.—-][*_]*\s*(.{40,})", s, re.I)
        if m and simdi in ("on", "ozet"):
            simdi = "ozet"; b[simdi].append(m[2]); continue
        if s.startswith("#") and simdi in ("ozet", "kaynakca"):
            simdi = "govde"
        if simdi == "ozet" and re.match(r"[*_\s]*(anahtar (kelime|sözcük)|key ?words)", s, re.I):
            continue
        b[simdi].append(s)
    return b


def sayilar(t):
    """{gösterim: değer}; 10 ve altındaki tam sayılar, yıllar ve atıf içi yıllar hariç"""
    t = re.sub(r"\[@[^\]]*\]|https?://\S+|10\.\d{4,9}/\S+|\S+@\S+|\d{4}-\d{4}-\d{4}-\d{3}[\dX]|\b\d{1,2}[./]\d{1,2}[./]\d{4}\b", " ", t)
    t = re.sub(r"\b(Tablo|Şekil|Table|Figure|Fig\.|Ek|H)\s*\d+", " ", t)
    s = {}
    for m in re.finditer(r"(?<![\w.,])-?(?:\d{1,3}(?:[.,]\d{3})+(?![\d,.]\d)|\d*[.,]\d+|\d+)(?![\w]|[.,]\d)", t):
        g = m[0].lstrip("-")
        if g.isdigit() and (int(g) <= 10 or 1900 <= int(g) <= 2100):
            continue
        d = {float(g.replace(",", "."))} if re.search(r"[.,]", g) and len(re.findall("[.,]", g)) == 1 else set()
        if g.isdigit() or re.fullmatch(r"[1-9]\d{0,2}([.,]\d{3})+", g):
            d.add(float(re.sub(r"[.,]", "", g)))
        s[g] = (d, len(re.split("[.,]", g)[1]) if len(re.findall("[.,]", g)) == 1 else 0)
    return s


def yok(a, b):
    """a'daki sayılardan b'de olmayanlar; b'deki daha ayrıntılı sayı yuvarlanınca eşitse var sayılır"""
    deger = [(x, o) for d, o in b.values() for x in d]
    return [g for g, (d, o) in a.items() if not any(abs(x - y) <= (.5 * 10 ** -o if oy > o else 0) + 1e-9 for x in d for y, oy in deger)]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--makale", type=Path, required=True); p.add_argument("--mektup", type=Path); p.add_argument("--baslik-sayfasi", type=Path)
    p.add_argument("--kor", type=Path, nargs="+", default=[]); p.add_argument("--yazar", nargs="+", default=[]); p.add_argument("--kurum", nargs="+", default=[])
    p.add_argument("--ozet-sinir", type=int); p.add_argument("--metin-sinir", type=int); p.add_argument("--cikti", type=Path)
    a = p.parse_args(); bulgu, not_, elle = [], [], []
    try:
        sat, ek, _ = oku(a.makale); b = bol(sat)
        govde = b["govde"] or b["on"]
        if not b["govde"]:
            not_.append("Giriş başlığı bulunamadı; bölümler ayrılamadı, sözcük sayısı ve özet karşılaştırması yaklaşık.")
        g = "\n".join(govde).replace(TABLO, " ") + "\n" + ek.get("footnotes", "") + "\n" + "\n".join(b["ek"]).replace(TABLO, " ")
        duz = [s for s in govde if not s.startswith(TABLO)]
        # 1. Özet ve mektup
        kisim = [("Özet", "\n".join(b["ozet"]))] + [(ad, "\n".join(s for s in oku(y)[0])) for ad, y in (("Kapak mektubu", a.mektup), ("Başlık sayfası", a.baslik_sayfasi)) if y]
        for ad, t in kisim:
            if not t.strip():
                not_.append(f"{ad} bulunamadı, denetlenmedi."); continue
            e = yok(sayilar(t.replace(TABLO, " ")), sayilar(g))
            if ad == "Başlık sayfası":
                if e:
                    elle.append(f"{ad}: ana metinde olmayan sayılar (telefon, sözcük sayısı olabilir): {', '.join(e[:15])}")
            else:
                bulgu += [f"**{ad}**: {x} ana metinde geçmiyor" for x in e]
        # 2. Tablolar
        tablo, i = {}, 0
        BAS = re.compile(r"^[#*_\s]*(Tablo|Table)\s*(\d+)\b", re.I)
        pdf = a.makale.suffix.lower() == ".pdf"
        if pdf:
            not_.append("PDF'te tablo sınırları okunamaz: tablo ve şekil denetimi YAPILMADI, Word dosyasını verin.")
        while i < len(sat):
            if sat[i].startswith(TABLO):
                j = i
                while j < len(sat) and sat[j].startswith(TABLO):
                    j += 1
                yakin = [m[2] for s in sat[max(0, i - 4):i] if (m := BAS.match(s))] or [m[2] for s in sat[j:j + 3] if (m := BAS.match(s))]
                if yakin:
                    tablo[yakin[-1]] = "\n".join(sat[i:j]).replace(TABLO, " ")
                else:
                    not_.append(f"Başlığı bulunamayan bir tablo var (ilk satırı: {sat[i][1:80]!r}).")
                i = j
            else:
                i += 1
        metin = " ".join(re.sub(r"\s+", " ", s) for s in duz if not BAS.match(s) and not re.match(r"[#*_\s]*(Şekil|Figure)\s*\d+[.:*_ ]", s))
        for c in re.split(r"(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ])", metin):
            t = set(re.findall(r"\b(?:Tablo|Table)\s*(\d+)", c)) & set(tablo)
            ond = {k: v for k, v in sayilar(c).items() if re.search(r"[.,]", k)}
            if t and ond:
                e = yok(ond, sayilar("\n".join(tablo[x] for x in t)))
                bulgu += [f"**Tablo {'/'.join(sorted(t))}** anılan cümledeki {x} tabloda yok: {c[:140]}" for x in e]
        for tur, d in (("Tablo", "Tablo|Table"), ("Şekil", "Şekil|Figure|Fig\\.")) if not pdf else ():
            anilan = set(re.findall(rf"\b(?:{d})\s*(\d+)", metin))
            var = {m[1] for s in sat if not s.startswith(TABLO) and (m := re.match(rf"[#*_\s!\[]*(?:{d})\s*(\d+)[.:*_ ]", s)) and len(s) < 300}
            bulgu += [f"{tur} {x} metinde anılıyor ama başlığı yok" for x in sorted(anilan - var, key=int)] + [f"{tur} {x} metinde anılmıyor" for x in sorted(var - anilan, key=int)]
        # 3. Doldurulmamış yer
        for y in [a.makale, a.mektup, a.baslik_sayfasi, *a.kor]:
            if y:
                s_, e_, o_ = oku(y); hepsi = "\n".join(s_) + "\n" + "\n".join(e_.values())
                bulgu += [f"{y.name}: doldurulmamış yer {x[:80]}" for x in dict.fromkeys(re.findall(r"\[(?:EKSİK|DOLDURULACAK|TODO|XX)[^\]]*\]|\bX{3,}\b|\?{3,}|Error! Reference source not found|Hata! Başvuru kaynağı bulunamadı", hepsi))]
                if "comments" in e_:
                    bulgu.append(f"{y.name}: Word yorumu kalmış")
                if "yorum/değişiklik yazarı" in o_ and "comments" not in e_:
                    bulgu.append(f"{y.name}: kabul edilmemiş izlenen değişiklik var")
        # 4. Kör dosyalar
        if a.kor and not a.yazar:
            raise ValueError("--kor ile birlikte --yazar gerekli")
        for y in a.kor:
            s_, e_, o_ = oku(y); kb = bol(s_)
            yerler = {"metin": "\n".join(s for k in ("on", "ozet", "govde", "ek") for s in kb[k]), "kaynakça": "\n".join(kb["kaynakca"]), **e_, **{f"dosya özelliği {k}": v for k, v in o_.items()}, "dosya adı": y.stem.replace("_", " ").replace("-", " ")}
            for ad in a.yazar:
                par = sade(ad).split(); soy, tam = par[-1], " ".join(par)
                for yer, t in yerler.items():
                    st = re.sub(r"\s+", " ", sade(t))
                    if re.search(rf"\b{re.escape(tam)}\b", st) or re.search(rf"\b{re.escape(soy)},? {re.escape(par[0][0])}\b", st) or (yer.startswith("dosya") and re.search(rf"\b{re.escape(soy)}\b", st)):
                        (elle if yer == "kaynakça" else bulgu).append(f"{y.name}: **{ad}** {yer} içinde" + (" (öz atıf; dergi kuralına göre gizlenir veya üçüncü kişi ağzıyla anılır)" if yer == "kaynakça" else ""))
                    elif yer != "kaynakça" and re.search(rf"\b{re.escape(soy)}\b", st):
                        elle.append(f"{y.name}: '{par[-1]}' soyadı {yer} içinde geçiyor (atıf olabilir)")
            for k in a.kurum:
                bulgu += [f"{y.name}: kurum **{k}** {yer} içinde" for yer, t in yerler.items() if yer != "kaynakça" and sade(k) in sade(t)]
            for yer, t in yerler.items():
                if yer != "kaynakça":
                    bulgu += [f"{y.name}: {x} ({yer})" for x in dict.fromkeys(re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+|\b\d{4}-\d{4}-\d{4}-\d{3}[\dX]\b", t))]
            for k in ("creator", "lastModifiedBy", "Author", "Company", "Manager", "yorum/değişiklik yazarı"):
                if o_.get(k) and not any(sade(x).split()[-1] in sade(o_[k]) for x in a.yazar):
                    elle.append(f"{y.name}: dosya özelliği {k} = {o_[k]!r}; kimliği açık ediyorsa silin")
            for m in re.finditer(r"[^.\n]*(önceki (?:çalışma|araştırma)(?:mız|larımız|m)|daha önce(?:ki)? yayım\w*dığımız|our (?:previous|earlier|prior) (?:work|study|studies|paper)|we previously (?:showed|reported|found)|teşekkür ederi[zm]|we (?:thank|are grateful)|proje(?:si)? (?:no|numaras)|grant (?:no|number)|etik kurul\w*[^.\n]{0,80}\d)[^.\n]*", yerler["metin"], re.I):
                elle.append(f"{y.name}: kimliği açık edebilecek cümle: {m[0].strip()[:170]}")
            if "resimler" in e_:
                elle.append(f"{y.name}: {len(e_['resimler'].split())} resim var, içlerindeki yazı ve logo okunmadı; gözle bakın")
        # 5. Sözcük sayısı
        say = lambda l: len(re.findall(r"[^\W_]+(?:[-'’.,][^\W_]+)*", re.sub(r"\[@[^\]]*\]", " ", "\n".join(l))))
        no, nm = say(b["ozet"]), say([s for s in duz])
        not_.append(f"Sözcük: özet bölümü {no}, ana metin {nm} (tablo, kaynakça ve ekler hariç; dergi bunları sayıyorsa farklı çıkar).")
        if a.ozet_sinir and no > a.ozet_sinir:
            bulgu.append(f"Özet {no} sözcük, sınır {a.ozet_sinir}" + (" (iki dilli özet birlikte sayılmış olabilir)" if sum(bool(re.match(r"[#*_\s]*(öz|özet|abstract)\b", s, re.I)) for s in sat) > 1 else ""))
        if a.metin_sinir and nm > a.metin_sinir:
            bulgu.append(f"Ana metin {nm} sözcük, sınır {a.metin_sinir}")
    except (OSError, ValueError, zipfile.BadZipFile, ET.ParseError) as e:
        print("HATA:", e); return 2
    bulgu, elle = list(dict.fromkeys(bulgu)), list(dict.fromkeys(elle))
    c = ["# Gönderim paketi denetimi", "", f"Tablo: {len(tablo)} okundu. Kör dosya: {len(a.kor)}.", *not_, "", f"## Düzeltilecek ({len(bulgu)})", *(f"- {x}" for x in bulgu), "", f"## Gözle bakılacak ({len(elle)})", *(f"- {x}" for x in elle), "",
         "Sayının geçmesi doğru yerde kullanıldığını göstermez; bunun için `metin_denetle.py iz`."]
    m = "\n".join(c) + "\n"
    if a.cikti:
        a.cikti.write_text(m, encoding="utf-8")
    print(m); return 1 if bulgu else 0


if __name__ == "__main__":
    sys.exit(main())
