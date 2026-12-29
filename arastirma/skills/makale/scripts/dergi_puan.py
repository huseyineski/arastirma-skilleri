"""Toplanmış dergi bilgisini puanlar, karşılaştırma tablosunu yazar ve panele işler.
python dergi_puan.py dergi_bilgi.json --klasor makaleler/kisa-ad [--cikti dergi_onerisi.md] [--skill makale]
Biçim ve kaynaklar: veri/dergi_bilgi.md. Bilinmeyen alan boş bırakılır; betik tahmin yapmaz.
WoS çeyreği ve etki faktörü, kullanıcının panele yüklediği JCR listesinde varsa oradan alınır.
Panel kaydı için önce surec.py yaz çalışmış olmalıdır. Dışarıya hiçbir şey gönderilmez."""
import argparse, json, re, sys
from pathlib import Path

import surec

AGIRLIK = {"uyum": 35, "kabul": 20, "dizin": 20, "sure": 15, "ucret": 10}  # panel: app/surecler.py ile aynı
ADLAR = {"uyum": "Uyum", "kabul": "Kabul", "dizin": "Çeyrek", "sure": "Süre", "ucret": "Ücret"}
UYUM = {"yuksek": 1.0, "orta": 0.6, "orta-dusuk": 0.4, "dusuk": 0.2}
CEYREK = {"Q1": 1.0, "Q2": 0.8, "Q3": 0.6, "Q4": 0.4}
BAS, SON = "<!-- dergi_puan başlangıç -->", "<!-- dergi_puan bitiş -->"


def basamak(deger, sinirlar, son):
    """İlk uyan üst sınırın puanı; değer yoksa None."""
    if deger is None:
        return None
    return next((puan for sinir, puan in sinirlar if deger <= sinir), son)


def puanla(d):
    kabul = d.get("kabul_orani")
    ceyrek = d.get("wos_ceyrek") or (d.get("scopus_ceyrek") or "")[:2]
    return {
        "uyum": UYUM.get(d.get("uyum")),
        "kabul": None if kabul is None else 1.0 if kabul >= 40 else 0.75 if kabul >= 20 else 0.5 if kabul >= 10
        else 0.25 if kabul >= 5 else 0.1,
        "dizin": CEYREK.get(ceyrek),
        "sure": basamak(d.get("kabul_gun"), ((90, 1.0), (180, 0.75), (270, 0.5)), 0.25),
        "ucret": basamak(d.get("ucret_gbp"), ((0, 1.0), (200, 0.8), (1000, 0.4)), 0.1),
    }


def toplam(puanlar):
    bilinen = {k: v for k, v in puanlar.items() if v is not None}
    agirlik = sum(AGIRLIK[k] for k in bilinen)
    if "uyum" not in bilinen:
        return None, agirlik
    return int(100 * sum(AGIRLIK[k] * v for k, v in bilinen.items()) / agirlik + 0.5), agirlik


def jcr_isle(dergiler, veri):
    """Panele yüklenmiş JCR listesindeki dergilerin çeyreğini, etki faktörünü ve kaynağını yazar."""
    eksik = []
    for d in dergiler:
        j = surec.jcr_bul(veri, d.get("issn"), d.get("eissn"))
        if not j:
            if not d.get("wos_ceyrek") and {"SCIE", "SSCI", "AHCI", "ESCI"} & set(d.get("dizin") or []):
                eksik.append(d.get("issn") or d.get("ad"))
            continue
        d["wos_ceyrek"], d["wos_kategoriler"], d["jcr_yil"] = j["ceyrek"], j["kategoriler"], j["yil"]
        bilgi = "WoS çeyreği"
        if re.fullmatch(r"\d+(\.\d+)?", j["jif"]):
            d["etki_faktoru"], bilgi = float(j["jif"]), bilgi + ", etki faktörü"
        d["kaynaklar"] = [k for k in d.get("kaynaklar") or [] if not k.get("jcr")] + [
            {"bilgi": bilgi, "kaynak": f"Journal Citation Reports {j['yil']}, kullanıcının yüklediği dosya",
             "adres": "https://jcr.clarivate.com/", "tarih": j["tarih"], "jcr": True}]
    return eksik


def denetle(dergiler):
    """Biçim hataları ve kaynağı yazılmamış bilgiler. Hata varsa puanlama yapılmaz."""
    hatalar, uyarilar = [], []
    for i, d in enumerate(dergiler, 1):
        ad = d.get("ad") or f"{i}. dergi"
        if not d.get("ad"):
            hatalar.append(f"{ad}: 'ad' yok")
        if d.get("uyum") is not None and d["uyum"] not in UYUM:
            hatalar.append(f"{ad}: uyum {', '.join(UYUM)} olmalı")
        if d.get("issn") and not re.match(r"^\d{4}-\d{3}[\dX]$", d["issn"]):
            hatalar.append(f"{ad}: ISSN 1234-5678 biçiminde olmalı")
        for alan in ("kabul_orani", "kabul_gun", "ucret_gbp", "etki_faktoru"):
            if d.get(alan) is not None and (isinstance(d[alan], bool) or not isinstance(d[alan], (int, float))):
                hatalar.append(f"{ad}: {alan} sayı olmalı, bilinmiyorsa null")
        if d.get("wos_ceyrek") and d["wos_ceyrek"] not in CEYREK:
            hatalar.append(f"{ad}: wos_ceyrek Q1-Q4 olmalı")
        if not d.get("kaynaklar"):
            uyarilar.append(f"{ad}: kaynak yazılmamış")
        for k in d.get("kaynaklar", []):
            if not (k.get("kaynak") and k.get("tarih")):
                uyarilar.append(f"{ad}: '{k.get('bilgi', '?')}' için kaynak veya tarih eksik")
        if not d.get("dizin") and not d.get("disarida"):
            uyarilar.append(f"{ad}: dizin doğrulanmamış, sıralamaya alınmadı")
            d["disarida"] = "Dizin doğrulanmadı"
    return hatalar, uyarilar


