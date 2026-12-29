"""Bir araştırmacının yayınlarına yapılan atıfları döker, öz atıfları ayırır (OpenAlex; istenirse Semantic Scholar).
python atif.py --orcid 0000-0000-0000-0000 --klasor atif [--atif-yili 2026] [--yayin-sonrasi 2019] [--baglam]
python atif.py --doi 10.x/y 10.z/t --ad "Ad Soyad" --klasor atif
  --atif-yili      yalnızca o yıl yayımlanan atıflar (teşvik için)
  --yayin-sonrasi  yalnızca bu yıldan sonra (bu yıl dahil) çıkan kendi yayınlarınız
  --haric          size ait olmayan yayınların OpenAlex kimliği (W...) veya DOI'si
  --baglam         atıf cümlelerini de getirir (Semantic Scholar; yayınların DOI'si gider)
Çıktı: atiflar.csv, atif_ozeti.md. Dışarıya ORCID, DOI ve OpenAlex kimlikleri gider."""
import argparse, collections, csv, datetime, json, re, sys, time, unicodedata
import urllib.error, urllib.parse, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "makale" / "scripts"))
sys.dont_write_bytecode = True
try:
    from dergi_bul import getir
except ImportError:
    sys.exit("HATA: makale skill'i bulunamadı")

ALAN = "id,doi,title,publication_year,type,authorships,primary_location,cited_by_count"
AMAC = {"background": "arka plan", "methodology": "yöntem", "result": "sonuç karşılaştırma"}
temiz_doi = lambda d: re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", (d or "").strip(), flags=re.I).lower()


def kisa(t):
    """Soyadı ve ilk adın baş harfi: 'E. M. Skaalvik' ile 'Einar Skaalvik' eşleşsin"""
    s = re.findall(r"[a-z]+", unicodedata.normalize("NFKD", (t or "").replace("ı", "i").replace("İ", "I").casefold()).replace("\u0307", "").encode("ascii", "ignore").decode())
    return (s[-1], s[0][0]) if len(s) > 1 else None


def hepsi(suzgec):
    """Bütün sayfaları alır; anahtarsız kullanımda imleç yerine sayfa numarası, en çok 10.000 kayıt"""
    c, no = [], 1
    while True:
        d = getir("works", filter=suzgec, per_page=100, page=no, sort="publication_date:desc", select=ALAN)
        c += d["results"]
        if not d["results"] or len(c) >= d["meta"]["count"] or no >= 100:
            return list({w["id"]: w for w in c}.values()), d["meta"]["count"]
        no += 1


def yazarlar(w):
    return [(x["author"].get("id"), x["author"].get("display_name") or "", (x["author"].get("orcid") or "")[-19:]) for x in w.get("authorships") or [] if x.get("author")]


def dergi(w):
    s = (w.get("primary_location") or {}).get("source") or {}
    return s.get("display_name") or "", s.get("issn_l") or ""


