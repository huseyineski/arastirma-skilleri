"""Türkiye kaynaklarında arama. Yalnızca arama terimleri dışarı gider.
python tr_ara.py tez "öğretmen tükenmişli" "teacher burnout" [--tur doktora] [--yil 2015 2026] [--alan tumu] [--en-cok 50] [--ayrinti 5] [--cikti tez.md]
    YÖK Ulusal Tez Merkezi. Resmî arama servisi yoktur: sorgu üçüncü taraf bir aktarıcıdan (yoktezmcp.fastmcp.app) geçer.
    Her tırnaklı ifade ayrı aranır, sonuçlar tekilleştirilir. Kısıtlı ve hazırlanmakta olan tezler de gelir.
    Sonek değişimi için kökü yaz: "tükenmişliği" değil "tükenmişli". "a+b" iki terimi birlikte arar.
    --dal 1544 131: yalnızca bu anabilim dallarının tezleri (--alan baslik veya anahtar; ifade verilmezse dalın bütün tezleri)
python tr_ara.py tezdal "eğitim yönetimi" ["bilişim" ...]
    Adında bu sözcük geçen anabilim dalları ve kodları (--dal için).
python tr_ara.py tezoku <tez ayrıntı adresi> [--sayfa 1-20 45-60] [--bul "örneklem" "evren"] [--klasor kanit/tezler]
    Erişime açık tezin metnini PDF sayfası sayfasına okur ve klasöre kaydeder; kayıtlı sayfa yeniden indirilmez. Çağrı başına en çok 60 sayfa.
    --bul: kayıtlı sayfalarda sözcüğün geçtiği yerler. Çıkış kodu 3: tez kapalı veya metin katmanı yok.
python tr_ara.py tezkunye <tez ayrıntı adresi> [...] [--dil tr|en] [--json] [--cikti kunye.md]
    APA 7 tez künyesi, YÖK kaydındaki bilgilerden; --json kaynaklar.json biçiminde kayıt verir.
python tr_ara.py yayin "öğretmen tükenmişliği" [--en-cok 30] [--sirala ilgi|yeni|atif] [--cikti trdizin.md]
    TR Dizin'de yayın arar.
python tr_ara.py dergi "Eğitim ve Bilim" | 1300-1337
    Derginin TR Dizin'de o anki durumu.
python tr_ara.py dergiparkara '"öğretmen tükenmişliği"' 'başlık:(tükenmişlik VE öğretmen)' [--yil 2018 2026] [--alan tumu|baslik|ozet|anahtar] [--sirala ilgi|yeni|atif] [--en-cok 48] [--cikti dp.md]
    DergiPark'ta makale arar (sitenin yapay zekâ yardımcıları için açtığı arama servisi, https://dergipark.org.tr/llms.txt).
    VE, VEYA, DEĞİL büyük harfle; "tam ifade"; eğit* ; etiketler: başlık: özet: anahtar: dergi: dizin:"TR Dizin" tür:derleme
python tr_ara.py dergipark https://dergipark.org.tr/tr/pub/dergi/article/123 [...] 
    Makale sayfasından künye; kaynaklar.json biçiminde kayıt verir."""
import argparse, datetime, html, html.parser, json, re, shutil, ssl, subprocess, sys, time, unicodedata
import urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
UA = "literature-search/1.0"
TEZ = "https://yoktezmcp.fastmcp.app/mcp"
TUR = {"hepsi": "0", "yukseklisans": "1", "doktora": "2", "tipta": "3", "sanatta": "4"}
ALAN = {"tumu": "7", "baslik": "1", "yazar": "2", "danisman": "3", "konu": "4", "anahtar": "5", "ozet": "6"}


def curl(url):
    """Python bazı sunucuların sertifika zincirini kuramıyor; curl aynı denetimi kendi sertifika deposuyla yapar."""
    c = shutil.which("curl")
    if not c:
        raise OSError("sertifika zinciri kurulamadı ve curl yok")
    r = subprocess.run([c, "-sS", "-f", "-L", "-m", "40", "-A", UA, "--", url], capture_output=True)
    if r.returncode:
        raise OSError("curl: " + r.stderr.decode("utf-8", "replace").strip()[:200])
    return r.stdout


