"""Kaynakların yasal açık erişimli tam metnini arar (OpenAlex ve Europe PMC). Dışarıya yalnızca DOI gider.
python tam_metin.py kaynaklar.json|kayitlar.json|eleme.csv [--indir tam_metin] [--cikti tam_metin.md]
python tam_metin.py --doi 10.xxx/yyy ...
eleme.csv verilirse yalnızca tam metne geçen (ILERI) kayıtlara bakar. --indir, Europe PMC'deki açık metni .txt olarak kaydeder; PDF indirmez."""
import argparse, csv, json, re, sys
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
from dergi_bul import getir
from saglik_ara import EPMC, duz, indir

SURUM = {"publishedVersion": "yayımlanan sürüm", "acceptedVersion": "kabul edilen sürüm", "submittedVersion": "ön baskı (hakemlik öncesi)"}


def temiz(d):
    return re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", str(d or "").strip(), flags=re.I).lower()


def liste(a):
    if a.doi:
        return [(d, temiz(d)) for d in a.doi]
    if a.girdi.suffix.lower() == ".csv":
        with a.girdi.open(encoding="utf-8-sig", newline="") as f:
            return [(s["no"], temiz(s["doi"])) for s in csv.DictReader(f) if s.get("durum", "ILERI") == "ILERI"]
    v = json.loads(a.girdi.read_text(encoding="utf-8-sig"))
    v = v["kayitlar"] if isinstance(v, dict) else v
    return [(k.get("id") or k.get("no") or "?", temiz(k.get("doi"))) for k in v if k.get("okunan") != "tam"]


def metin(pmcid):
    ham = indir(EPMC + f"{pmcid}/fullTextXML", yok_say=(404,))
    if not ham:
        return None
    kok = ET.fromstring(ham)
    govde = kok.find(".//body")
    if govde is None:
        return None
    s = ["# " + duz(kok.find(".//article-title")), "", "## Abstract", duz(kok.find(".//abstract"))]

    def gez(e, d):
        for x in e:
            if x.tag == "sec":
                s.extend(["", "#" * min(d, 6) + " " + duz(x.find("title"))]); gez(x, d + 1)
            elif x.tag == "table-wrap":
                s.extend(["", duz(x.find("label")) + " " + duz(x.find("caption"))])
                s.extend(" | ".join(duz(h) for h in r) for r in x.iter("tr"))
            elif x.tag != "title" and duz(x):
                s.extend(["", duz(x)])
    gez(govde, 2)
    return "\n".join(s) + "\n"


def bak(oge, klasor):
    kid, doi = oge
    if not doi:
        return kid, doi, "DOI YOK", "", "", ""
    try:
        w = getir("works", filter="doi:" + doi.replace(",", "%2C").replace("|", "%7C"), select="doi,open_access,best_oa_location,ids")["results"]
        d = json.loads(indir(EPMC + "search?" + "query=DOI:%22" + re.sub(r"[^\w./()-]", "", doi) + "%22&format=json&resultType=lite"))
        pmcid = next((x["pmcid"] for x in (d.get("resultList") or {}).get("result", []) if x.get("pmcid") and temiz(x.get("doi")) == doi), "")
        yer = (w[0].get("best_oa_location") or {}) if w else {}
        adres, surum, dosya = yer.get("pdf_url") or yer.get("landing_page_url") or "", SURUM.get(yer.get("version"), "sürüm belirsiz") if yer else "", ""
        if pmcid and klasor and (m := metin(pmcid)):
            klasor.mkdir(parents=True, exist_ok=True)
            dosya = klasor / (re.sub(r"[^\w-]", "_", str(kid)) + ".txt")
            dosya.write_text(f"DOI: {doi}\nKaynak: Europe PMC {pmcid}\n\n{m}", encoding="utf-8")
        if pmcid and not adres:
            adres = f"https://europepmc.org/article/PMC/{pmcid}"
        return kid, doi, "METIN KAYDEDILDI" if dosya else "ACIK" if adres else "BULUNAMADI" if w else "OPENALEX'TE YOK", surum, adres, str(dosya)
    except (RuntimeError, OSError, ValueError, KeyError, ET.ParseError) as e:
        return kid, doi, "ERISIM_HATASI", "", str(e)[:120], ""


def main():
    p = argparse.ArgumentParser()
    p.add_argument("girdi", type=Path, nargs="?"); p.add_argument("--doi", nargs="+")
    p.add_argument("--indir", type=Path); p.add_argument("--cikti", type=Path)
    a = p.parse_args()
    if bool(a.girdi) == bool(a.doi):
        print("HATA: dosya veya --doi verin"); return 2
    try:
        isler = liste(a)
        with ThreadPoolExecutor(3) as h:
            sonuc = list(h.map(lambda o: bak(o, a.indir), isler))
        c = ["# Açık erişimli tam metinler", "", "| Kaynak | DOI | Durum | Sürüm | Adres | Dosya |", "|---|---|---|---|---|---|"]
        c += ["| " + " | ".join(str(x).replace("|", "/") for x in s) + " |" for s in sonuc]
        c += ["", "BULUNAMADI, metnin olmadığını değil yasal açık kopya bulunamadığını gösterir; kütüphane erişimini veya yazarı deneyin."]
        t = "\n".join(c) + "\n"
        if a.cikti:
            a.cikti.write_text(t, encoding="utf-8")
        print(t)
        return 1 if any(s[2] == "ERISIM_HATASI" for s in sonuc) else 0
    except (OSError, ValueError, KeyError) as e:
        print("HATA:", e); return 2


if __name__ == "__main__":
    sys.exit(main())
