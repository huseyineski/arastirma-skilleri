"""Seçilen konulardaki yeni yayınları arar, görülenleri yinelemez (OpenAlex). Dışarıya yalnızca arama terimleri gider.
python takip.py tara   --klasor takip              yeni adaylar: adaylar.json, adaylar.md
python takip.py sec    --klasor takip              puanlar.json'u denetler, en iyileri seçer: secilen.md
python takip.py kaydet --klasor takip --bulten takip/bulten/2026-01-05.md
                                                   bülten yazıldıktan sonra görülenlere ekler
takip.json: {"konular": [{"ad": "...", "neden": "...", "sorgular": ["..."]}], "gun": 60, "adet": 5, "esik": 60, "haric": ["..."]}
puanlar.json: [{"no": "A01", "konu": 0-40, "yontem": 0-25, "katki": 0-20, "yarar": 0-15, "gerekce": "..."}]
Makale skill'inin dergi_bul.py betiğini kullanır; ikisi yan yana kurulu olmalıdır."""
import argparse, datetime, json, re, sys
from pathlib import Path

MAKALE = Path(__file__).resolve().parents[2] / "makale" / "scripts"
sys.path.insert(0, str(MAKALE))
sys.dont_write_bytecode = True
try:
    from dergi_bul import getir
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


def tara(a, ayar):
    gorulen = oku(a.klasor / "gorulen.json", [])
    bilinen = set().union(*(anahtarlar(g) for g in gorulen)) if gorulen else set()
    bas = BUGUN - datetime.timedelta(days=int(ayar.get("gun", 60)))
    haric = [h.casefold() for h in ayar.get("haric", [])]
    aday, uyari, atlanan = {}, [], 0
    for k in ayar["konular"]:
        for s in k["sorgular"]:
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
    liste = list(aday.values())
    for i, x in enumerate(liste, 1):
        x["no"] = f"A{i:02d}"
    yaz(a.klasor / "adaylar.json", {"tarih": str(BUGUN), "adaylar": liste})
    c = [f"# Yeni adaylar ({bas} - {BUGUN})", "", f"{len(liste)} aday; daha önce görülen {atlanan} kayıt atlandı."] + [f"UYARI: {u}" for u in uyari]
    for x in liste:
        c += ["", f"## {x['no']}: {x['baslik']}", f"{x['yazar'] or '?'} | {x['dergi']} | {x['tarih']} | {x['tur']}{' (hakemlikten geçmemiş)' if x['tur'] == 'preprint' else ''} | dil: {x['dil']} | konu: {', '.join(x['konular'])} | DOI: {x['doi'] or 'YOK'}",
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
    aday = {x["no"]: x for x in oku(a.klasor / "adaylar.json")["adaylar"]}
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
    yaz(a.klasor / "gorulen.json", g)
    print(f"Kaydedildi: {len(s['secilen'])} gösterildi, {len(s['elenen'])} elendi. Eşiği geçip sığmayanlar sonraki taramada yeniden gelir.")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("is_", choices=["tara", "sec", "kaydet"])
    p.add_argument("--klasor", type=Path, required=True)
    p.add_argument("--bulten", type=Path)
    a = p.parse_args()
    try:
        ayar = oku(a.klasor / "takip.json")
        if not ayar.get("konular") or not all(k.get("ad") and k.get("sorgular") for k in ayar["konular"]):
            raise ValueError("takip.json: en az bir konu, her konuda 'ad' ve 'sorgular' olmalı")
        {"tara": tara, "sec": sec, "kaydet": kaydet}[a.is_](a, ayar)
    except (RuntimeError, OSError, ValueError, KeyError) as e:
        print("HATA:", e)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