def indir(url, veri=None, baslik=None):
    for deneme in range(3):
        try:
            q = urllib.request.Request(url, data=veri, headers={"User-Agent": UA, **(baslik or {})})
            with urllib.request.urlopen(q, timeout=60) as y:
                return y.read(), y.headers
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or deneme == 2:
                raise OSError(f"HTTP {e.code}")
        except urllib.error.URLError as e:
            if isinstance(e.reason, ssl.SSLCertVerificationError) and veri is None:
                return curl(url), {}
            if deneme == 2:
                raise OSError(str(e.reason))
        time.sleep(2 * (deneme + 1))


# --- YÖK Tez
class Tez:
    def __init__(self):
        self.b = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        _, h = self.gonder("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                          "clientInfo": {"name": "literature-search", "version": "1"}})
        if h.get("mcp-session-id"):
            self.b["Mcp-Session-Id"] = h["mcp-session-id"]

    def gonder(self, yontem, p):
        v = json.dumps({"jsonrpc": "2.0", "id": 1, "method": yontem, "params": p}).encode()
        g, h = indir(TEZ, v, self.b)
        m = g.decode("utf-8")
        d = json.loads(m) if m.lstrip().startswith("{") else next(
            json.loads(s[5:]) for s in m.splitlines() if s.startswith("data:") and '"id"' in s)
        if "error" in d:
            raise OSError(str(d["error"])[:300])
        return d["result"], h

    def cagir(self, arac, **a):
        r, _ = self.gonder("tools/call", {"name": arac, "arguments": a})
        d = r.get("structuredContent") or json.loads(r["content"][0]["text"])
        if str(d.get("error_message") or "").startswith(("No theses found", "No department names")):
            return {"theses": [], "matches": [], "total_results_found": 0, "total_pages": 0, "total_matches": 0}
        if r.get("isError") or d.get("error_message"):
            raise OSError(str(d.get("error_message") or r)[:300])
        return d


def kucuk(s):
    return (s or "").replace("İ", "i").replace("I", "ı").lower()


KISALTMA = {"TOBB", "TED", "MEF", "KTO", "FMV", "ODTÜ", "İTÜ"}


def adyaz(s):
    """YÖK adları büyük harfle verir: ZONGULDAK BÜLENT ECEVİT ÜNİVERSİTESİ -> Zonguldak Bülent Ecevit Üniversitesi"""
    def bir(m):
        w = m.group()
        if w in KISALTMA:
            return w
        k = kucuk(w)
        return k if k in ("ve", "ile") else {"i": "İ", "ı": "I"}.get(k[0], k[0].upper()) + k[1:]
    return re.sub(r"[^\W\d_]+", bir, re.sub(r"\s+", " ", s or "").strip())


TEZ_TR = {"yüksek lisans": "Yüksek lisans tezi", "doktora": "Doktora tezi", "tıpta uzmanlık": "Tıpta uzmanlık tezi",
          "sanatta yeterlik": "Sanatta yeterlik tezi", "diş hekimliği uzmanlık": "Diş hekimliği uzmanlık tezi"}
TEZ_EN = {"yüksek lisans": "Master's thesis", "doktora": "Doctoral dissertation", "tıpta uzmanlık": "Medical specialty thesis",
          "sanatta yeterlik": "Proficiency in art thesis", "diş hekimliği uzmanlık": "Dental specialty thesis"}


def adres(u):
    q = urllib.parse.urlparse(u)
    if q.scheme != "https" or q.hostname != "tez.yok.gov.tr" or "kayitNo=" not in q.query:
        raise ValueError("https://tez.yok.gov.tr/UlusalTezMerkezi/tezBilgiDetay.jsp?kayitNo=...&tezNo=... adresi bekleniyor (tez aramasının verdiği bağlantı): " + u)
    return u


def tezkayit(t, u):
    """Ayrıntı yanıtı başlık ve yazarı yalnızca hazır atıf metinlerinde verir; alanlar oradan ayrılır."""
    d = t.cagir("get_yok_tez_thesis_details", detail_page_url=adres(u))
    duz_ = lambda s: re.sub(r"\s+", " ", html.unescape(s or "")).strip()
    apa, mla = duz_(d.get("citation_apa")), duz_(d.get("citation_mla"))
    m = re.match(r"(?P<y>.+?) \((?P<yil>\d{4})\)\. <i>(?P<b>.+)</i>(?: \(Tez No\. (?P<no>\d+)\))? \[(?P<tur>[^,\]]+), (?P<uni>.+)\]\. Ulusal Tez Merkezi", apa)
    if not m:  # tez no verilmemiş kayıt: [Yayımlanmamış ... tezi]. ÜNİVERSİTE.
        m = re.match(r"(?P<y>.+?) \((?P<yil>\d{4})\)\. <i>(?P<b>.+)</i>(?P<no>) \[Yayımlanmamış (?P<tur>[^,\]]+)\]\. (?P<uni>.+?)\.?$", apa)
    if not m:
        raise OSError("YÖK kaydının künyesi çözülemedi: " + (apa[:200] or "boş"))
    ad = mla.split(". <i>")[0] if ". <i>" in mla else m["y"]
    if "," not in ad:
        raise OSError("yazarın adı ve soyadı ayrılamadı: " + ad)
    soy, on = [adyaz(x) for x in ad.split(",", 1)]
    return {"baslik": m["b"], "soyad": soy, "ad": on, "yil": int(m["yil"]), "no": m["no"] if (m["no"] or "0") != "0" else "", "tur": re.sub(r" tezi$", "", kucuk(m["tur"])),
            "uni": adyaz(m["uni"]), "yer": adyaz(d.get("location_full")), "url": u, "danisman": adyaz(d.get("advisor")), "ozet": duz_(d.get("abstract_tr") or d.get("abstract_en"))}


def tezapa(k, dil="tr"):
    bas = " ".join(x[0] + "." for x in re.split(r"[\s-]+", k["ad"]) if x)
    b = k["baslik"].rstrip(". ")
    tur = (TEZ_EN if dil == "en" else TEZ_TR).get(k["tur"]) or k["tur"][:1].upper() + k["tur"][1:] + (" tezi" if dil == "tr" else " thesis")
    no = f" ({'Publication' if dil == 'en' else 'Yayın'} No. {k['no']})" if k["no"] else ""
    if not k["no"]:
        tur = "Unpublished " + tur[:1].lower() + tur[1:] if dil == "en" and not tur.startswith("Master") else "Unpublished master's thesis" if dil == "en" else "Yayımlanmamış " + tur[:1].lower() + tur[1:]
        return f"{k['soyad']}, {bas} ({k['yil']}). *{b}* [{tur}]. {k['uni']}."
    return f"{k['soyad']}, {bas} ({k['yil']}). *{b}*{no} [{tur}, {k['uni']}]. " + ("YÖK National Thesis Center." if dil == "en" else "YÖK Ulusal Tez Merkezi.")


def tezuyari(k):
    u = []
    if not k["no"]:
        u.append("tez no yok: tez hazırlanıyor veya onaylanmamış, bu künyeyle kaynak gösterme")
    h = [c for c in k["baslik"] if c.isalpha()]
    if h and sum(c == c.upper() for c in h) > len(h) * 0.7:
        u.append("başlık YÖK'te büyük harfle yazılmış; yalnızca ilk harf ve özel adlar büyük kalacak biçimde düzeltin")
    if len(k["soyad"].split()) > 1 or len(k["ad"].split()) > 1:
        u.append("birden çok ad veya soyad var; soyadı tezin kapağından denetleyin")
    if k["yil"] > datetime.date.today().year:
        u.append(f"yıl gelecekte görünüyor ({k['yil']})")
    return u


def tezkunye(a):
    t, s, cik, kod = Tez(), [f"# YÖK kaydından tez künyeleri ({datetime.date.today()})", ""], [], 0
    for u in a.ifade:
        try:
            k = tezkayit(t, u)
        except (OSError, ValueError) as e:
            kod = 1; print(f"HATA {u}: {e}", file=sys.stderr); s.append(f"- **ALINAMADI** ({e}): {u}"); continue
        s += [f"- {tezapa(k, a.dil)}", f"  Kayıt: {u}"] + [f"  UYARI: {x}" for x in tezuyari(k)]
        for x in tezuyari(k) if a.json else []:
            print(f"UYARI {k['soyad']} {k['yil']}: {x}", file=sys.stderr)
        soy = unicodedata.normalize("NFKD", k["soyad"].replace("ı", "i").replace("İ", "I")).lower()
        cik.append({"id": re.sub(r"[^a-z]", "", soy) + str(k["yil"]), "tur": "tez", "baslik": k["baslik"], "yazarlar": [f"{k['soyad']}, {k['ad']}"], "yil": k["yil"],
                    "dergi": "", "doi": "", "url": u, "tez_no": k["no"], "tez_turu": k["tur"], "universite": k["uni"], "kunye": tezapa(k, a.dil), "okunan": "ozet", "kanit": "", "ozet_metni": k["ozet"]})
    if not a.json and a.dil == "tr":
        s += ["", "Erişime kapalı tezde Türkçe APA 7 kalıbı: `Soyad, A. (Yıl). *Başlık* [Yayımlanmamış yüksek lisans tezi]. Üniversite.`"]
    yaz([json.dumps(cik, ensure_ascii=False, indent=1)] if a.json else s, a.cikti)
    return kod


def tezdal(a):
    t, s, kod = Tez(), [f"# Anabilim dalları ({datetime.date.today()})", ""], 0
    for q in a.ifade:
        try:
            d = t.cagir("list_yok_tez_anabilim_dali", keyword=q, max_results=200)
        except OSError as e:
            kod = 1; s.append(f"## `{q}`: **HATA, aranamadı** ({e})"); continue
        s += [f"## `{q}`: {d.get('total_matches')} anabilim dalı", ""] + [f"- {x['code']}: {adyaz(x['name'])}" for x in d["matches"]] + [""]
    s.append("Aynı dal farklı adlarla kayıtlı olabilir: ilgili kodların hepsini `--dal` ile birlikte verin (en çok 15).")
    yaz(s, a.cikti)
    return kod


def araliklar(l):
    c = []
    for x in l:
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", x)
        if not m or int(m[1]) < 1 or int(m[2] or m[1]) < int(m[1]):
            raise ValueError(f"sayfa aralığı 12 veya 40-55 biçiminde olmalı: {x}")
        c += range(int(m[1]), min(int(m[2] or m[1]), 3000) + 1)
    return sorted(set(c))


def tezoku(a):
    if len(a.ifade) != 1:
        raise ValueError("tezoku bir seferde tek tez okur")
    u = adres(a.ifade[0])
    kl = a.klasor / re.sub(r"[^\w-]", "", urllib.parse.parse_qs(urllib.parse.urlparse(u).query)["kayitNo"][0])
    bilgi = kl / "bilgi.json"
    b = json.loads(bilgi.read_text(encoding="utf-8")) if bilgi.exists() else {}
    dosya = lambda n: kl / f"s{n:04d}.txt"
    ist = araliklar(a.sayfa or ([] if a.bul else ["1-20"]))
    eksik, hata = [n for n in ist if not dosya(n).exists() and n <= b.get("toplam", 10**6)], []
    if len(eksik) > 60:
        raise ValueError(f"{len(eksik)} yeni sayfa istendi, sınır 60. Önce içindekiler sayfasına bakıp gereken bölümü seçin")
    if eksik:
        t = Tez()

        def al(n):
            for i in range(2):
                try:
                    return n, t.cagir("get_yok_tez_document_markdown", detail_page_url=u, page_number=n), ""
                except (OSError, StopIteration, ValueError) as e:
                    h = str(e) or type(e).__name__
                    if re.search("kısıtlan|izni bulunma|izinsiz|out of range", h):
                        break
                    time.sleep(3)
            return n, None, h
        ilk = al(eksik[0])
        if ilk[1] is None and re.search("kısıtlan|izni bulunma|izinsiz", ilk[2]):
            print(f"KAPALI: {ilk[2]}\nYalnızca özeti kullanılabilir; tam metin için yazarla veya üniversite kütüphanesiyle (TÜBESS) görüşülür.")
            return 3
        son = [ilk]
        if ilk[1]:
            kl.mkdir(parents=True, exist_ok=True)
            b = {"url": u, "pdf": ilk[1].get("retrieved_pdf_url"), "toplam": ilk[1]["total_pdf_pages"], "tarih": str(datetime.date.today())}
            bilgi.write_text(json.dumps(b, ensure_ascii=False), encoding="utf-8")
            with ThreadPoolExecutor(2) as h:
                son += h.map(al, [n for n in eksik[1:] if n <= b["toplam"]])
        for n, d, h in son:
            if d is None:
                hata.append(f"s. {n}: {h}")
            else:
                m = re.sub(r"[ \t]{2,}", " ", d.get("page_markdown_content") or "")
                dosya(n).write_text(re.sub(r"\n{2,}", "\n", m).strip(), encoding="utf-8")
    var = {int(f.stem[1:]): f.read_text(encoding="utf-8") for f in sorted(kl.glob("s*.txt"))}
    c = [f"# Tez metni: PDF {b.get('toplam', '?')} sayfa, kayıtlı {len(var)}", u, "",
         "Sayfa numaraları PDF sırasıdır; atıfta tezin üzerinde basılı sayfa numarasını kullanın.", ""] + [f"HATA {h}" for h in hata]
    gor = [n for n in ist if n in var] or sorted(var)
    bos = [n for n in gor if len(var[n]) < 40]
    if gor and len(bos) > len(gor) * 0.8:
        print(f"METIN_YOK: bakılan {len(gor)} sayfanın {len(bos)} tanesi boş; tez taranmış görüntü olabilir. Metin çıkarılamaz, PDF'i tarayıcıda açın: {b.get('pdf') or u}")
        return 3
    if a.bul:
        if not var:
            raise ValueError("kayıtlı sayfa yok; önce --sayfa ile okuyun")
        for q in a.bul:
            v = [(n, m.start()) for n, x in var.items() for m in list(re.finditer(re.escape(kucuk(q)), kucuk(x)))[:3]]
            c += [f"## `{q}`: {len({n for n, _ in v})} sayfada"] + [f"- PDF s. {n}: …{' '.join(var[n][max(0, i - 120):i + 200].split())}…" for n, i in v[:40]] + [""]
        c.append(f"Yalnızca kayıtlı {len(var)} sayfaya bakıldı.")
    else:
        for n in gor:
            c += [f"\n----- PDF s. {n} -----", var[n] or "(boş sayfa)"]
    yaz(c, a.cikti)
    return 1 if hata else 0


def tez(a):
    if not a.ifade and not a.dal:
        raise ValueError("arama ifadesi veya --dal gerekli")
    if a.dal and (a.alan not in ("baslik", "anahtar") or len(a.dal) > 15 or not all(x.isdigit() for x in a.dal)):
        raise ValueError("--dal en çok 15 sayısal kod alır ve --alan baslik veya anahtar ister (YÖK dal içinde özet araması yapmıyor)")
    t, hepsi, satir, hata = Tez(), {}, [], 0
    if a.dal:
        satir.append(f"- Anabilim dalı kodları: {', '.join(a.dal)}")
    for ifade in a.ifade or [""]:
        k = [x.strip() for x in ifade.split("+") if x.strip()][:3]
        p = {"thesis_type": TUR[a.tur], "permission_status": "0", "thesis_status": "0", "year_start": str(a.yil[0]), "year_end": str(a.yil[1])}
        if a.dal:
            arac = "search_yok_tez_by_anabilim_dali"
            if len(k) > 1:
                raise ValueError("--dal ile a+b birleştirilemez; ifadeleri ayrı ayrı verin")
            p["anabilim_dali_codes"] = a.dal
            if k:
                p["thesis_title" if a.alan == "baslik" else "index_terms"] = k[0]
        else:
            arac = "search_yok_tez_detailed"
            p.update(keyword=k[0], search_field=ALAN[a.alan])
            for i, x in enumerate(k[1:], 2):
                p[f"keyword_{i}"] = x
        n, sayfa, toplam = 0, 1, None
        try:
            while n < a.en_cok:
                d = t.cagir(arac, page=sayfa, results_per_page=min(50, a.en_cok), **p)
                toplam = d.get("total_results_found") or 0
                for x in d.get("theses") or []:
                    n += 1
                    if n > a.en_cok:
                        break
                    an = x["thesis_no"] if x["thesis_no"] not in ("0", "", None) else x["detail_page_url"]
                    hepsi.setdefault(an, {**x, "sorgu": []})["sorgu"].append(ifade)
                if not d.get("theses") or sayfa >= (d.get("total_pages") or 1):
                    break
                sayfa += 1
            satir.append(f"- `{ifade or 'bütün tezler'}`: {toplam} tez, {min(n, a.en_cok)} tanesi alındı")
        except OSError as e:
            hata += 1
            satir.append(f"- `{ifade}`: **HATA, aranamadı** ({e})")
    l = sorted(hepsi.values(), key=lambda x: (-len(x["sorgu"]), -int(x.get("year") or 0)))
    s = [f"# YÖK Tez araması ({datetime.date.today()})", "", f"Alan: {a.alan}, tür: {a.tur}, yıl: {a.yil[0] or 'sınırsız'}-{a.yil[1] or 'sınırsız'}", *satir, "",
         f"Tekil sonuç: {len(l)}. Tez no 0 olanlar hazırlanmakta olan tezlerdir.", "",
         "| Tez no | Yıl | Tür | Üniversite | Başlık | Yazar |", "|---|---|---|---|---|---|"]
    for x in l:
        b = x["title"] + (f" / {x['title_translated']}" if x.get("title_translated") and x["title_translated"] != x["title"] else "")
        no = x["thesis_no"] if x["thesis_no"] != "0" else "hazırlanıyor"
        s.append(f"| [{no}]({x['detail_page_url']}) | {x['year']} | {x['thesis_type']} | {x['university_info']} | {b.replace('|', '/')} | {x['author']} |")
    for x in l[:a.ayrinti]:
        try:
            d = t.cagir("get_yok_tez_thesis_details", detail_page_url=x["detail_page_url"])
            s += ["", f"## {x['thesis_no']}: {x['title']}", "", f"- ayrıntı adresi (tezoku ve tezkunye için): {x['detail_page_url']}"]
            s += [html.unescape(f"- {k}: {v}") for k, v in d.items() if v and isinstance(v, (str, list)) and not re.search("citation|url|key|encrypted|error", k)]
        except OSError as e:
            s += ["", f"## {x['thesis_no']}: ayrıntı alınamadı ({e})"]
    yaz(s, a.cikti)
    return 1 if hata else 0


# --- TR Dizin
def trdizin(tur, q, sira="relevance-DESC", sayfa=1):
    # order verilmezse sunucu hata döndürüyor
    u = f"https://search.trdizin.gov.tr/api/defaultSearch/{tur}/?" + urllib.parse.urlencode({"q": q, "order": sira, "page": sayfa})
    g, _ = indir(u, baslik={"Accept": "application/json"})
    d = json.loads(g.decode("utf-8"))
    if "hits" not in d:
        raise OSError("TR Dizin sorguyu işleyemedi: " + str(d.get("error"))[:200])
    t = d["hits"].get("total")
    return [h["_source"] for h in d["hits"]["hits"]], (t.get("value") if isinstance(t, dict) else t) or 0


def duz(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(str(s or "")))).strip()


