"""PubMed ve Europe PMC araması; derleme.py ve tara.py kullanır. Dışarıya yalnızca arama terimleri gider.
pubmed(sorgu, y1, y2, en_cok) ve europepmc(sorgu, y1, y2, en_cok, onbaski) -> (toplam, kayıtlar, uyarılar)"""
import json, os, re, time
import urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

NCBI = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/"


def indir(url, veri=None, yok_say=()):
    for deneme in range(3):
        try:
            istek = urllib.request.Request(url, data=urllib.parse.urlencode(veri).encode() if veri else None, headers={"User-Agent": "literature-search/1.0"})
            with urllib.request.urlopen(istek, timeout=60) as y:
                return y.read()
        except urllib.error.HTTPError as e:
            if e.code in yok_say:
                return None
            if e.code not in (429, 500, 502, 503, 504) or deneme == 2:
                raise RuntimeError(f"{url.split('/')[2]} HTTP {e.code}")
        except OSError as e:
            if deneme == 2:
                raise RuntimeError(f"{url.split('/')[2]} erişim hatası: {e}")
        time.sleep(3 * (deneme + 1))


def duz(e):
    return " ".join("".join(e.itertext()).split()) if e is not None else ""


def pubmed(sorgu, y1, y2, en_cok=200):
    ek = {"api_key": os.environ["NCBI_API_KEY"]} if os.environ.get("NCBI_API_KEY") else {}
    d = json.loads(indir(NCBI + "esearch.fcgi", {"db": "pubmed", "retmode": "json", "sort": "relevance", "retmax": min(en_cok, 10000),
                         "term": f"({sorgu}) AND {y1}:{y2}[dp]", **ek}))
    s = d.get("esearchresult") or {}
    if "count" not in s or s.get("ERROR"):
        raise RuntimeError(f"PubMed sorguyu işleyemedi: {s.get('ERROR') or d}")
    # PubMed bulamadığı ifadeyi sessizce yok sayar; sonuç sorulandan farklı olabilir
    uyari = [f"PubMed {ad}: {', '.join(v)}" for b in ("errorlist", "warninglist") for ad, v in (s.get(b) or {}).items() if v]
    uyari.append("PubMed'in yorumladığı sorgu: " + s.get("querytranslation", "?"))
    cikan, kimlikler = [], s["idlist"]
    for i in range(0, len(kimlikler), 200):
        time.sleep(0.4)
        kok = ET.fromstring(indir(NCBI + "efetch.fcgi", {"db": "pubmed", "retmode": "xml", "id": ",".join(kimlikler[i:i + 200]), **ek}))
        for m in kok:
            kitap = m.tag == "PubmedBookArticle"
            a = m.find("BookDocument" if kitap else "MedlineCitation/Article")
            if a is None:
                continue
            doi = next((duz(x) for x in m.findall("PubmedData/ArticleIdList/ArticleId") + m.findall("BookDocument/ArticleIdList/ArticleId") if x.get("IdType") == "doi"), "")
            tarih = a.find("Journal/JournalIssue/PubDate")
            yil = re.search(r"(?:19|20)\d\d", duz(tarih) + " " + duz(a.find("ArticleDate/Year")) + " " + duz(a.find("Book/PubDate")))
            ozet = " ".join((f"{x.get('Label')}: " if x.get("Label") else "") + duz(x) for x in a.findall("Abstract/AbstractText"))
            cikan.append({"baslik": duz(a.find("ArticleTitle")) or duz(a.find("VernacularTitle")), "ozet": ozet, "yil": yil.group() if yil else "", "doi": doi,
                          "pmid": duz(m.find("BookDocument/PMID" if kitap else "MedlineCitation/PMID")), "dergi": duz(a.find("Journal/Title")) or duz(a.find("Book/BookTitle")),
                          "yazar": "; ".join(f"{duz(x.find('LastName'))} {duz(x.find('Initials'))}".strip() or duz(x.find("CollectiveName")) for x in a.findall("AuthorList/Author")[:3]),
                          "tur": "; ".join(duz(x) for x in a.findall("PublicationTypeList/PublicationType"))})
    if len(cikan) < len(kimlikler):
        uyari.append(f"PubMed {len(kimlikler)} kimlik verdi, {len(cikan)} kayıt okunabildi")
    return int(s["count"]), cikan, uyari


def europepmc(sorgu, y1, y2, en_cok=200, onbaski=False):
    # Alansız sorgu tam metinde de arar ve çok gürültülü olur; alan yazılmadıysa başlık ve özete indir
    s = sorgu if re.search(r"\b[A-Z_]{2,}:", sorgu) else f"TITLE_ABS:({sorgu})"
    s = f"({s}) AND PUB_YEAR:[{y1} TO {y2}]" + (" AND SRC:PPR" if onbaski else "")
    cikan, imlec, toplam = [], "*", 0
    while len(cikan) < en_cok:
        d = json.loads(indir(EPMC + "search?" + urllib.parse.urlencode({"query": s, "format": "json", "resultType": "core",
                             "pageSize": min(100, en_cok - len(cikan)), "cursorMark": imlec})))
        if "resultList" not in d:  # Hata HTTP 200 ile gelir
            raise RuntimeError(f"Europe PMC sorguyu işleyemedi: {d.get('errMsg') or d}")
        toplam = d["hitCount"]
        for w in d["resultList"]["result"]:
            cikan.append({"baslik": re.sub(r"<[^>]+>", "", w.get("title") or ""), "ozet": " ".join(re.sub(r"<[^>]+>", " ", w.get("abstractText") or "").split()),
                          "yil": w.get("pubYear", ""), "doi": w.get("doi", ""), "pmid": w.get("pmid", ""),
                          "dergi": ((w.get("journalInfo") or {}).get("journal") or {}).get("title") or (w.get("bookOrReportDetails") or {}).get("publisher") or "",
                          "yazar": "; ".join((w.get("authorString") or "").rstrip(".").split(", ")[:3]),
                          "tur": "ön baskı" if w.get("source") == "PPR" else "; ".join((w.get("pubTypeList") or {}).get("pubType") or [])})
        yeni = d.get("nextCursorMark")
        if not d["resultList"]["result"] or not yeni or yeni == imlec:
            break
        imlec = yeni
    return toplam, cikan, ["Europe PMC'ye giden sorgu: " + s]
