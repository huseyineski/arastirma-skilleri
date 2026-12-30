"""Seçilen konulardaki yeni yayınları arar, görülenleri yinelemez (OpenAlex). Dışarıya yalnızca arama terimleri gider.
python takip.py tara   --klasor takip              yeni adaylar: adaylar.json, adaylar.md
python takip.py sec    --klasor takip              puanlar.json'u denetler, en iyileri seçer: secilen.md
python takip.py kaydet --klasor takip --bulten takip/bulten/2026-01-05.md
                                                   bülten yazıldıktan sonra görülenlere ekler
takip.json: {"konular": [{"ad": "...", "neden": "...", "sorgular": ["..."], "tez_sorgular": ["tükenmişli+öğretmen"]}], "gun": 60, "adet": 5, "esik": 60, "haric": ["..."]}
puanlar.json: [{"no": "A01", "konu": 0-40, "yontem": 0-25, "katki": 0-20, "yarar": 0-15, "gerekce": "..."}]
tez_sorgular isteğe bağlıdır: YÖK Tez'de son taramadan beri görünen onaylı tezler (kök yazılır, a+b birlikte arar).
Sorgu üçüncü taraf bir aktarıcıdan geçer (yoktezmcp.fastmcp.app). İlk taramada en yeni 15 tez aday olur, eskiler görülmüş sayılır.
Makale skill'inin dergi_bul.py ve tr_ara.py betiklerini kullanır; ikisi yan yana kurulu olmalıdır."""
import argparse, datetime, json, re, sys
from pathlib import Path

MAKALE = Path(__file__).resolve().parents[2] / "makale" / "scripts"
sys.path.insert(0, str(MAKALE))
sys.dont_write_bytecode = True
try:
    from dergi_bul import getir
    import tr_ara
except ImportError:
    sys.exit(f"HATA: makale skill'i bulunamadı: {MAKALE}")

BUGUN = datetime.date.today()
ALAN = "id,doi,title,publication_date,type,language,authorships,primary_location,open_access,abstract_inverted_index"
SINIR = {"konu": 40, "yontem": 25, "katki": 20, "yarar": 15}
EN_COK = 100  # sorgu başına


def oku(yol, yoksa=None):
    if not yol.exists():
        if yoksa is None:
            raise ValueError(f"{yol} yok")
        return yoksa
    return json.loads(yol.read_text(encoding="utf-8-sig"))


def yaz(yol, veri):
    gecici = yol.with_suffix(".gecici")
    gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=1), encoding="utf-8")
    gecici.replace(yol)


def sade(t):
    return re.sub(r"\W+", "", (t or "").casefold())


def doi(w):
    return (w.get("doi") or "").replace("https://doi.org/", "").lower()


def ozet(w):
    yer = [(i, k) for k, v in (w.get("abstract_inverted_index") or {}).items() for i in v]
    return re.sub(r"\s+", " ", " ".join(k for _, k in sorted(yer))).strip()


def anahtarlar(x):
    return {k for k in (x.get("id"), x.get("doi"), sade(x.get("baslik"))) if k}


TEZ_YENI, TEZ_ILK = 40, 15  # sorgu başına yeni tez sınırı; ilk taramada aday olacak tez


