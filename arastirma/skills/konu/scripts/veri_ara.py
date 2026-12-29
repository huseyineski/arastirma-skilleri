"""Araştırma sorusuna uygun açık veri seti arar. Dışarıya yalnızca arama terimleri gider; veri dosyası indirmez.
python veri_ara.py ara --anahtar "teacher burnout" ['"job satisfaction" AND teacher' ...] [--ulke Turkey] [--yil 10] [--adet 10] [--cikti kanit/veri.md]
    DataCite (Zenodo, figshare, Mendeley Data, Dataverse, Aperta, OSF... depolarının DOI'li veri setleri),
    CESSDA (Avrupa sosyal bilim veri arşivleri) ve Dünya Bankası mikro veri kataloğu.
    AND, OR, parantez ve "tam ifade" kullanılabilir. İngilizce yaz; Türkçe başlıklı veri için Türkçe terimle ayrıca ara.
    --ulke verinin kapsadığı ülke (İngilizce ad). DataCite'ta yalnızca metinde ülke adı geçiyor mu diye bakılır.
python veri_ara.py ayrinti 10.xxxx/yyyy [...] [--cikti kanit/veri_ayrinti.md]
    DataCite kaydının tamamı: açıklama, lisans, sürüm, bağlı makaleler; bağlantı açılıyor mu.
Çıkış kodu: 0 bütün kaynaklar yanıt verdi, 1 en az biri aranamadı, 2 kullanım hatası."""
import argparse, datetime, html, json, re, sys, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
BU_YIL = datetime.date.today().year
AJAN = {"User-Agent": "dataset-search/1.0"}
ULKE = {"turkey": ["Turkey", "Türkiye", "Turkiye", "Turkish"]}
DB_KOD = {"turkey": "TUR"}
DB_ERISIM = {"direct": "açık, doğrudan indirilir", "public": "ücretsiz hesapla indirilir", "licensed": "başvuru ve onay gerekir",
             "remote": "başka bir sitede, koşulu orada", "data_enclave": "yalnızca güvenli ortamda", "data_na": "VERİYE ERİŞİM YOK"}


def al(url, ham=False):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AJAN), timeout=60) as y:
                b = y.read()
                return b if ham else json.loads(b.decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or i == 2:
                raise RuntimeError(f"HTTP {e.code}")
        except (OSError, ValueError) as e:
            if i == 2:
                raise RuntimeError(str(e)[:120])
        time.sleep(4 * (i + 1))


def duz(s, n=0):
    s = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(html.unescape(str(s or ""))))).strip()
    return s if not n or len(s) <= n else s[:n].rsplit(" ", 1)[0] + "…"


def dc_erisim(a):
    r = " ".join(f"{x.get('rights') or ''} {x.get('rightsUri') or ''} {x.get('rightsIdentifier') or ''}" for x in a.get("rightsList") or []).lower()
    kapali = next((ad for k, ad in (("embargoed", "AMBARGOLU"), ("restricted", "KISITLI, izin istenir"), ("closed", "KAPALI")) if k + "access" in r.replace(" ", "")), "")
    lis = next((x.get("rightsIdentifier") or x.get("rights") or x.get("rightsUri") for x in a.get("rightsList") or []
                if "metadat" not in (x.get("rights") or "").lower() and "eu-repo" not in (x.get("rightsUri") or "") and "access" not in (x.get("rights") or "").lower()), "")
    if kapali:
        return kapali + (f"; lisans {duz(lis, 60)}" if lis else "")
    if lis:
        return f"lisans {duz(lis, 60)}; dosyanın indirilebildiği sayfadan doğrulanmalı"
    return "belirtilmemiş"


def dc_kayit(x):
    a = x["attributes"]
    ac = next((d.get("description") for d in a.get("descriptions") or [] if d.get("description")), "")
    m = next((r["relatedIdentifier"] for r in a.get("relatedIdentifiers") or []
              if r.get("relationType") in ("IsSupplementTo", "IsCitedBy", "IsReferencedBy") and r.get("relatedIdentifierType") == "DOI"), "")
    p = a.get("publisher")
    return {"kaynak": "DataCite", "ad": duz((a.get("titles") or [{}])[0].get("title"), 200), "yer": p.get("name") if isinstance(p, dict) else p or "?",
            "yil": a.get("publicationYear"), "ulke": "", "erisim": dc_erisim(a), "ac": duz(ac, 350), "url": "https://doi.org/" + a["doi"], "doi": a["doi"],
            "makale": m, "kim": "; ".join(c.get("name") or "" for c in (a.get("creators") or [])[:3])}


