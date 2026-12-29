"""Sistematik derleme kayıtlarını toplar, partilere böler, iki eleyicinin kararlarını birleştirir.
python derleme.py ara --kaynak openalex|pubmed|europepmc --sorgu "..." --yil 2015 2026 [--en-cok 500] --cikti ham/openalex.json
python derleme.py atif --dahil dahil.csv --cikti ham/atif.json [--en-cok 2000]     (iki yönlü atıf taraması, OpenAlex)
python derleme.py al a.ris b.nbib c.csv d.json --cikti kayitlar.json [--mevcut eski.json]     (--mevcut: yalnızca eskide olmayanları A0001... diye yazar)
python derleme.py parti --kayitlar kayitlar.json --olcut olcut.md --cikti parti [--adet 25] [--deneme 25]
python derleme.py birlestir --kayitlar kayitlar.json --olcut olcut.md --klasor parti [--tam-metin tam_metin.json]
python derleme.py ornek --kayitlar kayitlar.json --eleme eleme.csv --cikti dogruluk [--haric 150 --ileri 50]     (insanın kör etiketleyeceği örneklem)
python derleme.py dogruluk --eleme eleme.csv --klasor dogruluk     (etiketlenen örneklemden yapay zekâ elemesinin duyarlılığı)
python derleme.py tablo --alanlar alanlar.json --calismalar calismalar.json --klasor cikarma     (veri çıkarma veya yanlılık riski)
Yalnızca 'ara' ve 'atif' ağa çıkar; sorgu terimleri veya dahil edilen yayınların DOI'leri gider."""
import argparse, csv, json, os, random, re, sys, unicodedata
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
csv.field_size_limit(10_000_000)
KARAR = {"dahil", "belirsiz", "haric"}


def oku(p):
    ham = Path(p).read_bytes()
    for k in ("utf-8-sig", "cp1254"):
        try:
            return ham.decode(k)
        except UnicodeDecodeError:
            pass
    return ham.decode("latin-1")


def sade(s):
    s = unicodedata.normalize("NFKD", re.sub(r"<[^>]+>", "", s or "").replace("ı", "i").lower())
    return "".join(re.findall(r"\w", "".join(c for c in s if not unicodedata.combining(c))))


def kayit(baslik="", ozet="", yil="", doi="", pmid="", dergi="", yazar="", tur=""):
    y = re.search(r"(?:19|20)\d\d", str(yil or ""))
    d = re.search(r"10\.\d{4,9}/\S+", str(doi or ""))
    return {"baslik": " ".join(str(baslik or "").split()), "ozet": " ".join(str(ozet or "").split()),
            "yil": y.group() if y else "", "doi": d.group().rstrip(".,;").lower() if d else "",
            "pmid": str(pmid or "").strip(), "dergi": dergi or "", "yazar": yazar or "", "tur": tur or ""}


def ris(metin):
    k, son = {}, None
    for satir in metin.splitlines():
        m = re.match(r"^([A-Z][A-Z0-9])  ?-(?: (.*))?$", satir)
        if m:
            son, deger = m.group(1), (m.group(2) or "").strip()
            if son == "ER":
                yield k
                k, son = {}, None
            else:
                k.setdefault(son, []).append(deger)
        elif son and satir.strip():
            k[son][-1] += " " + satir.strip()
    if k:
        yield k


def nbib(metin):
    k, son = {}, None
    for satir in metin.splitlines() + [""]:
        m = re.match(r"^([A-Z]{2,4}) *- (.*)$", satir)
        if m:
            if m.group(1) == "PMID" and k:
                yield k
                k = {}
            son = m.group(1)
            k.setdefault(son, []).append(m.group(2).strip())
        elif son and satir.startswith("      "):
            k[son][-1] += " " + satir.strip()
    if k:
        yield k