def yayin(a):
    sira = {"ilgi": "relevance-DESC", "yeni": "publicationYear-DESC", "atif": "orderCitationCount-DESC"}[a.sirala]
    s = [f"# TR Dizin araması ({datetime.date.today()})"]
    for q in a.ifade:
        l, sayfa = [], 1
        while len(l) < a.en_cok:
            x, toplam = trdizin("publication", q, sira, sayfa)
            l += x
            if len(x) < 10:
                break
            sayfa += 1
        s += ["", f"## `{q}`: {toplam} yayın, {len(l[:a.en_cok])} tanesi aşağıda", ""]
        for x in l[:a.en_cok]:
            ad = [y.get("inPublicationName") for y in x.get("authors") or [] if y.get("inPublicationName")]
            o = next((duz(y.get("abstract")) for y in x.get("abstracts") or [] if isinstance(y, dict) and y.get("abstract")), "")
            b = next((duz(y.get("title")) for y in x.get("abstracts") or [] if isinstance(y, dict) and y.get("title")), "") or duz(x.get("orderTitle"))
            s.append(f"- **{b}** — {', '.join(ad[:4]) or '?'}{' vd.' if len(ad) > 4 else ''} ({x.get('publicationYear')}), "
                     f"{(x.get('journal') or {}).get('name')}. DOI: {x.get('doi') or 'YOK'}. TR Dizin no: {x.get('id')}")
            if o:
                s.append("  Özet: " + o[:500] + ("…" if len(o) > 500 else ""))
    yaz(s, a.cikti)


