"""Konu seçimi için literatür kanıtı toplar (OpenAlex). Dışarıya yalnızca arama terimleri gider.
python tara.py genel  --anahtar "terim 1" ["terim 2" ...] [--yil 10] [--cikti genel.md]
    yıllara göre yayın sayısı; ilgili, çok atıflı ve derleme makaleler, özetleriyle
python tara.py matris --satir "a" "b" --sutun "x" "y" [--yil 10] [--cikti matris.md]
    kavram çiftlerinin birlikte geçtiği yayın sayısı (boşluk ipucu)
python tara.py yakin  --adaylar adaylar.json [--yil 10] [--cikti yakin.md]
    her aday konuya en yakın yayınlar (özgünlük denetimi)
    adaylar.json: [{"no": "K1", "baslik": "...", "sorgular": ["...", "..."]}]
python tara.py atif   --doi 10.xxx/yyy ["10.zzz/ttt" ...] [--cikti atif.md]
    verilen yayınlara sonradan atıf yapanlar (işaret ettikleri boşluk doldurulmuş mu)
python tara.py saglik --anahtar "terim 1" ["terim 2" ...] [--yil 10] [--cikti saglik.md]
    PubMed'deki en ilgili yayınlar ve Europe PMC'deki ön baskılar (sağlık, psikoloji, yaşam bilimleri)
Sorguda AND, OR, parantez ve "tam ifade" kullanılabilir. Terimler başlık ve özette aranır.
Makale skill'inin dergi_bul.py betiğini kullanır; ikisi yan yana kurulu olmalıdır."""
import argparse, datetime, json, re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

MAKALE = Path(__file__).resolve().parents[2] / "makale" / "scripts"
sys.path.insert(0, str(MAKALE))
sys.dont_write_bytecode = True
try:
    from dergi_bul import getir
except ImportError:
    sys.exit(f"HATA: makale skill'i bulunamadı: {MAKALE}")

BU_YIL = datetime.date.today().year
ALAN = "id,doi,title,publication_year,cited_by_count,type,authorships,primary_location,abstract_inverted_index"


def suzgec(*terimler, yil, ek=""):
    # Virgül, iki nokta ve | OpenAlex süzgecinde ayraçtır
    p = ["title_and_abstract.search:" + re.sub(r"[,:|]", " ", t).strip() for t in terimler]
    return ",".join(p + [f"from_publication_date:{BU_YIL - yil}-01-01", "is_retracted:false"]) + ek


def paralel(f, isler):
    with ThreadPoolExecutor(4) as h:
        return list(h.map(f, isler))


def ozet(w):
    yer = [(i, k) for k, v in (w.get("abstract_inverted_index") or {}).items() for i in v]
    return re.sub(r"\s+", " ", " ".join(k for _, k in sorted(yer))).strip()


def yaz(w, uzunluk):
    a = [x["author"]["display_name"] for x in w.get("authorships") or [] if x.get("author")]
    yazar = ", ".join(a[:3]) + (" vd." if len(a) > 3 else "")
    dergi = ((w.get("primary_location") or {}).get("source") or {}).get("display_name") or "kaynak yok"
    s = [f"- **{w.get('title') or '(başlıksız)'}** — {yazar or '?'} ({w.get('publication_year')}), {dergi}. "
         f"Atıf: {w.get('cited_by_count')}. Tür: {w.get('type')}. DOI: {(w.get('doi') or 'YOK').replace('https://doi.org/', '')}"]
    if uzunluk:
        o = ozet(w)
        s.append("  Özet: " + ((o[:uzunluk] + ("…" if len(o) > uzunluk else "")) if o else "YOK"))
    return s


def genel(a):
    isler = []
    for t in a.anahtar:
        isler += [(t, "Yıllar", dict(filter=suzgec(t, yil=a.yil), group_by="publication_year")),
                  (t, "En ilgili, son 4 yıl", dict(filter=suzgec(t, yil=3, ek=",type:article"), per_page=12, select=ALAN)),
                  (t, "En çok atıf alan", dict(filter=suzgec(t, yil=a.yil), sort="cited_by_count:desc", per_page=8, select=ALAN)),
                  (t, "Derlemeler, son 5 yıl", dict(filter=suzgec(t, yil=4, ek=",type:review"), per_page=8, select=ALAN))]
    sonuc = paralel(lambda i: getir("works", **i[2]), isler)
    c, gorulen, son = [f"# Literatür taraması ({datetime.date.today()})"], set(), None
    for (t, ad, _), d in zip(isler, sonuc):
        if t != son:
            c += ["", f"## Terim: {t}"]
            son = t
        if ad == "Yıllar":
            y = sorted((int(g["key"]), g["count"]) for g in d["group_by"] if str(g["key"]).isdigit())
            c += [f"Son {a.yil} yılda toplam {d['meta']['count']} yayın. " + ", ".join(f"{k}: {v}" for k, v in y)]
            continue
        c += ["", f"### {ad}"]
        for w in d["results"]:
            tekrar = w["id"] in gorulen  # Özeti yalnız ilk geçtiği yerde yaz
            gorulen.add(w["id"])
            c += yaz(w, 0 if tekrar else 1200)
        if not d["results"]:
            c += ["(yok)"]
    return c