def tezler(a, ayar, bilinen, uyari):
    """YÖK'ün "son 15 gün" listesi anahtar sözcük almıyor ve boş dönebiliyor; bu yüzden konu aranır, görülmemiş tezler alınır."""
    isler = [(k, s) for k in ayar["konular"] for s in k.get("tez_sorgular") or []]
    durum, aday, taban, tarandi, t = oku(a.klasor / "tez_durum.json", {}), {}, [], [], None
    for k, s in isler:
        try:
            t = t or tr_ara.Tez()
            sozcuk = [x.strip() for x in s.split("+") if x.strip()][:3]
            p = {"keyword": sozcuk[0], "search_field": "7", "thesis_type": "0", "permission_status": "0", "thesis_status": "3",
                 "year_start": str(BUGUN.year - 2), "year_end": str(BUGUN.year)}
            p.update({f"keyword_{i}": x for i, x in enumerate(sozcuk[1:], 2)})
            hepsi, sayfa = [], 1
            while sayfa <= 10:
                d = t.cagir("search_yok_tez_detailed", page=sayfa, results_per_page=50, **p)
                hepsi += d.get("theses") or []
                if not d.get("theses") or sayfa >= (d.get("total_pages") or 1):
                    break
                sayfa += 1
            n = d.get("total_results_found") or 0
            if n > len(hepsi) and sayfa > 1:
                uyari.append(f"tez `{s}`: {n} tez var, {len(hepsi)} tanesine bakıldı. Sorguyu daraltın.")
            hepsi = [x for x in hepsi if str(x.get("thesis_no") or "0").isdigit() and int(x["thesis_no"])]
            yeni = sorted((x for x in hepsi if "tez:" + x["thesis_no"] not in bilinen), key=lambda x: -int(x["thesis_no"]))
            print(f"{k['ad']} | tez {s}: son üç yılda {n} tez, {len(yeni)} tanesi yeni")
            if s not in durum:
                taban += [{"id": "tez:" + x["thesis_no"], "doi": "", "baslik": x["title"]} for x in yeni[TEZ_ILK:]]
                yeni = yeni[:TEZ_ILK]
            elif len(yeni) > TEZ_YENI:
                uyari.append(f"tez `{s}`: {len(yeni)} yeni tez var, en yeni {TEZ_YENI} tanesi alındı; kalanlar sonraki taramada gelir.")
                yeni = yeni[:TEZ_YENI]
            for x in yeni:
                no = "tez:" + x["thesis_no"]
                if any(h.casefold() in x["title"].casefold() for h in ayar.get("haric", [])):
                    continue
                if no in aday:
                    if k["ad"] not in aday[no]["konular"]:
                        aday[no]["konular"].append(k["ad"])
                    continue
                try:
                    y = t.cagir("get_yok_tez_thesis_details", detail_page_url=x["detail_page_url"])
                    oz = tr_ara.duz(y.get("abstract_tr") or y.get("abstract_en"))
                except OSError:
                    oz = ""
                aday[no] = {"id": no, "doi": "", "baslik": x["title"], "tarih": x["year"], "tur": f"tez ({x['thesis_type']})", "dil": x.get("language"), "konular": [k["ad"]],
                            "yazar": tr_ara.adyaz(x["author"]), "dergi": tr_ara.adyaz(x["university_info"]), "acik": x["detail_page_url"], "ozet": oz}
            tarandi.append(s)
        except (OSError, StopIteration, ValueError, KeyError) as e:
            uyari.append(f"tez `{s}`: ARANAMADI ({str(e)[:150]}). Yeni tez yok demek değildir.")
    secilen = set(aday)
    return list(aday.values()), [x for x in taban if x["id"] not in secilen], tarandi