def durum(s):
    """isActive tek başına güvenilmez: kapsanan son yıldan sonra reddedilmiş dergi de 'aktif' görünebilir."""
    y = sorted({int(i["year"]) for i in s.get("journalYear") or [] if i.get("year")})
    r = sorted({int(i["year"]) for i in s.get("rejectYearList") or [] if isinstance(i, dict) and i.get("year")})
    if r and (not y or r[-1] > y[-1]):
        k = f"DİZİNDE DEĞİL: {'kapsam ' + str(y[-1]) + ' yılında bitmiş, ' if y else ''}ret yılları {r}"
    elif s.get("isActive") and y:
        k = f"DİZİNDE: kapsanan yıllar {y[0]}-{y[-1]}"
        if y[-1] < datetime.date.today().year - 1:
            k = f"BELİRSİZ: kayıt etkin ama kapsanan son yıl {y[-1]}; dergiden sorun"
    else:
        k = "DİZİNDE DEĞİL: kayıt etkin değil" + (f", son kapsanan yıl {y[-1]}" if y else "")
    ara = [i for i in range(y[0], y[-1]) if i not in y] if y else []
    return k + (f"; arada kapsanmayan yıllar {ara}" if ara else "")


def dergi(a):
    s = [f"# TR Dizin dergi durumu ({datetime.date.today()})", ""]
    for q in a.ifade:
        l, _ = trdizin("journal", q)
        if re.fullmatch(r"\d{4}-?\d{3}[\dXx]", q.strip()):
            n = re.sub(r"\W", "", q).upper()
            l = [x for x in l if n in {re.sub(r"\W", "", str(x.get(k) or "")).upper() for k in ("issn", "eissn")}]
        s.append(f"## {q}" + ("" if l else ": kayıt bulunamadı. Başka adla veya ISSN ile deneyin"))
        for x in l[:5]:
            ad = x.get("name") or x.get("title")
            ad = ad[0] if isinstance(ad, list) and ad else ad or x.get("orderTitle")
            s.append(f"- **{ad}** (ISSN {x.get('issn') or '-'}, e-ISSN {x.get('eissn') or '-'}): {durum(x)}")
    s += ["", "Aynı adlı dergi olabilir: ISSN'yi derginin sitesinden denetleyin."]
    yaz(s, a.cikti)