def baglamlar(doi):
    c, bas = {}, 0
    while bas is not None and bas < 9000:
        u = f"https://api.semanticscholar.org/graph/v1/paper/DOI:{urllib.parse.quote(doi)}/citations?fields=contexts,intents,externalIds&limit=500&offset={bas}"
        for deneme in range(5):
            try:
                with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "citation-report/1.0"}), timeout=60) as y:
                    d = json.loads(y.read())
                break
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    return None
                if e.code not in (429, 500, 502, 503, 504) or deneme == 4:
                    raise RuntimeError(f"Semantic Scholar HTTP {e.code}")
            except OSError as e:
                if deneme == 4:
                    raise RuntimeError(f"Semantic Scholar: {e}")
            time.sleep(4 * (deneme + 1))
        for x in d.get("data") or []:
            k = ((x.get("citingPaper") or {}).get("externalIds") or {}).get("DOI")
            if k:
                c[k.lower()] = (x.get("contexts") or [], x.get("intents") or [])
        bas = d.get("next")
        time.sleep(1.1)
    return c


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--orcid"); p.add_argument("--doi", nargs="+", default=[]); p.add_argument("--ad")
    p.add_argument("--klasor", type=Path, required=True)
    p.add_argument("--atif-yili", type=int); p.add_argument("--yayin-sonrasi", type=int)
    p.add_argument("--haric", nargs="+", default=[]); p.add_argument("--baglam", action="store_true")
    a = p.parse_args()
    if not a.orcid and not (a.doi and a.ad):
        p.error("--orcid ya da --doi ile birlikte --ad gerekli")
    orcid = (re.search(r"\d{4}-\d{4}-\d{4}-\d{3}[\dXx]", a.orcid or "") or [""])[0].upper()
    if a.orcid and not orcid:
        p.error("ORCID biçimi yanlış")
    yayin, bulunamadi = {}, []
    if orcid:
        for w in hepsi("author.orcid:" + orcid)[0]:
            yayin[w["id"]] = w
    for d in map(temiz_doi, a.doi):
        r = getir("works", filter="doi:" + d, select=ALAN)["results"]
        if r:
            yayin[r[0]["id"]] = r[0]
        else:
            bulunamadi.append(d)
    har = {temiz_doi(h) for h in a.haric}
    yayin = [w for w in yayin.values() if w["id"].rsplit("/", 1)[-1].lower() not in har and temiz_doi(w.get("doi")) not in har
             and (not a.yayin_sonrasi or (w.get("publication_year") or 0) >= a.yayin_sonrasi)]
    if not yayin:
        raise RuntimeError("yayın bulunamadı")
    eslesen, bulunan = set(), set()
    # Adayın OpenAlex kimlikleri ve adları
    kim, adlar = set(), {kisa(a.ad)} if a.ad else set()
    for w in yayin:
        for i, n, o in yazarlar(w):
            if (orcid and o.upper() == orcid) or (a.ad and kisa(n) == kisa(a.ad)):
                kim.add(i); adlar.add(kisa(n)); eslesen.add(n); bulunan.add(w["id"])
    kim.discard(None); adlar.discard(None)
    satir, ozet, uyari = [], [], [f"OpenAlex'te bulunamayan DOI: {d}" for d in bulunamadi]
    if not kim:
        uyari.append("Yayınların yazarları arasında adınız eşleşmedi; öz atıflar AYRILAMADI. --ad değerini yayındaki yazımla verin.")
    elif len(bulunan) < len(yayin):
        uyari.append("Yazarları arasında adınız eşleşmeyen yayınlar (sizin mi?): " + ", ".join(w["id"].rsplit("/", 1)[-1] for w in yayin if w["id"] not in bulunan))
    for w in sorted(yayin, key=lambda x: -(x.get("publication_year") or 0)):
        wid, d = w["id"].rsplit("/", 1)[-1], temiz_doi(w.get("doi"))
        atif, n = hepsi(f"cites:{wid}" + (f",publication_year:{a.atif_yili}" if a.atif_yili else ""))
        if len(atif) != n:
            uyari.append(f"{wid}: {n} atıftan {len(atif)} tanesi alınabildi")
        b = None
        if a.baglam and d and atif:
            try:
                b = baglamlar(d)
                if b is None:
                    uyari.append(f"{d}: Semantic Scholar'da yok, atıf cümlesi alınamadı")
            except RuntimeError as e:
                uyari.append(f"{d}: {e}, atıf cümlesi alınamadı")
        ortak = {i for i, *_ in yazarlar(w)} - kim - {None}
        say = collections.Counter()
        for c in atif:
            yz = yazarlar(c)
            tur = ("evet" if kim & {i for i, *_ in yz} or (orcid and any(o.upper() == orcid for *_, o in yz)) else
                   "suphe: ayni ad" if adlar & {kisa(m) for _, m, o in yz if not (orcid and o)} else
                   "ortak yazar" if ortak & {i for i, *_ in yz} else "hayir")
            say[tur] += 1
            cd = temiz_doi(c.get("doi")); g, m = (b or {}).get(cd, ([], []))
            satir.append([wid, w.get("title"), w.get("publication_year"), c["id"].rsplit("/", 1)[-1], c.get("title"), "; ".join(x[1] for x in yz[:6]) + ("; ..." if len(yz) > 6 else ""),
                          *dergi(c), c.get("publication_year"), c.get("type"), cd, tur, "", ", ".join(AMAC.get(x, x) for x in m), " || ".join(re.sub(r"\s+", " ", x) for x in g[:3])])
        ozet.append((w, wid, d, sum(say.values()), say))
        print(f"{wid} {w.get('publication_year')} {(w.get('title') or '')[:60]}: {sum(say.values())} atıf", dict(say))
    a.klasor.mkdir(parents=True, exist_ok=True)
    def yazdir(s):  # başlıkla başlayan formülleri Excel'de etkisizleştir
        return ["'" + x if isinstance(x, str) and x and x[0] in "=+-@" else x for x in s]
    with (a.klasor / "atiflar.csv").open("w", newline="", encoding="utf-8-sig") as f:
        y = csv.writer(f, delimiter=";")
        y.writerow("kendi_yayin_id;kendi_yayin;kendi_yil;atif_yapan_id;atif_yapan;yazarlar;dergi;issn;yil;tur;doi;oz_atif;dizin_elle;amac;atif_cumlesi".split(";"))
        y.writerows(map(yazdir, satir))
    T = collections.Counter(s[11] for s in satir)
    dis = [s for s in satir if s[11] in ("hayir", "ortak yazar")]
    c = [f"# Atıf dökümü ({datetime.date.today()})", "", "Kaynak: OpenAlex. Web of Science, Scopus ve TR Dizin sayıları farklıdır; resmî başvuruda onların kaydı gerekir.",
         f"Kapsam: {len(yayin)} yayın" + (f", {a.yayin_sonrasi} ve sonrası" if a.yayin_sonrasi else "") + (f"; yalnızca {a.atif_yili} yılındaki atıflar" if a.atif_yili else "; bütün yıllar"), "",
         f"- Toplam atıf: **{len(satir)}** ({len({s[3] for s in satir})} farklı yayından)",
         f"- Öz atıf: **{T['evet']}**" + (" (AYRILAMADI)" if not kim else ""), f"- Soyadı ve baş harfi aynı yazar, elle bakılacak: **{T['suphe: ayni ad']}**",
         f"- Öz atıf dışı: **{len(dis)}**; bunların {T['ortak yazar']} tanesi ortak yazarlarınızdan", "",
         "| Yayın | Yıl | Atıf | Öz | Şüpheli | Ortak yazar | Diğer |", "|---|---|---|---|---|---|---|"]
    c.insert(4, "Sizinle eşleştirilen yazar adları (başkası varsa söyleyin): " + (", ".join(sorted(eslesen)) or "yok"))
    c += [f"| {(w.get('title') or '?').replace('|', '/')} ({d or wid}) | {w.get('publication_year')} | {n} | {s['evet']} | {s['suphe: ayni ad']} | {s['ortak yazar']} | {s['hayir']} |" for w, wid, d, n, s in ozet]
    for baslik, i in (("Yıllara göre (öz atıf dışı)", 8), ("En çok atıf yapan dergiler (öz atıf dışı)", 6)):
        k = collections.Counter(s[i] or "belirsiz" for s in dis)
        c += ["", f"## {baslik}", ""] + [f"- {x}: {n}" for x, n in (sorted(k.items(), key=lambda q: str(q[0])) if i == 8 else k.most_common(10))]
    if a.baglam:
        k = collections.Counter(q for s in dis if s[13] for q in s[13].split(", "))
        c += ["", "## Nasıl atıf yapılmış (öz atıf dışı)", "", f"Atıf cümlesi bulunan: {sum(bool(s[14]) for s in dis)} / {len(dis)}. Amaç etiketlerini Semantic Scholar otomatik verir."] + [f"- {x}: {n}" for x, n in k.most_common()]
    if uyari:
        c += ["", "## Uyarılar", ""] + ["- " + u for u in uyari]
    (a.klasor / "atif_ozeti.md").write_text("\n".join(c) + "\n", encoding="utf-8")
    print("Toplam", len(satir), dict(T), "->", a.klasor / "atif_ozeti.md")
    for u in uyari:
        print("UYARI:", u)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError) as e:
        print("HATA:", e); sys.exit(1)