def matris(a):
    ciftler = [(s, k) for s in a.satir for k in a.sutun]
    say = paralel(lambda p: getir("works", filter=suzgec(*p, yil=a.yil), per_page=1, select="id")["meta"]["count"], ciftler)
    tek = paralel(lambda t: getir("works", filter=suzgec(t, yil=a.yil), per_page=1, select="id")["meta"]["count"], a.satir + a.sutun)
    n = dict(zip(ciftler, say)); t = dict(zip(a.satir + a.sutun, tek))
    g = lambda x: x.replace("|", "/")
    c = [f"# Kavram matrisi, son {a.yil} yıl ({datetime.date.today()})", "",
         "| | " + " | ".join(f"{g(k)} (toplam {t[k]})" for k in a.sutun) + " |", "|---" * (len(a.sutun) + 1) + "|"]
    c += [f"| {g(s)} (toplam {t[s]}) | " + " | ".join(str(n[s, k]) for k in a.sutun) + " |" for s in a.satir]
    return c + ["", "Düşük sayı tek başına boşluk kanıtı değildir: terim yanlış, eş anlamlısı yaygın veya birleşim anlamsız olabilir."]


def yakin(a):
    adaylar = json.loads(a.adaylar.read_text(encoding="utf-8-sig"))
    if not isinstance(adaylar, list) or not adaylar or not all(
            isinstance(x, dict) and x.get("no") and isinstance(x.get("sorgular"), list) and x["sorgular"] for x in adaylar):
        raise ValueError("adaylar.json: her aday 'no' ve en az bir 'sorgular' öğesi içermeli")
    isler = [(x["no"], q) for x in adaylar for q in x["sorgular"]]
    sonuc = dict(zip(isler, paralel(lambda i: getir(
        "works", filter=suzgec(i[1], yil=a.yil), per_page=6, select=ALAN), isler)))
    c = [f"# Adaylara en yakın yayınlar, son {a.yil} yıl ({datetime.date.today()})"]
    for x in adaylar:
        c += ["", f"## {x['no']}: {x.get('baslik', '')}"]
        gorulen = set()
        for q in x["sorgular"]:
            d = sonuc[x["no"], q]
            c += ["", f"Sorgu `{q}`: {d['meta']['count']} yayın"]
            for w in d["results"]:
                if w["id"] not in gorulen:
                    gorulen.add(w["id"])
                    c += yaz(w, 500)
    return c


def atif(a):
    def sor(doi):
        doi = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", doi.strip(), flags=re.I)
        b = getir("works", filter="doi:" + doi, select=ALAN)["results"]
        if not b:
            return doi, None, None, None
        s = "cites:" + b[0]["id"].rsplit("/", 1)[-1] + ",is_retracted:false"
        return (doi, b[0], getir("works", filter=s, sort="cited_by_count:desc", per_page=10, select=ALAN),
                getir("works", filter=s, sort="publication_date:desc", per_page=10, select=ALAN))

    c = [f"# Sonradan atıf yapan yayınlar ({datetime.date.today()})"]
    for doi, w, cok, yeni in paralel(sor, a.doi):
        c += ["", f"## {doi}"]
        if not w:
            c.append("OpenAlex'te bulunamadı.")
            continue
        c += yaz(w, 1200) + ["", f"### En çok atıf alanlar (toplam {cok['meta']['count']})"]
        gorulen = {x["id"] for x in cok["results"]}
        for x in cok["results"]:
            c += yaz(x, 500)
        c += ["", "### En yeniler"]
        for x in yeni["results"]:
            if x["id"] not in gorulen:
                c += yaz(x, 500)
    return c


def saglik(a):
    from saglik_ara import europepmc, pubmed
    c = [f"# PubMed ve Europe PMC taraması ({datetime.date.today()})"]
    for t in a.anahtar:
        c += ["", f"## Terim: {t}"]
        for ad, (toplam, liste, uyari) in (("PubMed, en ilgili", pubmed(t, BU_YIL - a.yil, BU_YIL, 15)), ("Ön baskılar (hakemlikten geçmemiş)", europepmc(t, BU_YIL - 3, BU_YIL, 6, True))):
            c += ["", f"### {ad}: toplam {toplam}"] + [f"_{u}_" for u in uyari]
            for w in liste:
                c += [f"- **{w['baslik']}** — {w['yazar']} ({w['yil']}), {w['dergi']}. Tür: {w['tur']}. DOI: {w['doi'] or 'YOK'}. PMID: {w['pmid'] or 'YOK'}",
                      "  Özet: " + (w["ozet"][:1200] or "YOK")]
    return c


def main():
    p = argparse.ArgumentParser()
    alt = p.add_subparsers(dest="is_", required=True)
    g = alt.add_parser("genel"); g.add_argument("--anahtar", nargs="+", required=True)
    m = alt.add_parser("matris"); m.add_argument("--satir", nargs="+", required=True); m.add_argument("--sutun", nargs="+", required=True)
    y = alt.add_parser("yakin"); y.add_argument("--adaylar", type=Path, required=True)
    t = alt.add_parser("atif"); t.add_argument("--doi", nargs="+", required=True)
    s = alt.add_parser("saglik"); s.add_argument("--anahtar", nargs="+", required=True)
    for x in (g, m, y, t, s):
        x.add_argument("--yil", type=int, default=10)
        x.add_argument("--cikti", type=Path)
    a = p.parse_args()
    try:
        metin = "\n".join({"genel": genel, "matris": matris, "yakin": yakin, "atif": atif, "saglik": saglik}[a.is_](a)) + "\n"
        if a.cikti:
            a.cikti.parent.mkdir(parents=True, exist_ok=True)
            a.cikti.write_text(metin, encoding="utf-8")
            print("Yazıldı:", a.cikti, f"({len(metin)} karakter)")
        else:
            print(metin)
    except (RuntimeError, OSError, ValueError) as e:
        print("HATA:", e); return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
