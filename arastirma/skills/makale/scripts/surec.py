"""Bir işin durumunu Claude Lab Paneli'ndeki Süreçler sekmesine yazar.
python surec.py yaz --skill makale --klasor makaleler/kisa-ad --baslik "Kısa başlık" --asama Taslak
                    --durum siz --beklenen "Plan onayı" --madde "Etik belge" "ORCID" --siradaki "Hakemlik"
                    [--son-tarih 2027-01-15] [--kayit-yok "Bütünlük kapısı"] [--aralik "Haftada bir"]
python surec.py oku --skill makale --klasor makaleler/kisa-ad

--durum: siz (kullanıcının kararı veya bilgisi gerekir), devam (Claude sürdürebilir), dis (kurul, dergi, kurum
         yanıtı), duzenli (yinelenen iş), biten
--asama: o an üzerinde çalışılan aşama; öncekiler bitmiş sayılır. Verilmezse eski aşama kalır.
--madde: tamamlanması beklenenlerin TAM listesi; her çağrıda eskisinin yerine geçer.
Kayda öğrenci, katılımcı veya yazar adı, veri, makale metni yazılmaz. Dışarıya hiçbir şey gönderilmez.
Panel bu bilgisayarda yoksa (ör. bulut oturumu) kayıt atlanır ve hata verilmez.
Panel başka yerdeyse veri klasörü CLAUDE_PANEL_VERI ortam değişkeniyle verilir."""
import argparse, datetime, hashlib, json, os, re, sqlite3, sys
from pathlib import Path

ASAMALAR = {
    "makale": ["Başlangıç", "Literatür", "Plan", "Taslak", "Bütünlük kapısı", "Hakemlik", "Revizyon", "Son hâl"],
    "konu": ["Başlangıç", "Literatür", "Tur 1", "Özgünlük", "Tur 2", "Tur 3", "Dergi", "Sonuç"],
    "derleme": ["Protokol", "Arama", "Eleme", "Tam metin", "Veri çıkarma", "Meta-analiz", "Rapor"],
    "revizyon": ["Maddeler", "Plan", "Düzeltme", "Yanıt mektubu", "Denetim", "Teslim"],
    "proje": ["Program", "Öneri", "Panel incelemesi", "Ekler"],
    "etik": ["Bilgi", "Kurul", "Belgeler", "Tutarlılık", "Kurul kararı"],
    "olcek": ["Tasarım", "İçerik", "Madde analizi", "AFA", "DFA", "Değişmezlik", "Rapor"],
    "hakemlik": ["İzin", "Tarama", "Okuma", "Rapor", "Teslim"],
    "takip": [],
    "tez": [],
}
DURUMLAR = ("siz", "devam", "dis", "duzenli", "biten")


def panel_veri():
    """Panelin veri klasörü; panel bu bilgisayarda değilse None."""
    yol = os.environ.get("CLAUDE_PANEL_VERI")
    yol = Path(yol) if yol else Path.home() / "Desktop" / "claude-lab-paneli" / "veri"
    return yol if yol.is_dir() else None


def kimlik(skill, klasor):
    # Klasör adında kişi adı geçebilir; kimlikte yalnızca özeti kullanılır.
    yol = os.path.normcase(str(Path(klasor).resolve()))
    return f"{skill}-{hashlib.sha1(yol.encode('utf-8')).hexdigest()[:10]}"


def kayit_oku(veri, ident):
    try:
        kayit = json.loads((veri / "surecler" / f"{ident}.json").read_text(encoding="utf-8"))
        return kayit if isinstance(kayit, dict) else {}
    except (OSError, ValueError):
        return {}