def yukle(p):
    uz, metin = p.suffix.lower(), oku(p)
    b = lambda k, *ad: next((k[a][0] for a in ad if k.get(a)), "")
    if uz == ".json":
        return [kayit(**{a: x.get(a, "") for a in ("baslik", "ozet", "yil", "doi", "pmid", "dergi", "yazar", "tur")}) for x in json.loads(metin)]
    if uz in (".nbib", ".medline") or re.search(r"^PMID- ", metin, re.M):
        return [kayit(b(k, "TI"), b(k, "AB"), b(k, "DP"), next((x for x in k.get("LID", []) + k.get("AID", []) if "[doi]" in x), ""),
                      b(k, "PMID"), b(k, "JT", "TA"), "; ".join(k.get("FAU", k.get("AU", []))[:3]), "; ".join(k.get("PT", []))) for k in nbib(metin)]
    if uz == ".ris" or re.search(r"^TY  ?-", metin, re.M):
        return [kayit(b(k, "TI", "T1"), b(k, "AB", "N2"), b(k, "PY", "Y1", "DA"), b(k, "DO"), "", b(k, "JO", "T2", "JF"),
                      "; ".join((k.get("AU") or k.get("A1") or [])[:3]), b(k, "TY")) for k in ris(metin)]
    if uz in (".csv", ".tsv"):
        ayrac = "\t" if uz == ".tsv" else max(",;\t", key=metin.splitlines()[0].count)
        cikan = []
        for s in csv.DictReader(metin.splitlines(True), delimiter=ayrac):
            s = {sade(a): v for a, v in s.items() if a}
            g = lambda *ad: next((s[a] for a in ad if s.get(a)), "")
            cikan.append(kayit(g("title", "articletitle", "baslik", "ti"), g("abstract", "ozet", "ab"), g("year", "publicationyear", "yil", "py"),
                               g("doi", "di"), g("pubmedid", "pmid"), g("sourcetitle", "journal", "dergi", "so"), g("authors", "yazar", "au"), g("documenttype", "tur", "dt")))
        return cikan
    raise ValueError(f"desteklenmeyen dosya: {p} (RIS, NBIB, CSV veya JSON verin)")


ESER = "doi,title,publication_year,type,authorships,primary_location,abstract_inverted_index"


def sayfala(getir, en_cok, **p):
    """OpenAlex imleçle sayfalamayı anahtara bağladı; anahtarsız sayfa numarasıyla en çok 10.000 kayıt alınır."""
    anahtar, l, imlec, no, toplam = bool(os.environ.get("OPENALEX_API_KEY")), [], "*", 1, 0
    while len(l) < en_cok and (anahtar and imlec or not anahtar and no <= 50):
        d = getir("works", per_page=200, **({"cursor": imlec} if anahtar else {"page": no}), **p)
        toplam, imlec, no = d["meta"]["count"], d["meta"].get("next_cursor"), no + 1
        l += d["results"]
        if len(d["results"]) < 200:
            break
    return l[:en_cok], toplam


def eser(w):
    yer = sorted((i, k) for k, v in (w.get("abstract_inverted_index") or {}).items() for i in v)
    return kayit(w.get("title"), " ".join(k for _, k in yer), w.get("publication_year"), w.get("doi"), "",
                 ((w.get("primary_location") or {}).get("source") or {}).get("display_name"),
                 "; ".join(x["author"]["display_name"] or "" for x in (w.get("authorships") or [])[:3]), w.get("type"))


