"""YÖK Atlas program verileri: kontenjan, yerleşen, taban puan, başarı sırası, öğretim elemanı sayıları.

  python yokatlas.py universite sakarya
  python yokatlas.py program "endüstri mühendisliği"
  python yokatlas.py ara --program "Endüstri Mühendisliği" --universite sakarya [--puan SAY] [--il SAKARYA] [--tur DEVLET] [--csv cikti.csv]
Anahtar gerekmez. Yalnızca standart kütüphane.
"""
import argparse, csv, json, sys, urllib.request

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
KOK = "https://yokatlas.yok.gov.tr/api/tercih-kilavuz/"


def istek(yol, govde=None):
    r = urllib.request.Request(KOK + yol, data=None if govde is None else json.dumps(govde).encode(),
                               headers={"Content-Type": "application/json", "Accept": "application/json", "User-Agent": "Mozilla/5.0 (arastirma-skill)"})
    try:
        with urllib.request.urlopen(r, timeout=40) as y:
            return json.load(y)
    except (OSError, ValueError) as e:
        sys.exit(f"HATA: YÖK Atlas yanıt vermedi ({e}). Elle bakın: https://yokatlas.yok.gov.tr")


def duz(s):
    return (s or "").replace("İ", "i").replace("I", "i").replace("ı", "i").lower().translate(str.maketrans("şğçöüâî", "sgcouai"))


def bul(yol, ad, alan):
    hepsi = istek(yol)
    tam = [k for k in hepsi if duz(k[alan]).split(" (")[0] == duz(ad)]
    return tam or [k for k in hepsi if duz(ad) in duz(k[alan])]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="is_", required=True)
    for k in ("universite", "program"):
        s.add_parser(k).add_argument("ad")
    a = s.add_parser("ara")
    for k in ("--program", "--universite", "--il", "--puan", "--tur"):
        a.add_argument(k)
    a.add_argument("--en-cok", type=int, default=50)
    a.add_argument("--csv")
    a = p.parse_args()
    if a.is_ == "universite":
        for k in bul("universiteler", a.ad, "universiteAdi"):
            print(k["universiteId"], k["universiteAdi"])
        return
    if a.is_ == "program":
        for k in bul("universite-programlar", a.ad, "birimGrupAdi"):
            print(k["birimGrupId"], k["birimGrupAdi"], k["puanTuru"])
        return
    f = {}
    for deger, yol, alan, kimlik, filtre in ((a.universite, "universiteler", "universiteAdi", "universiteId", "universiteId"),
                                             (a.program, "universite-programlar", "birimGrupAdi", "birimGrupId", "birimGrupId"),
                                             (a.il, "universite-iller", "ilAdi", "ilKodu", "ilKodu")):
        if deger:
            b = bul(yol, deger, alan)
            if not b:
                sys.exit(f"HATA: '{deger}' bulunamadı. Kısaltma yerine tam ad yazın.")
            print("Eşleşen:", "; ".join(k[alan] for k in b[:12]) + (" ..." if len(b) > 12 else ""))
            f[filtre] = [k[kimlik] for k in b]
    if a.puan:
        f["puanTuru"] = {"SOZ": "SÖZ", "DIL": "DİL"}.get(a.puan.upper(), a.puan.upper())
    if a.tur:
        f["universiteTuru"] = a.tur.upper()
    y = istek("search", {"filters": f, "page": 0, "size": a.en_cok, "sortBy": "basariSirasi", "direction": "ASC"})
    satir = y.get("content") or []
    toplam = y.get("totalElements", y.get("total_elements"))
    if not satir:
        sys.exit("Bu süzgeçle kayıt yok. Bu, programın olmadığı anlamına gelmez; eşleşen adı denetleyin.")
    cikti = []
    for k in satir:
        for g in ("", "1", "2", "3"):  # en yeni yıl ve önceki üç yıl
            if g and k.get("gk" + g) is None and k.get("minPuan" + g) is None:
                continue
            cikti.append({"yil": k["yil"] - int(g or 0), "kod": k["kilavuzKodu"], "universite": k["universiteAdi"], "birim": k.get("fymkAdi"),
                          "program": k["birimAdi"], "burs": k.get("bursOraniAdi") or "", "puan_turu": k["puanTuru"],
                          "kontenjan": k.get(("gk" + g) if g else "kontenjan"), "yerlesen": k.get("gkY" + g),
                          "taban_puan": k.get("minPuan" + g), "basari_sirasi": k.get("basariSirasi" + g),
                          "prof": k.get("prof" + g), "doc": k.get("doc" + g), "dr_ogr_uyesi": k.get("dou" + g),
                          "ogr_gor": k.get("ogrGor" + g), "ar_gor": k.get("arGor" + g), "akreditasyon": "" if g else k.get("akreditasyon") or ""})
    print("Alan adları:", ", ".join(cikti[0]))
    for c in cikti:
        print(" | ".join("-" if v in (None, "") else str(v) for v in c.values()))
    print(f"{len(satir)} program gösterildi, toplam {toplam}. Kaynak: YÖK Atlas, veri yılı {satir[0]['yil']}. '-' = kayıtta yok, sıfır değil.")
    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf-8-sig") as d:
            w = csv.DictWriter(d, cikti[0]); w.writeheader(); w.writerows(cikti)
        print("Yazıldı:", a.csv)


if __name__ == "__main__":
    main()
