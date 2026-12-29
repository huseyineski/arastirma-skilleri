"""Doğrulanmış kaynakları Zotero, Mendeley veya LaTeX için RIS ya da BibTeX dosyasına yazar.
python kaynak_aktar.py kaynaklar.json --cikti kaynaklar.ris|kaynaklar.bib
Yalnızca dogrulama.json içinde DOGRULANDI veya ELLE_ONAYLI olanlar aktarılır. Cilt, sayı ve sayfa Crossref'ten gelir; dışarıya yalnızca DOI gider."""
import argparse, html, json, re, sys, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
from kaynak_dogrula import getir, ilk, karsilastir

TUR = {"journal-article": ("JOUR", "article"), "proceedings-article": ("CPAPER", "inproceedings"), "book": ("BOOK", "book"), "monograph": ("BOOK", "book"),
       "edited-book": ("BOOK", "book"), "book-chapter": ("CHAP", "incollection"), "posted-content": ("UNPB", "misc"), "dissertation": ("THES", "phdthesis"), "report": ("RPRT", "techreport")}


def duz(s):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", str(s or ""))).split())


def al(k):
    doi = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", str(k.get("doi") or "").strip(), flags=re.I)
    m = {}
    if doi:
        q = urllib.parse.quote(doi, safe="/")
        y = getir("https://api.crossref.org/works/" + q)
        m = y["message"] if y else getir("https://doi.org/" + q, "application/vnd.citationstyles.csl+json") or {}
        if not m or karsilastir(k, m):
            raise ValueError("kayıt DOI ile uyuşmuyor; kaynak_dogrula.py'yi yeniden çalıştırın")
    kisi = lambda ad: [(duz(x.get("family") or x.get("name") or x.get("literal")), duz(x.get("given"))) for x in m.get(ad) or []]
    elle = [(y.rpartition(" ")[0] or y, y.rpartition(" ")[2] if " " in y else "") for y in k.get("yazarlar") or []]
    return {"id": str(k["id"]), "tur": m.get("type") or ("journal-article" if k.get("dergi") else "book"), "baslik": duz(ilk(m.get("title"))) or k.get("baslik", ""),
            "alt": duz(ilk(m.get("subtitle"))), "yazar": [y for y in kisi("author") if y[0]] or elle, "editor": [y for y in kisi("editor") if y[0]],
            "yil": str(k.get("yil") or ""), "dergi": duz(ilk(m.get("container-title"))) or k.get("dergi", ""), "cilt": m.get("volume", ""), "sayi": m.get("issue", ""),
            "sayfa": m.get("page") or m.get("article-number") or "", "yayinci": duz(m.get("publisher")), "issn": ilk(m.get("ISSN")), "doi": doi, "url": k.get("url", "")}


def tam_baslik(r):
    return r["baslik"] + (": " + r["alt"] if r["alt"] and r["alt"].lower() not in r["baslik"].lower() else "")


def ris(r):
    bas, _, son = str(r["sayfa"]).partition("-")
    s = [("TY", TUR.get(r["tur"], ("GEN",))[0])] + [("AU", ", ".join(x for x in y if x)) for y in r["yazar"]] + [("ED", ", ".join(x for x in y if x)) for y in r["editor"]]
    s += [("TI", tam_baslik(r)), ("PY", r["yil"]), ("T2", r["dergi"]), ("VL", r["cilt"]), ("IS", r["sayi"]), ("SP", bas), ("EP", son.lstrip("-")), ("PB", r["yayinci"]),
          ("SN", r["issn"]), ("DO", r["doi"]), ("UR", r["url"]), ("N1", "id: " + r["id"])]
    return "\r\n".join(f"{a}  - {v}" for a, v in s if v) + "\r\nER  - \r\n"


def bib(r):
    k = lambda v: re.sub(r"([&%$#_])", r"\\\1", re.sub(r"[{}\\]", "", str(v)))
    tur = TUR.get(r["tur"], ("", "misc"))[1]
    kap = {"article": "journal", "inproceedings": "booktitle", "incollection": "booktitle"}.get(tur, "howpublished")
    yy = {"phdthesis": "school", "techreport": "institution"}.get(tur, "publisher")
    # Kurum adları bölünmesin diye çift ayraç
    kisi = lambda l: " and ".join(f"{k(a)}, {k(b)}" if b else "{" + k(a) + "}" for a, b in l)
    s = [("title", "{" + k(tam_baslik(r)) + "}"), ("author", kisi(r["yazar"])), ("editor", kisi(r["editor"])), ("year", r["yil"]), (kap, k(r["dergi"])), ("volume", k(r["cilt"])),
         ("number", k(r["sayi"])), ("pages", k(re.sub(r"-+", "--", str(r["sayfa"])))), (yy, k(r["yayinci"])), ("issn", r["issn"]), ("doi", r["doi"]), ("url", r["url"])]
    return f"@{tur}{{{re.sub(r'[^\w:-]', '', r['id'])},\n" + ",\n".join(f"  {a} = {{{v}}}" for a, v in s if v) + "\n}\n"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("kaynaklar", type=Path); p.add_argument("--cikti", type=Path, required=True)
    a = p.parse_args()
    yaz = {".ris": ris, ".bib": bib}.get(a.cikti.suffix.lower())
    if not yaz:
        print("HATA: çıktı .ris veya .bib olmalı"); return 2
    try:
        liste = json.loads(a.kaynaklar.read_text(encoding="utf-8-sig"))
        durum = json.loads(a.kaynaklar.with_name("dogrulama.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("HATA: önce kaynak_dogrula.py çalıştırılmalı:", e); return 2
    uygun = [k for k in liste if (durum.get(str(k["id"])) or {}).get("durum") in ("DOGRULANDI", "ELLE_ONAYLI")]
    atlanan = [f"{k['id']}: {(durum.get(str(k['id'])) or {}).get('durum', 'denetlenmemiş')}" for k in liste if k not in uygun]

    def dene(k):
        try:
            return al(k), None
        except (OSError, ValueError, KeyError, TypeError) as e:
            return None, f"{k['id']}: {e}"
    with ThreadPoolExecutor(3) as h:
        sonuc = list(h.map(dene, uygun))
    kayitlar = [r for r, _ in sonuc if r]
    atlanan += [h for _, h in sonuc if h]
    a.cikti.write_text(("" if yaz is ris else "\n").join(yaz(r) for r in kayitlar), encoding="utf-8", newline="")
    print(f"{len(kayitlar)} kaynak yazıldı: {a.cikti}")
    for x in atlanan:
        print("AKTARILMADI", x)
    for r in kayitlar:
        eksik = [ad for ad, v in (("cilt", r["cilt"]), ("sayfa/makale no", r["sayfa"]), ("yazar", r["yazar"])) if not v]
        if eksik and r["tur"] == "journal-article":
            print(f"BİLGİ {r['id']}: Crossref'te eksik: {', '.join(eksik)}")
    return 1 if atlanan else 0


if __name__ == "__main__":
    sys.exit(main())