def datacite(q, s):
    k = re.sub(r"[:\[\]{}^~\\/]", " ", q).strip()
    if not re.search(r"\b(AND|OR|NOT)\b", k):
        k = " AND ".join(re.findall(r'"[^"]+"|\S+', k))
    sorgu = f"(titles.title:({k}) OR descriptions.description:({k}) OR subjects.subject:({k}))"
    if s.ulke:
        ad = ULKE.get(s.ulke.lower(), [s.ulke])
        u = " OR ".join(f'"{x}"' for x in ad)
        sorgu += f" AND (titles.title:({u}) OR descriptions.description:({u}) OR subjects.subject:({u}) OR geoLocations.geoLocationPlace:({u}))"
    if s.yil:
        sorgu += f" AND publicationYear:[{BU_YIL - s.yil} TO {BU_YIL}]"
    d = al("https://api.datacite.org/dois?" + urllib.parse.urlencode({"query": sorgu, "resource-type-id": "dataset", "page[size]": min(100, s.adet * 4), "sort": "relevance"}))
    return d["meta"]["total"], [dc_kayit(x) for x in d["data"]]


def cessda(q, s):
    p = {"q": q, "metadataLanguage": "en", "limit": min(100, s.adet * 2)}
    if s.ulke:
        p["studyAreaCountries"] = s.ulke
    d = al("https://datacatalogue.cessda.eu/api/DataSets/v2/search?" + urllib.parse.urlencode(p))
    l = []
    for x in d.get("Results") or []:
        yil = (x.get("dataCollectionPeriodEnddate") or x.get("dataCollectionPeriodStartdate") or str(x.get("dataCollectionYear") or ""))[:4]
        if s.yil and yil.isdigit() and int(yil) < BU_YIL - s.yil:
            continue
        u = [c.get("country") for c in x.get("studyAreaCountries") or [] if c.get("country")]
        yer = x.get("publisherFilter") or x.get("publisher") or {}
        pid = next((k["pid"] for k in x.get("pidStudies") or [] if k.get("agency") == "DOI" or re.match(r"10\.\d{4}", k.get("pid") or "")), "")
        er = {"Open": "açık (arşivin beyanı)", "Restricted": "KISITLI: kayıt, başvuru veya onay gerekir"}.get(x.get("dataAccess"), "belirtilmemiş")
        ek = duz(" ".join(x.get("dataAccessFreeTexts") or []), 160)
        l.append({"kaynak": "CESSDA", "ad": duz(x.get("titleStudy"), 200), "yer": yer.get("publisher") or "?", "yil": f"veri {yil}" if yil else "?",
                  "ulke": ", ".join(u[:5]) + (f" ve {len(u) - 5} ülke daha" if len(u) > 5 else ""), "erisim": er + (f" ({ek})" if ek else ""),
                  "ac": duz(x.get("abstract"), 350), "url": x.get("studyUrl") or f"https://datacatalogue.cessda.eu/detail/{x['id']}?lang=en", "doi": pid,
                  "makale": "", "kim": "; ".join(c.get("name") or "" for c in (x.get("creators") or [])[:3])})
    return d["ResultsCount"]["available"], l


def dunya(q, s):
    k = re.sub(r"\b(AND|OR|NOT)\b|[()]", " ", q)
    p = {"sk": re.sub(r"\s+", " ", k).strip(), "ps": s.adet}
    if s.ulke:
        p["country"] = DB_KOD.get(s.ulke.lower(), s.ulke)
    if s.yil:
        p["from"], p["to"] = BU_YIL - s.yil, BU_YIL
    d = al("https://microdata.worldbank.org/index.php/api/catalog/search?" + urllib.parse.urlencode(p))["result"]
    return d["found"], [{"kaynak": "Dünya Bankası", "ad": duz(r["title"], 200), "yer": r.get("repo_title") or "Microdata Library",
                         "yil": f"veri {r.get('year_start')}-{r.get('year_end')}", "ulke": r.get("nation") or "",
                         "erisim": DB_ERISIM.get(r.get("form_model"), r.get("form_model") or "belirtilmemiş"),
                         "ac": duz(r.get("abstract"), 350) or (f"{r['varcount']} değişken; aranan sözcük {r['var_found']} değişkende geçiyor" if r.get("var_found") else ""),
                         "url": r["url"], "doi": (r.get("doi") or "").replace("https://doi.org/", ""), "makale": "", "kim": duz(r.get("authoring_entity"), 100)} for r in d.get("rows") or []]


KAYNAK = {"DataCite": datacite, "CESSDA": cessda, "Dünya Bankası": dunya}