def tara(a, ayar):
    gorulen = oku(a.klasor / "gorulen.json", [])
    bilinen = set().union(*(anahtarlar(g) for g in gorulen)) if gorulen else set()
    bas = BUGUN - datetime.timedelta(days=int(ayar.get("gun", 60)))
    haric = [h.casefold() for h in ayar.get("haric", [])]
    aday, uyari, atlanan = {}, [], 0
    for k in ayar["konular"]:
        for s in k.get("sorgular") or []:
            d = getir("works", per_page=EN_COK, sort="relevance_score:desc", select=ALAN, filter=",".join([
                "title_and_abstract.search:" + re.sub(r"[,:|]", " ", s).strip(),
                f"from_publication_date:{bas}", f"to_publication_date:{BUGUN}", "is_retracted:false",
                "type:article|review|preprint"]))
            n = d["meta"]["count"]
            print(f"{k['ad']} | {s}: {n} yayın")
            if n > EN_COK:
                uyari.append(f"`{s}`: {n} yayın var, yalnızca en ilgili {EN_COK} tanesine bakıldı. Sorguyu daraltın.")
            if n == 0:
                uyari.append(f"`{s}`: son dönemde yayın yok. Terim yanlış veya çok dar olabilir.")
            for w in d["results"]:
                x = {"id": w["id"], "doi": doi(w), "baslik": w.get("title") or ""}
                if not x["baslik"] or any(h in x["baslik"].casefold() for h in haric):
                    continue
                if anahtarlar(x) & bilinen:
                    atlanan += 1
                    continue
                es = next((y for y in aday.values() if anahtarlar(x) & anahtarlar(y)), None)
                if es:
                    if k["ad"] not in es["konular"]:
                        es["konular"].append(k["ad"])
                    continue
                yz = [q["author"]["display_name"] for q in w.get("authorships") or [] if q.get("author")]
                x.update(tarih=w["publication_date"], tur=w["type"], dil=w.get("language"), konular=[k["ad"]],
                         yazar=", ".join(yz[:3]) + (" vd." if len(yz) > 3 else ""),
                         dergi=((w.get("primary_location") or {}).get("source") or {}).get("display_name") or "kaynak yok",
                         acik=(w.get("open_access") or {}).get("oa_url") or "", ozet=ozet(w))
                aday[x["id"]] = x
    tez, taban, tarandi = tezler(a, ayar, bilinen, uyari)
    liste = list(aday.values()) + tez
    for i, x in enumerate(liste, 1):
        x["no"] = f"A{i:02d}"
    yaz(a.klasor / "adaylar.json", {"tarih": str(BUGUN), "adaylar": liste, "tez_taban": taban, "tez_tarandi": tarandi})
    c = [f"# Yeni adaylar ({bas} - {BUGUN})", "", f"{len(liste)} aday; daha önce görülen {atlanan} kayıt atlandı."] + [f"UYARI: {u}" for u in uyari]
    for x in liste:
        c += ["", f"## {x['no']}: {x['baslik']}", f"{x['yazar'] or '?'} | {x['dergi']} | {x['tarih']} | {x['tur']}{' (hakemlikten geçmemiş)' if x['tur'] == 'preprint' else ''} | dil: {x['dil']} | konu: {', '.join(x['konular'])} | DOI: {x['doi'] or 'YOK'}" + (f" | YÖK Tez no: {x['id'][4:]} | {x['acik']}" if x["id"].startswith("tez:") else ""),
              "Özet: " + (x["ozet"][:1500] or "YOK (yalnızca künyeye göre puanla)")]
    (a.klasor / "adaylar.md").write_text("\n".join(c) + "\n", encoding="utf-8")
    # Eski puanların yeni adaylara uygulanmasını önle
    for ad in ("puanlar.json", "secim.json"):
        (a.klasor / ad).unlink(missing_ok=True)
    print(f"{len(liste)} yeni aday, {atlanan} görülmüş kayıt atlandı ->", a.klasor / "adaylar.md")
    for u in uyari:
        print("UYARI:", u)


