"""Konuya göre dergi adaylarını bulur; SAGE hibrit dergileri ayrıca sorgular, SCIE/SSCI durumunu işler.
python dergi_bul.py --anahtar "teacher burnout" ["teacher stress" ...] [--yil 5] [--adet 15]
                    [--dizin dizin.json] [--cikti dergiler.md]
Dışarıya yalnızca --anahtar terimleri gider (OpenAlex). Makale metni gönderilmez.
veri/sage_premier_YYYY.xlsx : SAGE-ANKOS anlaşma listesi
veri/*SCIE*.csv, *SSCI*.csv : isteğe bağlı, Clarivate'ten indirilen dizin listeleri
dizin.json : elle denetim, {"0018-7208": {"dizinler": ["SCIE", "SSCI"], "tarih": "2026-12-26"}}
             Dergi Core Collection'da yoksa "dizinler": []
İsteğe bağlı ortam değişkeni: OPENALEX_API_KEY"""
import argparse, csv, datetime, json, math, os, re, sys, time, zipfile
import urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
VERI = Path(__file__).resolve().parent.parent / "veri"
SAGE = "P4310320017"  # OpenAlex yayıncı kimliği; IOS Press gibi alt yayıncılar soy zinciriyle gelir
N = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
BUGUN = datetime.date.today()


if not os.environ.get("OPENALEX_API_KEY"):
    try:  # Uygulama açıkken eklenen kullanıcı değişkeni; aynı işlemdeki diğer betikler de görür
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as _k:
            os.environ["OPENALEX_API_KEY"] = winreg.QueryValueEx(_k, "OPENALEX_API_KEY")[0].strip()
    except (ImportError, OSError):
        pass