def kayit_yaz(veri, kayit):
    klasor = veri / "surecler"
    klasor.mkdir(exist_ok=True)
    gecici = klasor / f"{kayit['id']}.{os.getpid()}.tmp"
    gecici.write_text(json.dumps(kayit, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(gecici, klasor / f"{kayit['id']}.json")


def panelde_isaretlenen(veri, ident):
    try:
        bag = sqlite3.connect(f"{(veri / 'panel.db').resolve().as_uri()}?mode=ro", uri=True, timeout=3)
        try:
            satirlar = bag.execute(
                "SELECT anahtar FROM surec_degisiklik WHERE surec_id = ? AND anahtar LIKE 'madde:%'", (ident,))
            return [s[0][len("madde:"):] for s in satirlar]
        finally:
            bag.close()
    except sqlite3.Error:
        return []


def jcr_bul(veri, *issnler):
    """Kullanıcının panele yüklediği JCR listesinden dergi; yoksa None. En iyi çeyrek başta gelir."""
    issnler = [i for i in issnler if i]
    if not veri or not issnler:
        return None
    soru = ",".join("?" * len(issnler))
    try:
        bag = sqlite3.connect(f"{(veri / 'panel.db').resolve().as_uri()}?mode=ro", uri=True, timeout=3)
        try:
            satirlar = bag.execute(
                f"SELECT yil, ceyrek, jif, kategori, dizin, yuklendi FROM jcr WHERE issn IN ({soru}) OR eissn IN ({soru})"
                " ORDER BY ceyrek, kategori", issnler * 2).fetchall()
        finally:
            bag.close()
    except sqlite3.Error:
        return None
    if not satirlar:
        return None
    return {"yil": satirlar[0][0], "ceyrek": satirlar[0][1], "jif": satirlar[0][2],
            "kategoriler": [{"ad": s[3], "dizin": s[4], "ceyrek": s[1]} for s in satirlar],
            "tarih": max(s[5] for s in satirlar)[:10]}


def asamalari_kur(skill, eski, asama, durum, kayit_yok):
    adlar = ASAMALAR[skill]
    if asama is None and durum != "biten" and not kayit_yok:
        return eski.get("asamalar") or [{"ad": a, "durum": "bekliyor"} for a in adlar]
    onceki = {a.get("ad"): a.get("durum") for a in eski.get("asamalar", [])}
    if asama is None:
        asama = next((a for a, d in onceki.items() if d == "suruyor"), adlar[0] if adlar else None)
    sira = adlar.index(asama) if adlar else 0
    sonuc = []
    for i, ad in enumerate(adlar):
        yeni = "bitti" if i < sira or durum == "biten" else "suruyor" if i == sira else "bekliyor"
        if ad in kayit_yok or (yeni == "bitti" and onceki.get(ad) == "kayit_yok"):
            yeni = "kayit_yok"
        sonuc.append({"ad": ad, "durum": yeni})
    return sonuc


def main():
    for akis in (sys.stdout, sys.stderr):
        akis.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("islem", choices=["yaz", "oku"])
    p.add_argument("--skill", required=True, choices=sorted(ASAMALAR))
    p.add_argument("--klasor", required=True)
    p.add_argument("--baslik")
    p.add_argument("--asama")
    p.add_argument("--durum", choices=DURUMLAR)
    p.add_argument("--beklenen")
    p.add_argument("--madde", nargs="*")
    p.add_argument("--siradaki")
    p.add_argument("--son-tarih")
    p.add_argument("--aralik")
    p.add_argument("--kayit-yok", nargs="*", default=[])
    p.add_argument("--guncelleme", help="işin gerçek güncelleme zamanı (ISO); verilmezse şimdi")
    a = p.parse_args()

    adlar = ASAMALAR[a.skill]
    for ad in [a.asama] * bool(a.asama) + a.kayit_yok:
        if ad not in adlar:
            p.error(f"'{ad}' {a.skill} aşaması değil. Aşamalar: {', '.join(adlar) or 'yok'}")
    if a.son_tarih:
        try:
            datetime.date.fromisoformat(a.son_tarih)
        except ValueError:
            p.error("--son-tarih YYYY-AA-GG biçiminde olmalı")
    if not Path(a.klasor).is_dir():
        p.error(f"klasör yok: {a.klasor}")

    veri = panel_veri()
    if not veri:
        print("Panel bu bilgisayarda bulunamadı, süreç kaydı atlandı. İşe devam edin.")
        return 0
    ident = kimlik(a.skill, a.klasor)
    eski = kayit_oku(veri, ident)
    if a.islem == "oku":
        print(json.dumps({k: v for k, v in eski.items() if k != "dergiler"}, ensure_ascii=False, indent=1)
              if eski else "Kayıt yok.")
    else:
        if not (a.baslik or eski.get("baslik")):
            p.error("ilk kayıtta --baslik gerekir")
        tam = str(Path(a.klasor).resolve())
        yeni = dict(eski)
        # Laboratuvar yalnızca ilk kayıtta, oturumun kendi üyeliğinden yazılır; sonradan başka üyelikle
        # sürdürmek işin sahibini değiştirmez. Bilinmiyorsa boş kalır, kullanıcı panelden seçer.
        lab = os.environ.get("CLAUDE_CODE_ORGANIZATION_UUID", "")
        if not eski and re.fullmatch(r"[0-9a-f-]{36}", lab):
            yeni["lab"] = lab
        yeni.update(id=ident, skill=a.skill, klasor=tam, komut=f'/{a.skill} "{tam}" işini kaldığı yerden sürdür')
        for ad, deger in (("baslik", a.baslik), ("durum", a.durum), ("beklenen", a.beklenen),
                          ("bekleyenler", a.madde), ("siradaki", a.siradaki), ("son_tarih", a.son_tarih),
                          ("aralik", a.aralik)):
            if deger is not None:
                yeni[ad] = deger
        yeni.setdefault("durum", "devam")
        if yeni["durum"] == "biten":
            yeni.update(beklenen=a.beklenen or "", bekleyenler=a.madde or [])
        yeni["asamalar"] = asamalari_kur(a.skill, eski, a.asama, a.durum, a.kayit_yok)
        yeni["guncelleme"] = a.guncelleme or datetime.datetime.now().astimezone().isoformat(timespec="seconds")
        try:
            kayit_yaz(veri, yeni)
        except OSError as hata:
            print(f"Süreç kaydı yazılamadı ({hata}). İşe devam edin, kullanıcıya bildirin.")
            return 0
        print(f"Süreç kaydı yazıldı: {ident}")
    for madde in panelde_isaretlenen(veri, ident):
        print(f"Kullanıcı panelde tamamlandı diye işaretledi (doğrulayın): {madde}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