def atif(a):
    """Geri: dahil edilenlerin kaynakları. İleri: onlara atıf yapanlar. Kaç dahil çalışmayla bağlı olduğuna göre sıralanır."""
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "makale" / "scripts"))
    from dergi_bul import getir
    satir = list(csv.DictReader(oku(a.dahil).splitlines()))
    doi = {kayit(doi=x.get("doi"))["doi"]: x for x in satir}
    yok = [x.get("no") or x.get("baslik") for x in satir if not kayit(doi=x.get("doi"))["doi"]]
    doi.pop("", None)
    bag, geri, bos, eksik, bulunan = {}, set(), [], [], {}
    l = list(doi)
    for i in range(0, len(l), 25):
        d = getir("works", filter="doi:" + "|".join(x.replace("|", "%7C").replace(",", "%2C") for x in l[i:i + 25]), per_page=50, select="id,doi,referenced_works,cited_by_count")
        for w in d["results"]:
            bulunan[(w.get("doi") or "").replace("https://doi.org/", "").lower()] = w
    kim = lambda x: doi[x].get("no") or x
    yok += [kim(x) for x in l if x not in bulunan]
    dahil_id = {w["id"].rsplit("/", 1)[1] for w in bulunan.values()}
    ham = {}
    for x, w in bulunan.items():
        if x not in doi:
            continue
        r = [i.rsplit("/", 1)[1] for i in w.get("referenced_works") or []]
        if not r:
            bos.append(kim(x))
        for i in r:
            bag.setdefault(i, set()).add(kim(x)); geri.add(i)
        l_, toplam = sayfala(getir, a.en_cok, filter="cites:" + w["id"].rsplit("/", 1)[1], select="id," + ESER)
        for y in l_:
            i = y["id"].rsplit("/", 1)[1]
            ham[i] = y; bag.setdefault(i, set()).add(kim(x))
        if len(l_) < toplam:
            eksik.append(f"{kim(x)}: {toplam} atıftan {len(l_)} tanesi")
    al_ = [i for i in geri if i not in ham and i not in dahil_id]
    for i in range(0, len(al_), 50):
        for y in getir("works", filter="openalex:" + "|".join(al_[i:i + 50]), per_page=50, select="id," + ESER)["results"]:
            ham[y["id"].rsplit("/", 1)[1]] = y
    sira = sorted((i for i in ham if i not in dahil_id), key=lambda i: -len(bag.get(i, ())))
    liste = [{**eser(ham[i]), "baglar": sorted(bag.get(i, ()))} for i in sira]
    a.cikti.parent.mkdir(parents=True, exist_ok=True)
    a.cikti.write_text(json.dumps(liste, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(bulunan)} dahil yayından {len(geri)} kaynak ve ileri atıflarla {len(liste)} tekil kayıt: {a.cikti}")
    for x in liste[:10]:
        print(f"  {len(x['baglar'])} bağ: {x['baslik'][:90]} ({x['yil']})")
    for ad, x in (("ARANAMADI (DOI yok veya OpenAlex'te yok, elle tarayın)", yok), ("KAYNAKÇASI YOK (OpenAlex'te kaynak listesi boş, PDF'ten elle tarayın)", bos), ("EKSIK (--en-cok artırın)", eksik)):
        if x:
            print(f"{ad}: {', '.join(x)}")
    return 1 if yok or bos or eksik else 0


def ara(a):
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "makale" / "scripts"))
    if a.kaynak != "openalex":
        import saglik_ara
        toplam, ham, uyari = getattr(saglik_ara, a.kaynak)(a.sorgu, *a.yil, a.en_cok)
        return kaydet(a, toplam, [kayit(**x) for x in ham], uyari)
    from dergi_bul import getir
    s = f"title_and_abstract.search:{re.sub(r'[,:|]', ' ', a.sorgu)},from_publication_date:{a.yil[0]}-01-01,to_publication_date:{a.yil[1]}-12-31"
    ham, toplam = sayfala(getir, a.en_cok, filter=s, select=ESER)
    kaydet(a, toplam, [eser(w) for w in ham], ["OpenAlex anahtarsız en çok 10.000 kayıt verir; ücretsiz OPENALEX_API_KEY gerekir"] if toplam > 10000 and a.en_cok > 10000 else [])