# --- DergiPark
class Meta(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(); self.m = {}

    def handle_starttag(self, t, a):
        d = dict(a)
        if t == "meta" and (d.get("name") or d.get("property")) and d.get("content"):
            self.m.setdefault((d.get("name") or d.get("property")).lower(), []).append(d["content"].strip())


def dergipark(a):
    cik, kod = [], 0
    for u in a.ifade:
        p = urllib.parse.urlparse(u)
        if p.scheme != "https" or p.hostname not in ("dergipark.org.tr", "www.dergipark.org.tr") or "/article/" not in p.path:
            sys.exit("HATA: https://dergipark.org.tr/... makale adresi bekleniyor: " + u)
        try:
            m = Meta(); m.feed(indir(u)[0].decode("utf-8", "replace"))
        except OSError as e:
            print(f"ERISIM_HATASI {u}: {e}", file=sys.stderr); kod = 1; continue
        g = lambda k: (m.m.get("citation_" + k) or [""])[0]
        if not g("title"):
            print(f"KUNYE_YOK {u}: sayfada künye etiketi yok, tarayıcıda açın", file=sys.stderr); kod = 1; continue
        y = m.m.get("citation_author") or []
        yil = re.search(r"\d{4}", g("publication_date") or g("date"))
        soy = unicodedata.normalize("NFKD", (y[0].split(",")[0] if y and "," in y[0] else (y[0].split()[-1] if y else "anon")).replace("ı", "i").replace("İ", "I"))
        cik.append({"id": re.sub(r"[^a-z]", "", soy.lower()) + (yil.group() if yil else ""), "baslik": g("title"), "yazarlar": y,
                    "yil": int(yil.group()) if yil else None, "dergi": g("journal_title"), "cilt": g("volume"), "sayi": g("issue"),
                    "sayfa": "-".join(x for x in (g("firstpage"), g("lastpage")) if x), "doi": g("doi").replace("https://doi.org/", ""),
                    "url": u, "pdf": urllib.parse.urljoin(u, g("pdf_url")) if g("pdf_url") else "", "okunan": "ozet", "kanit": "", "ozet_metni": g("abstract")})
    yaz([json.dumps(cik, ensure_ascii=False, indent=1)], a.cikti)
    return kod


def dergiparkara(a):
    alan = {"tumu": "all", "baslik": "title", "ozet": "abstract", "anahtar": "keyword"}[a.alan]
    sira = {"ilgi": "relevance", "yeni": "date_desc", "atif": "cited_desc"}[a.sirala]
    metin = lambda p: duz("".join(x.get("text", "") for x in p)) if isinstance(p, list) else duz(p)
    c = [f"# DergiPark araması ({datetime.date.today()})", "", "Özetler kısaltılmıştır; tam özet ve künye için makale adresini `dergipark` komutuna verin. DergiPark'ta olmak TR Dizin'de olmak değildir."]
    ilk = True
    for q in a.ifade:
        l, sayfa, toplam, uyari = [], 1, 0, []
        while len(l) < min(a.en_cok, 200):
            if not ilk:
                time.sleep(2.2)  # Sitenin kuralı: en çok iki saniyede bir istek
            ilk = False
            p = {"q": q, "field": alan, "sortBy": sira, "page": sayfa}
            if a.yil:
                p.update(year_from=a.yil[0], year_to=a.yil[1])
            u = "https://dergipark.org.tr/tr/search/api/article?" + urllib.parse.urlencode(p)
            for deneme in range(3):
                try:
                    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA + " (AI assistant acting for a user)", "Accept": "application/json"}), timeout=60) as y:
                        ham = y.read()
                    break
                except urllib.error.HTTPError as e:
                    if e.code not in (429, 503) or deneme == 2:
                        raise OSError(f"DergiPark HTTP {e.code}")
                    s = e.headers.get("Retry-After") or ""
                    time.sleep(min(int(s) if s.isdigit() else 30, 120))
                except urllib.error.URLError as e:
                    if not isinstance(e.reason, ssl.SSLCertVerificationError):
                        raise OSError(str(e.reason))
                    ham = curl(u); break
            d = json.loads(ham.decode("utf-8"))
            if "hits" not in d:
                raise OSError(f"DergiPark beklenmeyen yanıt: {str(d)[:200]}")
            toplam, l = d["total"], l + d["hits"]
            uyari = [str(w) for w in d["query"].get("warnings") or []]
            n = d.get("notice") or {}
            if n.get("relaxed"):
                uyari.append(f"tam eşleşme yoktu, yazım hatasına göre gevşetilmiş sonuçlar gösteriliyor ({n.get('didYouMean')})")
            if not d["hits"] or sayfa >= d.get("pages", 1):
                break
            sayfa += 1
        l = l[:a.en_cok]
        c += ["", f"## `{q}`: {toplam} makale, {len(l)} tanesi aşağıda", ""] + [f"UYARI: {w}" for w in uyari]
        for x in l:
            ad = [duz(y.get("name")) for y in x.get("authors") or []]
            c.append(f"- **{metin(x.get('title'))}** — {', '.join(ad[:4]) or '?'}{' vd.' if len(ad) > 4 else ''} ({x.get('year')}), {(x.get('journal') or {}).get('title')}, "
                     f"{x.get('volume') or '-'}({x.get('number') or '-'}). {x.get('type')}. DOI: {x.get('doi') or 'YOK'}. https://dergipark.org.tr{str(x.get('url')).split('?')[0]}")
            o = " ".join(metin(e) for e in x.get("excerpts") or [])
            if o:
                c.append("  Özetten: " + o[:400])
    yaz(c, a.cikti)


