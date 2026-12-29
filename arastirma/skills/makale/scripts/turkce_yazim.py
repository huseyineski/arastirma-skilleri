"""Türkçe metinde APA 7 atıf ve kısaltma hatalarını bulur. Ağa çıkmaz. Bulgu ipucudur; elle bakmadan değiştirme.
python turkce_yazim.py taslak.md
Çıkış kodu: 0 bulgu yok, 1 var, 2 dosya okunamadı. (AlterLab tr_apa_lint.py fikrinden yeniden yazıldı, MIT)"""
import re, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
H = "A-ZÇĞİÖŞÜa-zçğıöşüâîû"
KURAL = [
    (r"\bet al\b\.?", "'vd.' veya 've ark.'"),
    (r"\bn\.\s?d\.", "'t.y.' (tarih yok)"),
    (r"(?<![/.\w])pp?\.\s*\d", "'s. 5' veya 'ss. 5-9'"),
    (r"\bTrans\.", "'Çev.'"), (r"\bEds\.", "'Ed.' veya 'Haz.'"),
    (r"(?i)\bas cited in\b", "'aktaran'"), (r"(?i)\bretrieved from\b", "adres doğrudan yazılır veya 'Erişim adresi'"),
    (rf"\([^()]*[{H}]+ and [{H}]+, (?:\d{{4}}|t\.y\.)[^()]*\)", "ayraç içinde '&'"),
    (rf"\([^()]*[{H}]+ ve (?!ark)[{H}]+, (?:\d{{4}}|t\.y\.)[^()]*\)", "ayraç içindeki iki yazar arasında '&' (dergi 've' istiyorsa olduğu gibi kalsın)"),
    (rf"[{H}]+ & [{H}]+(?: vd\.)? \(\d{{4}}", "cümle içinde 've'"),
    (r"\bs\.\s*\d+\s*[-–]\s*\d+", "sayfa aralığında 'ss.'"),
    (r"\bvd(?![.\w])", "'vd.' (noktalı)"),
    (r"(?<![\w.])\.\d+", "Türkçede ondalık '0,05'; APA biçimi isteyen dergide '.05'. Tek biçim kullan"),
]


def main():
    if len(sys.argv) != 2:
        print(__doc__); return 2
    try:
        m = Path(sys.argv[1]).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as e:
        print("HATA:", e); return 2
    b = []
    for i, satir in enumerate(m.splitlines(), 1):
        t = re.sub(r"https?://\S+|\b10\.\d{4,9}/\S+", lambda x: " " * len(x.group()), satir)
        for d, o in KURAL:
            b += [(i, x.group()[:60], o) for x in re.finditer(d, t)]
    if re.search(r"\bve ark\.", m) and re.search(r"\bvd\.", m):
        b.append(("-", "ve ark. + vd.", "ikisi birden var, birini seç"))
    if re.search(r"\d,\d", re.sub(r"\([^)]*\)", "", m)) and re.search(r"\b\d\.\d", re.sub(r"https?://\S+|10\.\d+/\S+", "", m)):
        b.append(("-", "0,5 ve 0.5", "ondalık ayracı karışık olabilir, tek biçim kullan"))
    for x in b:
        print(f"{x[0]}: {x[1]!r} -> {x[2]}")
    print(f"{len(b)} bulgu")
    return 1 if b else 0


if __name__ == "__main__":
    sys.exit(main())