def kaydet(a, toplam, liste, uyari):
    a.cikti.parent.mkdir(parents=True, exist_ok=True)
    a.cikti.write_text(json.dumps(liste, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{a.kaynak}: {toplam} sonuç, {len(liste)} alındı")
    for x in uyari:
        print("BİLGİ:", x)
    if len(liste) < toplam:
        print("EKSIK: sonuçların tamamı alınmadı; --en-cok değerini artırın veya sorguyu daraltın")


def al(a):
    kayitlar, kaynak, yinelenen, dizin = [], {}, [], {}
    on = "A" if a.mevcut else "K"
    for e in json.loads(oku(a.mevcut))["kayitlar"] if a.mevcut else []:
        dizin.setdefault("b:" + sade(e["baslik"]), []).append(e)
        for x in ("d:" + e["doi"] if e["doi"] else "", "p:" + e["pmid"] if e["pmid"] else ""):
            if x:
                dizin.setdefault(x, e)
    for p in a.girdi:
        liste = [k for k in yukle(p) if k["baslik"]]
        kaynak[p.name] = len(liste)
        if not liste:
            print("UYARI: kayıt okunamadı:", p)
        for k in liste:
            anahtar = [x for x in ("d:" + k["doi"] if k["doi"] else "", "p:" + k["pmid"] if k["pmid"] else "") if x]
            es = next((dizin[x] for x in anahtar if x in dizin), None)
            baslik = sade(k["baslik"])
            if es is None and len(baslik) >= 20:
                # Aynı başlık, yıl farkı en çok 1 ve DOI'ler çelişmiyor
                for e in dizin.get("b:" + baslik, []):
                    yakin = not (e["yil"] and k["yil"]) or abs(int(e["yil"]) - int(k["yil"])) <= 1
                    if yakin and not (e["doi"] and k["doi"] and e["doi"] != k["doi"]):
                        es = e
                        break
            if es is not None:
                yinelenen.append([es["no"], es["baslik"], k["baslik"], k["yil"], k["doi"], p.name])
                for x in ("ozet", "doi", "pmid", "yil", "dergi", "yazar", "tur"):
                    es[x] = es[x] or k[x]
            else:
                es = {"no": f"{on}{len(kayitlar) + 1:04d}", **k, "dosya": p.name}
                kayitlar.append(es)
                dizin.setdefault("b:" + baslik, []).append(es)
            for x in anahtar:
                dizin.setdefault(x, es)
    a.cikti.write_text(json.dumps({"kaynak": kaynak, "yinelenen": len(yinelenen), "kayitlar": kayitlar}, ensure_ascii=False, indent=1), encoding="utf-8")
    with a.cikti.with_name("yinelenen.csv").open("w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows([["kalan_no", "kalan_baslik", "atilan_baslik", "yil", "doi", "dosya"]] + yinelenen)
    print(f"Toplam {sum(kaynak.values())} kayıt {kaynak}; {len(yinelenen)} yinelenen; {len(kayitlar)} benzersiz; "
          f"{sum(not k['ozet'] for k in kayitlar)} kayıtta özet yok")


def parti(a):
    kayitlar = json.loads(oku(a.kayitlar))["kayitlar"]
    if a.deneme:
        kayitlar = random.Random(2026).sample(kayitlar, min(a.deneme, len(kayitlar)))
    if a.cikti.exists() and any(a.cikti.iterdir()):
        raise ValueError(f"{a.cikti} boş değil; eski kararlarla karışmaması için yeni klasör adı verin")
    a.cikti.mkdir(parents=True, exist_ok=True)
    n = 0
    for n, i in enumerate(range(0, len(kayitlar), a.adet), 1):
        s = ["# Ölçütler", "", oku(a.olcut).strip(), "", "# Kayıtlar"]
        for k in kayitlar[i:i + a.adet]:
            s += ["", f"## {k['no']}", f"Başlık: {k['baslik']}", f"Yıl: {k['yil'] or '?'} | Tür: {k['tur'] or '?'} | Dergi: {k['dergi'] or '?'}",
                  "Özet: " + (k["ozet"][:3500] or "YOK")]
        (a.cikti / f"parti_{n:03d}.md").write_text("\n".join(s) + "\n", encoding="utf-8")
    (a.cikti / "kapsam.json").write_text(json.dumps([k["no"] for k in kayitlar]), encoding="utf-8")
    print(f"{len(kayitlar)} kayıt, {n} parti: {a.cikti}")


def kararlar(klasor, desen, kodlar, kapsam):
    """Geçerli kararlar. Aynı kayda çelişen iki karar verilmişse ikisi de sayılmaz."""
    son, bozuk = {}, []
    for f in sorted(klasor.glob(desen)):
        m = re.search(r"\[.*\]", oku(f), re.S)
        try:
            liste = json.loads(m.group()) if m else None
        except ValueError:
            liste = None
        if not isinstance(liste, list):
            bozuk.append(f"{f.name}: JSON okunamadı")
            continue
        for x in liste:
            no, karar, kod = (str(x.get(a) or "").strip() for a in ("no", "karar", "kod")) if isinstance(x, dict) else ("", "", "")
            if no not in kapsam or karar not in KARAR or (karar == "haric" and kod not in kodlar):
                bozuk.append(f"{f.name}: geçersiz {no} {karar} {kod}")
            elif no in son and son[no] != (karar, kod if karar == "haric" else ""):
                bozuk.append(f"{f.name}: {no} için çelişen iki karar")
                son[no] = None
            else:
                son[no] = (karar, kod if karar == "haric" else "")
    return {n: k for n, k in son.items() if k}, bozuk


def birlestir(a):
    veri = json.loads(oku(a.kayitlar))
    kapsam = json.loads(oku(a.klasor / "kapsam.json"))
    kayit_ = {k["no"]: k for k in veri["kayitlar"]}
    kodlar = list(dict.fromkeys(re.findall(r"^\s*[-*]\s*\**(E\d+)\b", oku(a.olcut), re.M)))
    if not kodlar:
        raise ValueError("olcut.md içinde '- E1: ...' biçiminde dışlama ölçütü yok")
    A, h1 = kararlar(a.klasor, "claude_*", kodlar, kayit_)
    B, h2 = kararlar(a.klasor, "chatgpt_*", kodlar, kayit_)
    V, h3 = kararlar(a.klasor, "vekil_*", kodlar, kayit_)
    U, h4 = kararlar(a.klasor, "kullanici.json", kodlar, kayit_)
    vekil = sum(n in V and n not in B for n in kapsam)
    B = {**V, **B}
    ileri = lambda k: k[0] != "haric"
    durum, cakisma, bekleyen = {}, [], []
    for n in kapsam:
        x, y, u = A.get(n), B.get(n), U.get(n)
        if u:
            durum[n] = ("ILERI" if ileri(u) else "HARIC", u[1])
        elif not x or not y:
            durum[n] = ("BEKLIYOR", "")
            bekleyen.append(n)
        elif ileri(x) and ileri(y):
            durum[n] = ("ILERI", "")
        elif not ileri(x) and not ileri(y):
            durum[n] = ("HARIC", min(x[1], y[1], key=kodlar.index))
        else:
            durum[n] = ("CAKISMA", "")
            cakisma.append(n)
    cift = [(ileri(A[n]), ileri(B[n])) for n in kapsam if n in A and n in B]
    uyum = kappa = None
    if cift:
        t = len(cift)
        uyum = sum(x == y for x, y in cift) / t
        pa, pb = sum(x for x, _ in cift) / t, sum(y for _, y in cift) / t
        pe = pa * pb + (1 - pa) * (1 - pb)
        kappa = (uyum - pe) / (1 - pe) if pe < 1 else None

    d = a.klasor.parent if a.klasor.parent != Path("") else Path(".")
    on = "" if len(kapsam) == len(kayit_) else a.klasor.name + "_"  # Denemenin çıktısı asıl elemeyi ezmesin
    with (d / f"{on}eleme.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["no", "durum", "kod", "claude", "ikinci", "kullanici", "yil", "baslik", "doi"])
        g = lambda k: " ".join(k).strip() if k else ""
        for n in kapsam:
            k = kayit_[n]
            w.writerow([n, *durum[n], g(A.get(n)), g(B.get(n)), g(U.get(n)), k["yil"], k["baslik"], k["doi"]])
    goster = lambda n: [f"## {n}: {kayit_[n]['baslik']} ({kayit_[n]['yil']})", f"DOI: {kayit_[n]['doi'] or 'yok'}", "", kayit_[n]["ozet"][:1200] or "Özet yok", ""]
    s = ["# Uyuşmayan kayıtlar", ""]
    for n in cakisma:
        s += goster(n) + [f"**Claude:** {' '.join(A[n])} | **İkinci eleyici:** {' '.join(B[n])}", ""]
    (d / f"{on}cakisma.md").write_text("\n".join(s), encoding="utf-8")
    haric = [n for n in kapsam if durum[n][0] == "HARIC" and n not in U]
    ornek = random.Random(7).sample(haric, min(20, len(haric), max(5, len(haric) // 10)))
    s = [f"# Denetim örneği: ortak elenen {len(haric)} kayıttan {len(ornek)} tanesi", ""]
    for n in ornek:
        s += goster(n) + [f"**Neden:** {durum[n][1]}", ""]
    (d / f"{on}haric_ornek.md").write_text("\n".join(s), encoding="utf-8")

    say = lambda x: sum(v[0] == x for v in durum.values())
    r = {"tanimlanan": sum(veri["kaynak"].values()), "kaynaklar": veri["kaynak"], "yinelenen": veri["yinelenen"], "taranan": len(kapsam) - len(bekleyen),
         "bas_ozet_elenen": say("HARIC"), "tam_metne_gecen": say("ILERI"), "cakisma_acik": len(cakisma), "bekleyen": len(bekleyen),
         "vekil_eleyiciyle": vekil, "uyum_yuzde": round(100 * uyum, 1) if cift else None, "kappa": round(kappa, 2) if kappa is not None else None}
    tm = a.tam_metin or d / "tam_metin.json"
    if tm.exists() and not on:
        ileri_, t, neden = {n for n in durum if durum[n][0] == "ILERI"}, {}, {}
        for x in json.loads(oku(tm)):
            if x.get("no") not in ileri_ or x.get("karar") not in ("dahil", "haric", "erisilemedi") or (
                    x["karar"] == "haric" and not (x.get("kod") in kodlar and x.get("kanit"))):
                h4.append(f"{tm.name}: geçersiz {x}")
                continue
            t[x["no"]] = x["karar"]
            if x["karar"] == "haric":
                neden[x["no"]] = x["kod"]
        r["tam_metin"] = {k: sum(v == k for v in t.values()) for k in ("dahil", "haric", "erisilemedi")}
        r["tam_metin"]["bekleyen"] = len(ileri_ - set(t))
        r["tam_metin"]["haric_nedenleri"] = {k: sum(v == k for v in neden.values()) for k in kodlar if k in neden.values()}
        with (d / "dahil.csv").open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["no", "yazar", "yil", "baslik", "dergi", "doi"])
            w.writerows([[kayit_[n][c] for c in ("no", "yazar", "yil", "baslik", "dergi", "doi")] for n, v in t.items() if v == "dahil"])
        if (d / "calismalar.json").exists():
            c = calismalar(d / "calismalar.json", {n for n, v in t.items() if v == "dahil"})
            r["dahil_calisma"], r["dahil_rapor"] = len(c), sum(len(v) for v in c.values())
    (d / f"{on}sayilar.json").write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(r, ensure_ascii=False, indent=2))
    for x in h1 + h2 + h3 + h4:
        print("UYARI:", x)
    if bekleyen:
        print("BEKLIYOR:", ", ".join(bekleyen[:40]), "..." if len(bekleyen) > 40 else "")
    return 1 if bekleyen or cakisma or h4 else 0


def tabakalar(eleme):
    """haric: iki yapay zekâ eleyicisi de elemiş. ileri: en az biri geçirmiş, yani insan görüyor. Kullanıcı kararı burada sayılmaz."""
    r = list(csv.DictReader(oku(eleme).splitlines()))
    ai = lambda s: (s or "").split(" ")[0]
    bos = [x["no"] for x in r if not ai(x["claude"]) or not ai(x["ikinci"])]
    if bos:
        raise ValueError(f"{len(bos)} kaydın yapay zekâ kararı eksik; önce elemeyi bitirin: {bos[:10]}")
    t = {x["no"]: "haric" if ai(x["claude"]) == ai(x["ikinci"]) == "haric" else "ileri" for x in r}
    return r, t, {x["no"]: (ai(x["claude"]) != "haric", ai(x["ikinci"]) != "haric") for x in r}


def ornek(a):
    kayit_ = {k["no"]: k for k in json.loads(oku(a.kayitlar))["kayitlar"]}
    _, t, _ = tabakalar(a.eleme)
    if (a.cikti / "insan.csv").exists():
        raise ValueError(f"{a.cikti / 'insan.csv'} var; etiketleriniz silinmesin diye üzerine yazılmadı")
    z, secim = random.Random(a.tohum), []
    for ad, n in (("haric", a.haric), ("ileri", a.ileri)):
        l = sorted(x for x in t if t[x] == ad); secim += z.sample(l, min(n, len(l)))
    z.shuffle(secim); a.cikti.mkdir(parents=True, exist_ok=True)
    with (a.cikti / "insan.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";"); w.writerow(["no", "karar", "yil", "baslik", "ozet"])
        w.writerows([n, "", kayit_[n]["yil"], kayit_[n]["baslik"], kayit_[n]["ozet"][:3500] or "YOK"] for n in secim)
    (a.cikti / "ornek.json").write_text(json.dumps({"tohum": a.tohum, "secim": secim, "tabaka": t}), encoding="utf-8")
    print(f"{len(secim)} kayıt karışık sırayla: {a.cikti / 'insan.csv'}. Yapay zekâ kararları dosyada yok. 'karar' sütunu: dahil, belirsiz veya haric")


def dogruluk(a):
    r, t, ai = tabakalar(a.eleme)
    o = json.loads(oku(a.klasor / "ornek.json"))
    if o["tabaka"] != t:
        raise ValueError("eleme.csv örneklem çekildikten sonra değişmiş; yeni örneklem çekin")
    ham = oku(a.klasor / "insan.csv"); l = list(csv.DictReader(ham.splitlines(True), delimiter=";" if ham.split("\n")[0].count(";") else ","))
    e = {x["no"]: (x["karar"] or "").strip().lower().replace("hariç", "haric") for x in l}
    kotu = [n for n in o["secim"] if e.get(n) not in KARAR]
    if kotu:
        raise ValueError(f"{len(kotu)} kaydın insan kararı boş veya geçersiz: {kotu[:15]}")
    ilgili = lambda n: e[n] != "haric"
    N = {k: sum(v == k for v in t.values()) for k in ("haric", "ileri")}
    s = {k: [n for n in o["secim"] if t[n] == k] for k in N}
    if not s["haric"] or not s["ileri"]:
        raise ValueError("iki tabakadan da örnek gerekli")
    x = {k: sum(map(ilgili, s[k])) for k in N}
    kacan = [n for n in s["haric"] if ilgili(n)]

    def duyarlilik(gecti):
        """Tabaka ağırlıklı duyarlılık ve %95 aralık (Jeffreys önseli, 20.000 benzetim). gecti(no): bu eleyici ilerletti mi"""
        z, say = random.Random(11), {k: (sum(ilgili(n) and gecti(n) for n in s[k]), sum(ilgili(n) and not gecti(n) for n in s[k]), len(s[k])) for k in N}
        d = lambda q: q[0] / (q[0] + q[1]) if q[0] + q[1] else None
        nokta = d([sum(N[k] * say[k][j] / say[k][2] for k in N) for j in (0, 1)])
        b = []
        for _ in range(20000):
            v = [0, 0]
            for k in N:
                g = [z.gammavariate(q, 1) if q else 0 for q in ([say[k][0] + .5, say[k][1] + .5, say[k][2] - say[k][0] - say[k][1] + .5] if gecti is not birlikte else
                                                                [say[k][0] + .5 if k == "ileri" else 0, say[k][1] + .5 if k == "haric" else 0, say[k][2] - say[k][0] - say[k][1] + .5])]
                for j in (0, 1):
                    v[j] += (N[k] - len(s[k])) * g[j] / sum(g) + say[k][j]
            b.append(v[0] / (v[0] + v[1]) if sum(v) else 0)
        b.sort(); return nokta, b[500], b[19499]
    birlikte = lambda n: t[n] == "ileri"
    y = lambda q: "hesaplanamadı (örneklemde ilgili kayıt yok)" if q[0] is None else f"%{100 * q[0]:.1f} (%95 aralık %{100 * q[1]:.1f}-%{100 * q[2]:.1f})".replace(".", ",")
    sonuc = duyarlilik(birlikte)
    beklenen = N["ileri"] * x["ileri"] / len(s["ileri"])
    c = ["# Yapay zekâ elemesinin insan kararına göre doğruluğu", "",
         f"Örneklem: iki eleyicinin de elediği {N['haric']} kayıttan {len(s['haric'])}, ilerletilen {N['ileri']} kayıttan {len(s['ileri'])} (tohum {o['tohum']}).",
         f"İnsana göre ilgili: elenenlerde {x['haric']}, ilerletilenlerde {x['ileri']}.", "",
         "| Eleyici | Duyarlılık |", "|---|---|", f"| İkisi birlikte (ikisi de elerse elenir) | {y(sonuc)} |",
         f"| Claude tek başına | {y(duyarlilik(lambda n: ai[n][0]))} |", f"| İkinci eleyici tek başına | {y(duyarlilik(lambda n: ai[n][1]))} |", "",
         "Duyarlılık: ilgili kayıtların ne kadarının elenmeyip insana ulaştığı. Altın ölçüt tek insanın başlık ve özet kararıdır."]
    if kacan:
        c += ["", f"**Yanlış elenen {len(kacan)} kayıt:** " + ", ".join(kacan) + f". Elenenlerin tamamında yaklaşık {N['haric'] * len(kacan) / len(s['haric']):.0f} tane olabilir. Ölçütü düzeltip elenenleri yeniden tarayın."]
    else:
        c += ["", f"Örneklemde yanlış elenen yok. Bu 'hiç yok' demek değildir: %95 güvenle elenenlerin en çok %{str(round(100 * (1 - .05 ** (1 / len(s['haric']))), 1)).replace('.', ',')} kadarı ilgili olabilir."]
        if beklenen and sonuc[1] < .95 and len(s["haric"]) < N["haric"]:
            gerek = min(N["haric"], int(3 * N["haric"] / (beklenen * (1 / .95 - 1))) + 1)
            c += [f"Alt sınırın %95'e ulaşması için elenenlerden yaklaşık {gerek} kayıt etiketlemek gerekir (yine kaçan çıkmazsa)."]
    (a.klasor / "dogruluk.md").write_text("\n".join(c) + "\n", encoding="utf-8")
    print("\n".join(c)); return 1 if kacan else 0


def calismalar(p, dahil=None):
    """{çalışma: [kayıt no]}. Aynı araştırmanın birden çok yayını tek çalışmada toplanır."""
    c = {x["calisma"]: x["kayitlar"] for x in json.loads(oku(p))}
    hepsi = [n for v in c.values() for n in v]
    if len(set(hepsi)) != len(hepsi) or not all(c.values()):
        raise ValueError("calismalar.json: bir kayıt iki çalışmada veya kayıtsız çalışma var")
    if dahil is not None and set(hepsi) != dahil:
        raise ValueError(f"calismalar.json dahil edilen kayıtlarla uyuşmuyor; fark: {sorted(set(hepsi) ^ dahil)}")
    return c


def tablo(a):
    """İki bağımsız çıkarmayı alan alan karşılaştırır; fark ve eksik kalırsa çıkış kodu 1."""
    alanlar = {x["ad"]: x for x in json.loads(oku(a.alanlar))}
    calisma, uyari = calismalar(a.calismalar), []

    def topla(desen):
        son = {}
        for f in sorted(a.klasor.glob(desen)):
            for x in json.loads(oku(f)):
                c, ad, deger, kanit = (str(x.get(k) if x.get(k) is not None else "").strip() for k in ("calisma", "alan", "deger", "kanit"))
                izin = (alanlar.get(ad) or {}).get("degerler")
                yok = deger == "BILDIRILMEMIS"
                if c not in calisma or ad not in alanlar or not deger or (izin and deger not in izin) or (not yok and not kanit):
                    uyari.append(f"{f.name}: geçersiz veya kanıtsız: {c} / {ad} = {deger!r}")
                elif (c, ad) in son and son[c, ad][0] != deger:
                    uyari.append(f"{f.name}: {c} / {ad} için çelişen iki değer")
                    son[c, ad] = ("", "")
                else:
                    son[c, ad] = (deger, kanit)
        return {k: v for k, v in son.items() if v[0]}

    A, B, U = topla("a_*.json"), topla("b_*.json"), topla("kullanici.json")

    def es(ad, x, y):
        if alanlar[ad].get("tur") == "sayi":
            try:
                return float(x.replace(",", ".")) == float(y.replace(",", "."))
            except ValueError:
                pass
        return " ".join(x.lower().split()) == " ".join(y.lower().split())

    son, fark, eksik, ayni, cift = {}, [], [], 0, 0
    for c in calisma:
        for ad in alanlar:
            k = (c, ad)
            if k in A and k in B:
                cift += 1
                ayni += es(ad, A[k][0], B[k][0])
            if k in U:
                son[k] = U[k][0]
            elif k not in A or k not in B:
                eksik.append(f"{c} / {ad}")
            elif es(ad, A[k][0], B[k][0]):
                son[k] = A[k][0]
            else:
                fark.append(f"| {c} | {ad} | {A[k][0]} ({A[k][1]}) | {B[k][0]} ({B[k][1]}) |")
    with (a.klasor / "tablo.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["calisma", "kayitlar", *alanlar])
        w.writerows([c, " ".join(v), *(son.get((c, ad), "KARAR BEKLIYOR") for ad in alanlar)] for c, v in calisma.items())
    (a.klasor / "farklar.md").write_text("\n".join(["# Uyuşmayan alanlar", "", "| Çalışma | Alan | A (kanıt) | B (kanıt) |", "|---|---|---|---|"] + fark) + "\n", encoding="utf-8")
    print(f"{len(calisma)} çalışma, {len(alanlar)} alan; {cift} çift değerin {ayni} tanesi aynı; {len(fark)} fark, {len(eksik)} eksik, {len(U)} kullanıcı kararı")
    for x in uyari + ["EKSIK " + e for e in eksik[:40]]:
        print("UYARI:", x)
    return 1 if fark or eksik or uyari else 0


def main():
    p = argparse.ArgumentParser()
    alt = p.add_subparsers(dest="is_", required=True)
    x = alt.add_parser("ara"); x.add_argument("--kaynak", choices=["openalex", "pubmed", "europepmc"], default="openalex"); x.add_argument("--sorgu", required=True); x.add_argument("--yil", type=int, nargs=2, required=True)
    x.add_argument("--en-cok", type=int, default=500); x.add_argument("--cikti", type=Path, required=True)
    x = alt.add_parser("atif"); x.add_argument("--dahil", type=Path, required=True); x.add_argument("--cikti", type=Path, required=True); x.add_argument("--en-cok", type=int, default=2000)
    x = alt.add_parser("al"); x.add_argument("girdi", type=Path, nargs="+"); x.add_argument("--mevcut", type=Path); x.add_argument("--cikti", type=Path, required=True)
    x = alt.add_parser("parti"); x.add_argument("--cikti", type=Path, required=True)
    x.add_argument("--adet", type=int, default=25); x.add_argument("--deneme", type=int)
    y = alt.add_parser("birlestir"); y.add_argument("--klasor", type=Path, required=True); y.add_argument("--tam-metin", type=Path)
    q = alt.add_parser("ornek"); q.add_argument("--kayitlar", type=Path, required=True); q.add_argument("--eleme", type=Path, required=True); q.add_argument("--cikti", type=Path, required=True)
    q.add_argument("--haric", type=int, default=150); q.add_argument("--ileri", type=int, default=50); q.add_argument("--tohum", type=int, default=2026)
    q = alt.add_parser("dogruluk"); q.add_argument("--eleme", type=Path, required=True); q.add_argument("--klasor", type=Path, required=True)
    t = alt.add_parser("tablo")
    for ad in ("--alanlar", "--calismalar", "--klasor"):
        t.add_argument(ad, type=Path, required=True)
    for z in (x, y):
        z.add_argument("--kayitlar", type=Path, required=True); z.add_argument("--olcut", type=Path, required=True)
    a = p.parse_args()
    try:
        return {"ara": ara, "atif": atif, "al": al, "parti": parti, "birlestir": birlestir, "tablo": tablo, "ornek": ornek, "dogruluk": dogruluk}[a.is_](a) or 0
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, ImportError) as e:
        print("HATA:", e); return 2


if __name__ == "__main__":
    sys.exit(main())