def yaz(s, yol):
    m = "\n".join(s) + "\n"
    if yol:
        yol.parent.mkdir(parents=True, exist_ok=True); yol.write_text(m, encoding="utf-8"); print(f"Yazıldı: {yol}")
        print("\n".join(s[:12]) if not m.startswith("[") else "")
    else:
        print(m)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    alt = p.add_subparsers(dest="k", required=True)
    for ad in ("tez", "tezdal", "tezoku", "tezkunye", "yayin", "dergi", "dergipark", "dergiparkara"):
        x = alt.add_parser(ad); x.add_argument("ifade", nargs="*" if ad == "tez" else "+"); x.add_argument("--cikti", type=Path)
        if ad == "tez":
            x.add_argument("--tur", choices=TUR, default="hepsi"); x.add_argument("--alan", choices=ALAN, default="tumu")
            x.add_argument("--yil", type=int, nargs=2, default=[0, 0]); x.add_argument("--ayrinti", type=int, default=0)
            x.add_argument("--en-cok", type=int, default=50); x.add_argument("--dal", nargs="+", default=[])
        if ad == "tezoku":
            x.add_argument("--sayfa", nargs="+", default=[]); x.add_argument("--bul", nargs="+", default=[])
            x.add_argument("--klasor", type=Path, default=Path("kanit/tezler"))
        if ad == "tezkunye":
            x.add_argument("--dil", choices=["tr", "en"], default="tr"); x.add_argument("--json", action="store_true")
        if ad == "dergiparkara":
            x.add_argument("--yil", type=int, nargs=2); x.add_argument("--alan", choices=["tumu", "baslik", "ozet", "anahtar"], default="tumu")
            x.add_argument("--sirala", choices=["ilgi", "yeni", "atif"], default="ilgi"); x.add_argument("--en-cok", type=int, default=48)
        if ad == "yayin":
            x.add_argument("--sirala", choices=["ilgi", "yeni", "atif"], default="ilgi"); x.add_argument("--en-cok", type=int, default=30)
    a = p.parse_args()
    try:
        return globals()[a.k](a) or 0
    except (OSError, StopIteration, KeyError, json.JSONDecodeError) as e:
        print(f"ERISIM_HATASI: {e}. Sonuç yok demek değildir; sonra yeniden deneyin.", file=sys.stderr)
        return 1
    except ValueError as e:
        print(f"HATA: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