def ara(a):
    isler = [(ad, f, q) for ad, f in KAYNAK.items() for q in a.anahtar]

    def calis(i):
        try:
            return (*i, *i[1](i[2], a), "")
        except (RuntimeError, KeyError, TypeError) as e:
            return (*i, 0, [], f"{type(e).__name__}: {e}" if not isinstance(e, RuntimeError) else str(e))
    with ThreadPoolExecutor(3) as h:
        son = list(h.map(calis, isler))
    c = [f"# Açık veri seti araması ({datetime.date.today()})", "",
         f"Ülke: {a.ulke or 'sınırsız'}; yıl: {'son ' + str(a.yil) if a.yil else 'sınırsız'} (DataCite'ta yayım yılı, diğerlerinde veri toplama yılı).", "",
         "| Kaynak | Sorgu | Kayıt |", "|---|---|---|"]
    kod = 0
    for ad, _, q, n, l, h in son:
        c.append(f"| {ad} | `{q.replace('|', ' ')}` | " + (f"**ARANAMADI** ({h})" if h else str(n)) + " |")
        kod |= bool(h)
    c += ["", "Kayıt sayısı sürümleri ve kopyaları içerir. Sıfır sonuç, veri yok demek değildir."
          + (" ARANAMADI yazan kaynakta sonuç bilinmiyor." if kod else ""), ""]
    for ad in KAYNAK:
        gor, l = set(), []
        gruplar = [s[4] for s in son if s[0] == ad]
        for i in range(max(map(len, gruplar), default=0)):          # sorguları sırayla harmanla
            for g in gruplar:
                if i < len(g):
                    k = re.sub(r"\W+", "", g[i]["ad"].lower())
                    if k and k not in gor:
                        gor.add(k); l.append(g[i])
        if not l:
            continue
        c += [f"## {ad}", ""]
        if ad == "Dünya Bankası":
            c += ["Bu katalog soru formlarındaki sözcüklere de bakar; konuyla ilgisi zayıf kayıtlar gelebilir.", ""]
        for x in l[:a.adet]:
            c.append(f"- **{x['ad']}** ({x['yer']}, {x['yil']})" + (f" — {x['kim']}" if x["kim"] else ""))
            c.append(f"  Erişim: {x['erisim']}. " + (f"Ülke: {x['ulke']}. " if x["ulke"] else "") + f"Adres: {x['url']}" + (f" · İlgili yayın DOI: {x['makale']}" if x["makale"] else ""))
            c.append("  " + (x["ac"] or "Açıklama yok."))
        c.append("")
    return c, kod


def ayrinti(a):
    c, kod = ["# Veri seti ayrıntısı", ""], 0
    for d in a.doi:
        d = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:)", "", d.strip(), flags=re.I)
        try:
            x = al("https://api.datacite.org/dois/" + urllib.parse.quote(d, safe="/"))["data"]["attributes"]
        except (RuntimeError, KeyError) as e:
            c += [f"## {d}", f"**OKUNAMADI** ({e}). DOI DataCite'ta kayıtlı olmayabilir; sayfasını tarayıcıda açın.", ""]; kod = 1; continue
        try:
            al(x["url"], ham=True); ac = "açılıyor"
        except RuntimeError as e:
            ac = f"betikle açılamadı ({e}); tarayıcıda denetleyin"
        ilgi = [f"{r['relationType']}: {r['relatedIdentifier']}" for r in x.get("relatedIdentifiers") or [] if r.get("relationType") not in ("IsVersionOf", "HasVersion", "IsPartOf", "HasPart")]
        p = x.get("publisher")
        c += [f"## {duz((x.get('titles') or [{}])[0].get('title'))}", "",
              f"- DOI: {d} · {p.get('name') if isinstance(p, dict) else p}, {x.get('publicationYear')} · sürüm: {x.get('version') or 'belirtilmemiş'}",
              f"- Tür: {(x.get('types') or {}).get('resourceTypeGeneral')}",
              f"- Hazırlayan: {'; '.join(k.get('name') or '' for k in (x.get('creators') or [])[:8])}",
              f"- Erişim: {dc_erisim(x)}", f"- Sayfa: {x.get('url')} ({ac})",
              f"- Biçim ve boyut: {', '.join(map(str, (x.get('formats') or []) + (x.get('sizes') or []))) or 'belirtilmemiş'}",
              f"- Bağlı kayıtlar: {'; '.join(ilgi[:10]) or 'yok'}", "",
              " ".join(duz(k.get("description")) for k in x.get("descriptions") or [])[:3000] or "Açıklama yok.", ""]
    return c, kod


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="is_", required=True)
    b = s.add_parser("ara")
    b.add_argument("--anahtar", nargs="+", required=True), b.add_argument("--ulke", default="")
    b.add_argument("--yil", type=int, default=0), b.add_argument("--adet", type=int, default=10), b.add_argument("--cikti")
    b = s.add_parser("ayrinti")
    b.add_argument("doi", nargs="+"), b.add_argument("--cikti")
    a = a.parse_args()
    if a.is_ == "ara" and (len(a.anahtar) > 5 or not 1 <= a.adet <= 50 or a.yil < 0):
        print("HATA: en çok 5 sorgu; --adet 1-50; --yil 0 veya üstü"); return 2
    if a.is_ == "ara" and a.ulke.strip().lower().replace("i̇", "i") in ("türkiye", "turkiye", "turkey"):
        a.ulke = "Turkey"
    c, kod = (ara if a.is_ == "ara" else ayrinti)(a)
    m = "\n".join(c)
    if a.cikti:
        Path(a.cikti).parent.mkdir(parents=True, exist_ok=True)
        Path(a.cikti).write_text(m + "\n", encoding="utf-8")
        print(f"Yazıldı: {a.cikti}" + ("; bir kaynak aranamadı, dosyaya bakın" if kod else ""))
    else:
        print(m)
    return kod


if __name__ == "__main__":
    sys.exit(main())
