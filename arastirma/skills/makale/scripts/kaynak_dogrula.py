"""Kaynakları Crossref / doi.org üzerinden doğrular, metindeki atıfları denetler.
Kullanım: python kaynak_dogrula.py kaynaklar.json [--metin taslak.md]
Çıkış kodu: 0 sorun yok, 1 sorun var, 2 kullanım hatası."""
import argparse, difflib, json, re, sys, time, unicodedata
import urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

UA = {"User-Agent": "reference-checker/1.0"}
sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")


def getir(url, accept="application/json"):
    """JSON döndürür; kayıt yoksa None; erişim sorunu olursa OSError."""
    for deneme in range(3):
        try:
            istek = urllib.request.Request(url, headers={**UA, "Accept": accept})
            with urllib.request.urlopen(istek, timeout=30) as y:
                return json.loads(y.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return None
            if e.code not in (429, 500, 502, 503, 504) or deneme == 2:
                raise
        except (OSError, ValueError) as e:
            if deneme == 2:
                raise OSError(str(e))
        time.sleep(3 * (deneme + 1))


def sade(s):
    s = re.sub(r"<[^>]+>", "", str(s or "")).replace("ı", "i").replace("İ", "i")
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(re.findall(r"\w+", s))


def benzerlik(a, b):
    a, b = sade(a), sade(b)
    if not a or not b:
        return 0.0
    # Alt başlığın yazılmamış olması uyumsuzluk sayılmaz
    kisa, uzun = sorted((a, b), key=len)
    if len(kisa) >= 25 and uzun.startswith(kisa):
        return 1.0
    return difflib.SequenceMatcher(None, a, b).ratio()


def ilk(x):
    return (x[0] if x else "") if isinstance(x, list) else (x or "")


def yillar(m):
    s = set()
    for k in ("published", "issued", "published-print", "published-online"):
        try:
            s.add(int(m[k]["date-parts"][0][0]))
        except (KeyError, IndexError, TypeError, ValueError):
            pass
    return s


def geri_cekilmis(m):
    tur = {str(u.get("type", "")).lower() for u in m.get("updated-by") or []}
    return bool(tur & {"retraction", "withdrawal", "removal"}) or \
        sade(ilk(m.get("title"))).startswith(("retracted", "withdrawn"))


def karsilastir(k, m):
    sorun = []
    baslik = re.sub(r"^\s*(RETRACTED|WITHDRAWN)[^:]*:\s*", "", ilk(m.get("title")), flags=re.I)
    if benzerlik(k.get("baslik"), baslik) < 0.85:
        sorun.append(f"başlık uyuşmuyor, kayıtta: {baslik!r}")
    y = yillar(m)
    try:
        if not y or min(abs(int(k.get("yil")) - v) for v in y) > 1:
            sorun.append(f"yıl uyuşmuyor, kayıtta: {sorted(y)}")
    except (TypeError, ValueError):
        sorun.append(f"yıl yazılmamış, kayıtta: {sorted(y)}")
    soyad = [sade(a.get("family") or a.get("name") or a.get("literal"))
             for a in m.get("author") or []]
    soyad = [s for s in soyad if s]
    verilen = [sade(a) for a in k.get("yazarlar") or []]
    if soyad and not (verilen and re.search(rf"\b{re.escape(soyad[0])}\b", verilen[0])):
        sorun.append(f"ilk yazar uyuşmuyor, kayıtta: {soyad[0]}")
    return sorun


def denetle(k):
    doi = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", str(k.get("doi") or "").strip(), flags=re.I)
    if doi:
        q = urllib.parse.quote(doi, safe="/")
        yanit = getir("https://api.crossref.org/works/" + q)
        m = yanit["message"] if yanit else getir(
            "https://doi.org/" + q, "application/vnd.citationstyles.csl+json")
        if not m:
            return "BULUNAMADI", "DOI kayıtlı değil: " + doi
        sorun = karsilastir(k, m)
        if geri_cekilmis(m):
            return "GERI_CEKILMIS", "; ".join(["yayın geri çekilmiş"] + sorun)
        return ("SUPHELI", "; ".join(sorun)) if sorun else ("DOGRULANDI", "DOI, başlık, yıl, ilk yazar")
    if not k.get("baslik"):
        return "BULUNAMADI", "DOI ve başlık yok"
    if str(k.get("url") or "").startswith("https://tez.yok.gov.tr/") and "kayitNo=" in k["url"]:
        from tr_ara import Tez, tezkayit
        try:
            x = tezkayit(Tez(), k["url"])
        except (OSError, ValueError, StopIteration) as e:
            return "ERISIM_HATASI", f"YÖK Tez kaydı okunamadı: {e}"
        sorun = karsilastir(k, {"title": [x["baslik"]], "issued": {"date-parts": [[x["yil"]]]}, "author": [{"family": x["soyad"]}]})
        if not x["no"]:
            sorun.append("tez no yok: hazırlanmakta olan veya onaylanmamış tez")
        return ("SUPHELI", "; ".join(sorun)) if sorun else ("DOGRULANDI", "YÖK Tez kaydı: başlık, yıl, yazar")
    sorgu = urllib.parse.urlencode({"rows": 20, "query.bibliographic":
        " ".join([k["baslik"], ilk(k.get("yazarlar"))])})
    yanit = getir("https://api.crossref.org/works?" + sorgu)
    for m in (yanit or {}).get("message", {}).get("items", []):
        if not karsilastir(k, m):
            if geri_cekilmis(m):
                return "GERI_CEKILMIS", "yayın geri çekilmiş, DOI: " + m["DOI"]
            return "SUPHELI", "eşleşen kayıt bulundu, kayda bu DOI'yi ekleyip yeniden çalıştırın: " + m["DOI"]
    return "BULUNAMADI", "DOI yok, Crossref'te eşleşme yok"


def guvenli_denetle(k):
    try:
        return denetle(k)
    except (OSError, KeyError, TypeError) as e:
        return "ERISIM_HATASI", str(e)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("kaynaklar", type=Path)
    p.add_argument("--metin", type=Path)
    a = p.parse_args()
    try:
        liste = json.loads(a.kaynaklar.read_text(encoding="utf-8-sig"))
        metin = a.metin.read_text(encoding="utf-8-sig") if a.metin else None
    except (OSError, ValueError) as e:
        print("Dosya okunamadı:", e); return 2
    if not isinstance(liste, list) or not all(isinstance(k, dict) and k.get("id") for k in liste):
        print("kaynaklar.json, her biri 'id' içeren kayıtların listesi olmalı"); return 2

    sonuc, sorunlar = {}, []
    with ThreadPoolExecutor(3) as havuz:  # Crossref'i zorlamayacak kadar
        denetimler = list(havuz.map(guvenli_denetle, liste))
    for k, (durum, not_) in zip(liste, denetimler):
        kid = str(k["id"])
        if kid in sonuc:
            sorunlar.append(f"yinelenen id: {kid}")
        if k.get("elle_onay") and durum == "BULUNAMADI":
            durum, not_ = "ELLE_ONAYLI", str(k["elle_onay"])
        sonuc[kid] = {"durum": durum, "not": not_}
        print(f"{durum:14} {kid}: {not_}", flush=True)
        if durum not in ("DOGRULANDI", "ELLE_ONAYLI"):
            sorunlar.append(f"{kid}: {durum}")

    if metin is not None:
        atif = set()
        for grup in re.findall(r"\[([^\]]*@[^\]]*)\]", metin):
            atif.update(re.findall(r"(?<![\w.])@([\w:-]+)", grup))
        for x in sorted(atif - set(sonuc)):
            sorunlar.append(f"metindeki atıf kaynak listesinde yok: {x}")
        for x in sorted(set(sonuc) - atif):
            print("BİLGİ: listede var, metinde atıf yok:", x)
        if not atif:
            sorunlar.append("metinde hiç [@id] atfı bulunamadı")
        print(f"BİLGİ: {len(atif)} farklı atıf, {metin.count('[EKSİK')} adet [EKSİK] işareti")

    cikti = a.kaynaklar.with_name("dogrulama.json")
    cikti.write_text(json.dumps(sonuc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n{len(sorunlar)} sorun" + "".join("\n- " + s for s in sorunlar))
    return 1 if sorunlar else 0


if __name__ == "__main__":
    sys.exit(main())