def getir(yol, **p):
    baslik = {"User-Agent": "journal-finder/1.0"}
    if os.environ.get("OPENALEX_API_KEY"):
        baslik["Authorization"] = "Bearer " + os.environ["OPENALEX_API_KEY"]  # Adrese yazılmaz, hata iletisinde görünmez
    url = f"https://api.openalex.org/{yol}?" + urllib.parse.urlencode(p)
    for deneme in range(3):
        try:
            istek = urllib.request.Request(url, headers=baslik)
            with urllib.request.urlopen(istek, timeout=60) as y:
                return json.loads(y.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or deneme == 2:
                raise RuntimeError(f"OpenAlex HTTP {e.code}: " + e.read().decode("utf-8", "replace")[:300])
        except (OSError, ValueError) as e:
            if deneme == 2:
                raise RuntimeError(f"OpenAlex erişim hatası: {e}")
        time.sleep(3 * (deneme + 1))


def issn(x):
    x = re.sub(r"[^0-9X]", "", str(x or "").upper())
    return f"{x[:4]}-{x[4:]}" if len(x) == 8 else None


def xlsx_sayfalari(yol):
    with zipfile.ZipFile(yol) as z:
        adlar = z.namelist()
        ortak = []
        if "xl/sharedStrings.xml" in adlar:
            ortak = ["".join(t.text or "" for t in si.iter(N + "t"))
                     for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
        for s in sorted(a for a in adlar if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", a)):
            satirlar = []
            for r in ET.fromstring(z.read(s)).iter(N + "row"):
                d = {}
                for c in r.iter(N + "c"):
                    v = c.find(N + "v")
                    if c.get("t") == "inlineStr":
                        x = "".join(t.text or "" for t in c.iter(N + "t"))
                    else:
                        x = (v.text or "") if v is not None else ""
                        if c.get("t") == "s" and x:
                            x = ortak[int(x)]
                    d[re.match("[A-Z]+", c.get("r"))[0]] = x.strip()
                satirlar.append(d)
            yield satirlar


def sage_listesi():
    """ISSN -> (tür, alt disiplin). Tür: Hybrid, OA, Subscription ..."""
    dosyalar = sorted(VERI.glob("sage_premier_*.xlsx"))
    if not dosyalar:
        return {}, "SAGE anlaşma listesi yok (veri/sage_premier_YYYY.xlsx)"
    d = {}
    for satirlar in xlsx_sayfalari(dosyalar[-1]):
        sutun = {v: k for k, v in (satirlar[0] if satirlar else {}).items()}
        if "ISSN" not in sutun or "Journal Type" not in sutun:
            continue
        for r in satirlar[1:]:
            for k in ("ISSN", "EISSN"):
                i = issn(r.get(sutun.get(k)))
                if i:
                    d.setdefault(i, (r.get(sutun["Journal Type"], ""), r.get(sutun.get("Sub Discipline"), "")))
    if not d:
        return {}, f"{dosyalar[-1].name} okunamadı, sütun adları değişmiş olabilir"
    yil = re.search(r"\d{4}", dosyalar[-1].name)
    eski = yil and int(yil[0]) < BUGUN.year
    return d, f"{dosyalar[-1].name}" + (" — ESKİ, bu yılın listesini alın" if eski else "")


def wos_listeleri():
    """Dizin -> {ISSN: kategori}. Her dizin için en yeni dosya kullanılır."""
    d, notlar = {}, []
    for dizin in ("SCIE", "SSCI"):
        dosyalar = sorted((f for f in VERI.glob("*.csv") if dizin in f.name.upper()),
                          key=lambda f: f.stat().st_mtime)
        if not dosyalar:
            continue
        f = dosyalar[-1]
        try:
            metin = f.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            metin = f.read_text(encoding="cp1252", errors="replace")
        kayit = {}
        for r in csv.DictReader(metin.splitlines()):
            r = {(k or "").strip().lower(): v for k, v in r.items()}
            for k in ("issn", "eissn"):
                i = issn(r.get(k))
                if i:
                    kayit[i] = str(r.get("web of science categories") or "").strip()
        if not kayit:
            notlar.append(f"{f.name}: ISSN sütunu okunamadı, kullanılmadı")
            continue
        d[dizin] = kayit
        gun = (BUGUN - datetime.date.fromtimestamp(f.stat().st_mtime)).days
        notlar.append(f"{f.name} ({len(kayit)} ISSN" + (f", {gun} günlük, yenileyin)" if gun > 60 else ")"))
    return d, notlar


def adaylar(anahtarlar, yil, sage):
    """Terimleri başlık ve özette geçen makaleleri dergiye göre sayar."""
    def sor(a):
        f = (f"title_and_abstract.search:{a.replace(',', ' ').replace(':', ' ').replace('|', ' ')},"
             f"from_publication_date:{BUGUN.year - yil}-01-01,"
             "type:article|review,primary_location.source.type:journal")
        if sage:
            f += f",primary_location.source.host_organization_lineage:{SAGE}"
        return getir("works", filter=f, group_by="primary_location.source.id", per_page=200)["group_by"]

    say = {}
    with ThreadPoolExecutor(4) as havuz:
        sonuclar = list(havuz.map(sor, anahtarlar))
    for gruplar in sonuclar:
        for g in gruplar:
            sid = str(g["key"]).rsplit("/", 1)[-1]
            if sid.startswith("S"):
                # Terimler örtüşebilir; toplamak yerine en yüksek sayı alınır
                say[sid] = max(say.get(sid, 0), g["count"])
    return say


def kaynak_bilgisi(idler):
    def sor(i):
        return getir("sources", filter="ids.openalex:" + "|".join(idler[i:i + 50]), per_page=50)["results"]

    with ThreadPoolExecutor(4) as havuz:
        return {s["id"].rsplit("/", 1)[-1]: s
                for grup in havuz.map(sor, range(0, len(idler), 50)) for s in grup}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--anahtar", nargs="+", required=True)
    p.add_argument("--yil", type=int, default=5)
    p.add_argument("--adet", type=int, default=15)
    p.add_argument("--dizin", type=Path)
    p.add_argument("--cikti", type=Path)
    a = p.parse_args()
    try:
        sage, sage_not = sage_listesi()
        wos, wos_not = wos_listeleri()
        elle = {}
        if a.dizin and a.dizin.is_file():
            for k, v in json.loads(a.dizin.read_text(encoding="utf-8-sig")).items():
                if not issn(k) or not isinstance(v.get("dizinler"), list):
                    raise ValueError(f"dizin.json kaydı hatalı: {k}")
                elle[issn(k)] = v
        genel = adaylar(a.anahtar, a.yil, False)
        ozel = adaylar(a.anahtar, a.yil, True)
        say = {**genel, **ozel}
        bilgi = kaynak_bilgisi(list(say))
    except (RuntimeError, OSError, ValueError, AttributeError, zipfile.BadZipFile) as e:
        print("HATA:", e); return 1

    dergiler = []
    for sid, n in say.items():
        s = bilgi.get(sid)
        if not s or (s.get("last_publication_year") or 0) < BUGUN.year - 1 or s.get("is_suspected_hijacked"):
            continue
        no = [i for i in map(issn, s.get("issn") or []) if i]
        if not no:
            continue
        toplam = sum(c["works_count"] for c in s.get("counts_by_year") or [] if c["year"] >= BUGUN.year - a.yil)
        soy = str(s.get("host_organization_lineage") or "")
        kayit = next((sage[i] for i in no if i in sage), None)
        if kayit:
            tur = {"Hybrid": "hibrit", "OA": "gold", "Subscription": "abonelik"}.get(kayit[0], kayit[0] or "?")
        elif s.get("is_oa") or s.get("is_in_doaj"):
            tur = "gold"
        else:
            # OpenAlex hibrit ile saf aboneliği ayırmaz; APC varsa hibrit olması olasıdır
            tur = "hibrit?" if s.get("apc_usd") else "abonelik?"
        dizin = kategori = None
        e = next((elle[i] for i in no if i in elle), None)
        if e:
            dizin = [str(x).upper() for x in e["dizinler"]]
            kaynak = "MJL " + str(e.get("tarih", ""))
        elif wos:
            dizin = [k for k, v in wos.items() if any(i in v for i in no)]
            kategori = next((v[i] for v in wos.values() for i in no if v.get(i)), None)
            kaynak = "liste"
            if not dizin and len(wos) < 2:
                dizin = None  # Tek liste varken "yok" denemez
        dergiler.append({
            "ad": s["display_name"], "issn": no, "yayinci": s.get("host_organization_name") or "?",
            "sage": SAGE in soy or bool(kayit), "anlasma": bool(kayit and kayit[0] == "Hybrid"), "tur": tur,
            "cekirdek": bool(s.get("is_core")), "dizin": dizin, "dizin_kaynagi": kaynak if dizin is not None else None,
            "kategori": kategori or (kayit[1] if kayit else ""),
            "konu_makale": n, "toplam_makale": toplam,
            "oran": 100 * n / toplam if toplam else 0,
            # Yalnız sayı dev dergileri, yalnız oran çok küçük dergileri öne çıkarır
            "puan": n / math.sqrt(max(toplam, 25)),
            "atif": (s.get("summary_stats") or {}).get("2yr_mean_citedness") or 0,
            "apc": s.get("apc_usd"), "adres": s.get("homepage_url") or ""})
    # Dizini bilinmeyenlerde CWTS çekirdek listesi yalnızca denetim sırasını belirler, dizin kanıtı değildir
    dergiler.sort(key=lambda d: (d["dizin"] is None and not d["cekirdek"], -d["puan"]))

    def uygun(d):
        return d["dizin"] is None or bool({"SCIE", "SSCI"} & set(d["dizin"]))

    def tablo(liste):
        s = ["| Dergi | Yayıncı | SCIE/SSCI | Erişim | Konuda makale | Payı | OpenAlex 2 yıl atıf ort. | Liste APC (USD) | ISSN |",
             "|---|---|---|---|---|---|---|---|---|"]
        for d in liste:
            if d["dizin"] is None:
                w = f"DENETLENMEDİ [sorgula](https://mjl.clarivate.com/search-results?issn={d['issn'][0]}&hide_exact_match_fl=true)"
            else:
                w = f"{', '.join(d['dizin'])} ({d['dizin_kaynagi'].strip()})"
            ad = d["ad"].replace("|", "/")
            s.append(f"| {f'[{ad}]({d['adres']})' if d['adres'] else ad} | {d['yayinci'].replace('|', '/')} | {w} | "
                     f"{d['tur']}{', SAGE-ANKOS' if d['anlasma'] else ''} | {d['konu_makale']} | %{d['oran']:.1f} | "
                     f"{d['atif']:.1f} | {d['apc'] or '-'} | {', '.join(d['issn'][:2])} |")
        return s

    sage_hibrit = [d for d in dergiler if d["sage"] and d["tur"].startswith("hibrit")]
    diger = [d for d in dergiler if d not in sage_hibrit]
    elenen = [d["ad"] for d in dergiler if not uygun(d)]
    bekleyen = sum(d["dizin"] is None for l in (sage_hibrit, diger) for d in [x for x in l if uygun(x)][:a.adet])
    c = [f"# Dergi adayları ({BUGUN})", "", f"Terimler: {'; '.join(a.anahtar)} — son {a.yil} yıl",
         f"SAGE listesi: {sage_not}", f"WoS listeleri: {'; '.join(wos_not) or 'yok'}",
         f"Tabloda dizini denetlenmemiş dergi: {bekleyen}", "",
         "## SAGE hibrit dergiler", "", *tablo([d for d in sage_hibrit if uygun(d)][:a.adet]), "",
         "## Diğer dergiler", "", *tablo([d for d in diger if uygun(d)][:a.adet]), ""]
    if elenen:
        c += [f"SCIE/SSCI'da olmadığı için elenen {len(elenen)} dergi, ilk 20: " + "; ".join(elenen[:20]), ""]
    c += ["OpenAlex atıf ortalaması etki faktörü değildir. Etki faktörü ve çeyreklik için JCR'ye bakın."]
    cikti = "\n".join(c)
    print(cikti)
    if a.cikti:
        a.cikti.write_text(cikti + "\n", encoding="utf-8")
        a.cikti.with_suffix(".json").write_text(json.dumps(dergiler, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
