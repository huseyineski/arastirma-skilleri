"""Onam formu taslağında TİTCK asgari içerik maddelerini sözcükle arar. Ağa çıkmaz.
python onam_denetle.py onam.md|onam.docx [--klinik]
VAR, konunun geçtiğini gösterir; yeterince anlatıldığını göstermez. Çıkış: 0 hepsi var, 1 eksik, 2 okunamadı."""
import argparse, re, sys, unicodedata, zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
M = [
    ("Tarih, sürüm ve sayfa numarası", [r"tarih", r"surum|versiyon|version", r"sayfa|page"], 0),
    ("Bunun bir araştırma olduğu", [r"arastirma|calisma"], 0),
    ("Amaç", [r"\bamac"], 0),
    ("Yapılacaklar ve süre", [r"istenecek|yapilacak|islem|dolduracak|katilacak", r"\bsure|dakika|\bsaat|hafta"], 0),
    ("Riskler ve rahatsızlıklar", [r"\brisk|rahatsiz|sikinti|yan etki"], 0),
    ("Beklenen yarar", [r"\byarar|\bfayda"], 0),
    ("Ulaşılacak kişi (telefon veya e-posta)", [r"(?:\+90|\b0)?[\s(]*\d{3}[\s)]*\d{3}[\s]*\d{2}[\s]*\d{2}|\w@\w+\.\w"], 0),
    ("Gönüllülük", [r"gonullu"], 0),
    ("İstediği zaman ayrılma", [r"ayrilabil|ayrilma|cekilebil|vazgec"], 0),
    ("Hak kaybı olmadığı", [r"hak kayb|olumsuz etki|etkilemez|ceza"], 0),
    ("Baskı ve zorlama olmadığı", [r"baski|zorlama"], 0),
    ("Gizlilik", [r"gizli|anonim|kimlik bilgi"], 0),
    ("Saklama süresi ve erişim", [r"sakla|imha|yok edil|silin"], 0),
    ("İmza veya çevrimiçi onay", [r"\bimza|onayliyorum|kabul ediyorum"], 0),
    ("Her sayfada paraf", [r"paraf"], 1), ("Sigorta", [r"sigorta"], 1),
    ("Alternatif tedaviler", [r"alternatif|diger tedavi"], 1), ("Destekleyici ve sorumlu araştırmacı", [r"destekleyici|sponsor", r"sorumlu arastirmaci"], 1),
    ("Gruplara atanma olasılığı", [r"rastgele|rasgele|randomi"], 1),
]


def sade(s):
    s = unicodedata.normalize("NFKD", s.replace("İ", "i").replace("I", "i").replace("ı", "i").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("dosya", type=Path); p.add_argument("--klinik", action="store_true"); a = p.parse_args()
    try:
        if a.dosya.suffix.lower() == ".docx":
            z = zipfile.ZipFile(a.dosya)
            ham = " ".join(z.read(n).decode("utf-8") for n in z.namelist() if re.match(r"word/(document|header\d*|footer\d*)\.xml", n))
            ham = re.sub(r"<[^>]+>", "", re.sub(r"</w:p>", "\n", ham))
        else:
            ham = a.dosya.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError, zipfile.BadZipFile) as e:
        print("HATA:", e); return 2
    bos = re.findall(r"\[[^\]\n]{2,80}\]", ham)
    t, eksik = sade(ham), 0
    for ad, ara, klinik in M:
        if klinik and not a.klinik:
            continue
        ok = all(re.search(x, t) for x in ara); eksik += not ok
        print(("VAR   " if ok else "EKSIK ") + ad)
    if re.search(r"hicbir risk|risk yoktur|riski yoktur|risk bulunmamaktadir", t):
        print("UYARI  'risk yok' ifadesi var: gerçek riski ve önlemi yazın")
    if re.search(r"anonim", t) and re.search(r"ad(?:i|iniz)? ?(?:ve)? ?soyad|e-?posta adres|telefon numara", t):
        print("UYARI  hem 'anonim' hem kimlik bilgisi geçiyor: çelişki olup olmadığına bakın")
    if bos:
        print("DOLDURULACAK:", "; ".join(dict.fromkeys(bos)))
    ort = [len(c.split()) for c in re.split(r"[.!?\n]+", ham) if len(c.split()) > 2]
    if ort and sum(ort) / len(ort) > 17:
        print(f"UYARI  ortalama cümle {sum(ort) / len(ort):.0f} sözcük: kısaltın")
    return 1 if eksik or bos else 0


if __name__ == "__main__":
    sys.exit(main())