def sirala(dergiler):
    return sorted(dergiler, key=lambda d: (bool(d.get("disarida")), toplam(d["puanlar"])[0] is None,
                                           -(toplam(d["puanlar"])[0] or 0), d["ad"]))


def tablo(dergiler):
    def hucre(x):
        return str(x).replace("|", "/").replace("\n", " ")

    satirlar = [BAS, "", "Ağırlıklar: " + ", ".join(f"{ADLAR[k]} {v}" for k, v in AGIRLIK.items())
                + ". Bulunamayan bilgi puana katılmaz.", ""]
    for grup in dict.fromkeys(d.get("grup") or "Diğer" for d in dergiler):
        satirlar += [f"### {grup}", "", "| Puan | Dergi | Dizin, çeyrek | Gönderim-kabul | Kabul oranı | Ücret (SAÜ) |",
                     "|---|---|---|---|---|---|"]
        for d in sirala([d for d in dergiler if (d.get("grup") or "Diğer") == grup]):
            puan, agirlik = toplam(d["puanlar"])
            puan = d.get("disarida") or ("uyum puanlanmadı" if puan is None else
                                         f"{puan}" + (f" (%{agirlik} veriyle)" if agirlik < 100 else ""))
            kategoriler = "; ".join(f"{k['ad']}: {k['ceyrek']}" for k in d.get("wos_kategoriler") or [] if k["ad"])
            ceyrek = f"WoS {d['wos_ceyrek']}" + (f", JCR {d['jcr_yil']}" if d.get("jcr_yil") else "") \
                + (f" ({kategoriler})" if kategoriler else "") if d.get("wos_ceyrek") else \
                f"Scopus {d['scopus_ceyrek']}" if d.get("scopus_ceyrek") else "çeyrek bilinmiyor"
            adres = (d.get("baglantilar") or {}).get("dergi")
            satirlar.append("| " + " | ".join(hucre(x) for x in (
                puan, f"[{d['ad']}]({adres})" if adres else d["ad"],
                f"{', '.join(d.get('dizin') or []) or 'doğrulanmadı'}; {ceyrek}",
                f"{d['kabul_gun']} gün" if d.get("kabul_gun") is not None else "bulunamadı",
                "%" + str(d["kabul_orani"]).replace(".", ",") if d.get("kabul_orani") is not None else "bulunamadı",
                d.get("ucret") or "doğrulanamadı")) + " |")
        satirlar.append("")
    satirlar.append("Kaynaklar:")
    for d in dergiler:
        for k in d.get("kaynaklar", []):
            satirlar.append(f"- {d['ad']}, {k.get('bilgi', '')}: {k.get('kaynak', '')}"
                            f"{' ' + k['adres'] if k.get('adres') else ''} ({k.get('tarih', 'tarih yok')})")
    return "\n".join(satirlar + ["", SON])


def main():
    for akis in (sys.stdout, sys.stderr):
        akis.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("bilgi")
    p.add_argument("--klasor", required=True)
    p.add_argument("--skill", default="makale", choices=sorted(surec.ASAMALAR))
    p.add_argument("--cikti")
    a = p.parse_args()
    try:
        dergiler = json.loads(Path(a.bilgi).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as hata:
        sys.exit(f"{a.bilgi} okunamadı: {hata}")
    if not isinstance(dergiler, list) or not all(isinstance(d, dict) for d in dergiler):
        sys.exit("Dosya dergi kayıtlarının listesi olmalı (veri/dergi_bilgi.md).")
    hatalar, uyarilar = denetle(dergiler)
    if hatalar:
        sys.exit("Düzeltin:\n- " + "\n- ".join(hatalar))
    veri = surec.panel_veri()
    eksik = jcr_isle(dergiler, veri)
    for d in dergiler:
        d["puanlar"] = puanla(d)
    metin = tablo(dergiler)
    print(metin)
    for u in uyarilar:
        print("UYARI:", u)
    if eksik:
        print("WoS çeyreği JCR listesinde yok, kullanıcıya bildirin (ISSN'leri JCR'da süzüp panele yükleyebilir): " + ", ".join(eksik))
    if a.cikti:
        yol = Path(a.cikti)
        eski = yol.read_text(encoding="utf-8") if yol.exists() else ""
        if BAS in eski and SON in eski:
            eski = eski[:eski.index(BAS)] + metin + eski[eski.index(SON) + len(SON):]
        else:
            eski = (eski.rstrip() + "\n\n" if eski.strip() else "# Dergi önerisi\n\n") + metin + "\n"
        yol.write_text(eski, encoding="utf-8")

    if not veri:
        print("Panel bu bilgisayarda bulunamadı, panele işlenmedi.")
        return
    kayit = surec.kayit_oku(veri, surec.kimlik(a.skill, a.klasor))
    if not kayit:
        print("Panelde bu işin kaydı yok: önce surec.py yaz çalıştırın, sonra bu betiği yineleyin.")
        return
    kayit["dergiler"] = sirala(dergiler)
    surec.kayit_yaz(veri, kayit)
    print("Dergiler panele işlendi: Süreçler > işin satırı > Tüm adayları karşılaştır.")


if __name__ == "__main__":
    main()