def sec(a, ayar):
    aday = {x["no"]: x for x in oku(a.klasor / "adaylar.json")["adaylar"]}
    puan, hata = {}, []
    for p in oku(a.klasor / "puanlar.json"):
        no = p.get("no")
        if no not in aday or no in puan:
            hata.append(f"{no}: aday listesinde yok veya iki kez puanlanmış")
            continue
        for k, ust in SINIR.items():
            if type(p.get(k)) not in (int, float) or not 0 <= p[k] <= ust:
                hata.append(f"{no}: {k} 0-{ust} aralığında bir sayı olmalı")
        puan[no] = p
    hata += [f"{n}: puanlanmamış" for n in aday if n not in puan]
    if hata:
        raise ValueError("puanlar.json düzeltilmeli\n  " + "\n  ".join(hata[:30]))
    toplam = {n: sum(p[k] for k in SINIR) for n, p in puan.items()}
    esik = ayar.get("esik", 60)
    gecen = sorted((n for n in toplam if toplam[n] >= esik), key=lambda n: (-toplam[n], n))
    secilen = gecen[:int(ayar.get("adet", 5))]
    yaz(a.klasor / "secim.json", {"secilen": secilen, "elenen": [n for n in toplam if toplam[n] < esik], "toplam": toplam})
    c = [f"# Seçilenler ({len(secilen)}); sırada bekleyen {len(gecen) - len(secilen)}"]
    for n in secilen:
        x = aday[n]
        c += ["", f"## {n}, {toplam[n]:g}/100: {x['baslik']}", f"{x['yazar']} | {x['dergi']} | {x['tarih']} | {x['tur']} | DOI: {x['doi'] or 'YOK'} | açık kopya: {x['acik'] or 'yok'}",
              "Puan: " + ", ".join(f"{k} {puan[n][k]:g}" for k in SINIR) + f". {puan[n].get('gerekce', '')}", "Özet: " + (x["ozet"] or "YOK")]
    (a.klasor / "secilen.md").write_text("\n".join(c) + "\n", encoding="utf-8")
    print(f"{len(aday)} adaydan {len(gecen)} tanesi {esik} puanı geçti, {len(secilen)} seçildi ->", a.klasor / "secilen.md")


def kaydet(a, ayar):
    if not a.bulten:
        raise ValueError("--bulten gerekli")
    ham = oku(a.klasor / "adaylar.json")
    aday = {x["no"]: x for x in ham["adaylar"]}
    s = oku(a.klasor / "secim.json")
    metin = a.bulten.read_text(encoding="utf-8-sig")
    eksik = [n for n in s["secilen"] if not ((aday[n]["doi"] and aday[n]["doi"] in metin.lower()) or sade(aday[n]["baslik"]) in sade(metin))]
    if eksik:
        raise ValueError(f"bültende bulunmayan seçilmiş yayın: {eksik}. Hiçbir şey kaydedilmedi.")
    g = oku(a.klasor / "gorulen.json", [])
    var = set().union(*(anahtarlar(x) for x in g)) if g else set()
    for grup, durum in (("secilen", "gosterildi"), ("elenen", "elendi")):
        for n in s[grup]:
            x = aday[n]
            if not anahtarlar(x) & var:
                g.append({"id": x["id"], "doi": x["doi"], "baslik": x["baslik"], "durum": durum, "puan": s["toplam"][n], "tarih": str(BUGUN)})
    g += [{**x, "durum": "eski tez", "tarih": str(BUGUN)} for x in ham.get("tez_taban", []) if x["id"] not in var]
    yaz(a.klasor / "gorulen.json", g)
    if ham.get("tez_tarandi"):
        yaz(a.klasor / "tez_durum.json", {**oku(a.klasor / "tez_durum.json", {}), **{q: str(BUGUN) for q in ham["tez_tarandi"]}})
    print(f"Kaydedildi: {len(s['secilen'])} gösterildi, {len(s['elenen'])} elendi. Eşiği geçip sığmayanlar sonraki taramada yeniden gelir.")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("is_", choices=["tara", "sec", "kaydet"])
    p.add_argument("--klasor", type=Path, required=True)
    p.add_argument("--bulten", type=Path)
    a = p.parse_args()
    try:
        ayar = oku(a.klasor / "takip.json")
        if not ayar.get("konular") or not all(k.get("ad") and (k.get("sorgular") or k.get("tez_sorgular")) for k in ayar["konular"]):
            raise ValueError("takip.json: en az bir konu, her konuda 'ad' ile 'sorgular' veya 'tez_sorgular' olmalı")
        {"tara": tara, "sec": sec, "kaydet": kaydet}[a.is_](a, ayar)
    except (RuntimeError, OSError, ValueError, KeyError) as e:
        print("HATA:", e)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
