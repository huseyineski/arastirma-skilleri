"""Referans mektubu, CV veya araştırma özetinde dayanaksız övgü ve sıralamaları gösterir (Türkçe ve İngilizce).

  python iddia_denetle.py mektup.md
Yalnızca işaretler; dayanak uydurulmaz, ya gerçek örnek istenir ya ifade yumuşatılır. Çıkış: 0 temiz, 1 işaret var.
"""
import re, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
OVGU = r"\b(en (?:iyi|başarılı|parlak|yetenekli|çalışkan)\w*|olağanüstü|mükemmel|üstün|eşsiz|benzersiz|son derece|istisnai|parlak|öncü|dünya çapında|çığır aç\w*|best|brightest|finest|outstanding|exceptional\w*|extraordinary|unparalleled|excellent|remarkabl[ey]|world-class|groundbreaking|leading)\b"
SIRA = r"(ilk (?:yüzde|%)\s*\d+|en iyi \d+|ilk \d+ (?:öğrenci|kişi)|birincisi|top (?:\d+\s*%|\d+ percent|\d+)|\d+th percentile)"
DAYANAK = r"(örneğin|nitekim|\b\d+ (?:öğrenci|makale|proje|atıf|ders|kişi|katılımcı|yıl)\w*|[\"“”]|(?:19|20)\d\d\W*(?:'?[dt][ae]|yılında)|danışmanlığını yaptığım|for example|for instance|when (?:she|he|they)|in (?:19|20)\d\d|of the \d+|in my \d+ years|doi)"
KALIP = r"(hiç kuşkum yok|gönül rahatlığıyla|tereddütsüz|her türlü takdir\w*|I am confident that|without (?:any )?reservation|team player|hard-?working|çalışkan ve özverili)"

if len(sys.argv) != 2 or sys.argv[1].startswith("-"):
    sys.exit(__doc__)
metin = Path(sys.argv[1]).read_text(encoding="utf-8-sig")
c = [x.strip() for x in re.split(r"(?<=[.!?])\s+|\n+", metin) if x.strip()]
kucuk = lambda s: s.replace("İ", "i").replace("I", "ı") if re.search(r"[çğışöüÇĞİŞÖÜ]", metin) else s
bulgu = []
for i, s in enumerate(c):
    k = kucuk(s)
    cevre = " ".join(c[max(0, i - 1):i + 2])
    if re.search(SIRA, k, re.I) and not re.search(r"(\d+ \w+ (?:arasında|içinde)|of the \d+|among|öğrenci(?:den|nin))", k, re.I):
        bulgu.append(("SIRALAMA, kaç kişi içinde olduğu yok", s))
    elif re.search(OVGU, k, re.I) and not re.search(DAYANAK, cevre, re.I):
        bulgu.append(("ÖVGÜ, yakınında somut örnek yok", s))
    elif re.search(KALIP, k, re.I) and not re.search(DAYANAK, cevre, re.I):
        bulgu.append(("KALIP cümle", s))
for x in re.findall(r"\[[^\]]*(?:DOLDUR|EKSİK)[^\]]*\]", metin):
    bulgu.append(("DOLDURULACAK", x))
for t, s in bulgu:
    print(f"- {t}: {s[:200]}")
print(f"{len(c)} cümle, {len(bulgu)} işaret. Araç anlam bilmez: işaretsiz cümlenin doğruluğunu da kaynağından denetleyin.")
sys.exit(bool(bulgu))
