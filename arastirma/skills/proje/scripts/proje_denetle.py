"""TÜBİTAK önerisinin sözcük sınırlarını, iş paketlerini ve tavanları denetler. Ağa çıkmaz.
python proje_denetle.py oneri.md is_paketleri.json
Sınırlar 2026-09-23'te okundu (aşağıdaki tablo); önce canlı sayfayla karşılaştırın. Çıkış: 0 sorun yok, 1 var, 2 hata."""
import json, re, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
# program: (süre ay, bütçe TL, yıllık mı, {başlıkta geçen ifade: (en az, en çok)}, bulunması gereken başlıklar)
P = {
    "1001": (36, 3_000_000, False, {"özet": (150, 600), "abstract": (150, 600)},
             ["özgün değer", "araştırma sorusu|hipotez", "amaç ve hedef", "yöntem", "proje yönetimi", "araştırma olanakları", "yaygın etki", "çıktı", "etkiler", "yayılım", "kaynak", "bütçe"]),
    "1002-A": (12, 150_000, True, {"konunun önemi": (1000, 3500), "amaç ve hedef": (100, 1000), "yöntem": (750, 3000), "çıktı, etki": (100, 400), "diğer konular": (0, 250)},
               ["konunun önemi", "amaç ve hedef", "yöntem", "proje yönetimi", "çıktı, etki", "kaynak", "bütçe"]),
    "3501": (36, 1_500_000, False, {"yüksek lisans tezi": (0, 150), "doktora": (50, 350), "özgün değer": (1000, 4000), "araştırma sorusu": (100, 400), "amaç ve hedef": (150, 500), "yöntem": (1000, 3750),
             "kariyer geliştirme": (250, 700), "öngörülen etkiler": (50, 400), "hedef kitle": (10, 125), "beklenen kazanım": (10, 125), "kullanılacak araçlar": (5, 100), "zamanlama": (5, 75), "diğer konular": (0, 500)},
             ["doktora", "özgün değer", "araştırma sorusu", "amaç ve hedef", "yöntem", "proje yönetimi", "kariyer geliştirme", "çıktı", "öngörülen etkiler", "hedef kitle", "zamanlama", "kaynak", "bütçe"]),
}
DEGIL = r"literatür tara|alan ?yazın|rapor yaz|raporlama|makale yaz|yayılım|satın ?al|yayın hazır"


def kucuk(s):
    return s.replace("İ", "i").replace("I", "ı").lower()


def main():
    if len(sys.argv) != 3:
        print(__doc__); return 2
    try:
        m = Path(sys.argv[1]).read_text(encoding="utf-8-sig"); d = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8-sig"))
        sure, tavan, yillik, sinir, gerek = P[str(d["program"]).upper()]
        ay, butce, pk = int(d["sure_ay"]), float(d["butce"]), d["paketler"]
        for x in pk:
            x["bas"], x["bit"], x["onem"] = int(x["bas"]), int(x["bit"]), float(x["onem"])
    except (OSError, KeyError, ValueError, TypeError) as e:
        print("HATA:", repr(e), "(program 1001, 1002-A veya 3501; sure_ay, butce, paketler[no, ad, bas, bit, onem])"); return 2
    b = []
    par = re.split(r"^(#+)[ \t]+(.+)$", m, flags=re.M)
    bol = [(len(par[i]), kucuk(par[i + 1]).strip(), par[i + 2]) for i in range(1, len(par), 3)]
    # "Özgün değer" gibi üst başlığın sınırı, sınırı ayrı verilen alt başlıkları saymaz
    ozel = lambda ad: next((s for s in sinir if s in ad), None)
    for s, (az, cok) in sinir.items():
        i = next((i for i, x in enumerate(bol) if s in x[1]), None)
        if i is None:
            b += [f"başlık yok: {s}"] if az else []
            continue
        metin, j = bol[i][2], i + 1
        while j < len(bol) and bol[j][0] > bol[i][0]:
            if ozel(bol[j][1]) not in (None, s):
                k = bol[j][0]; j += 1
                while j < len(bol) and bol[j][0] > k:
                    j += 1
                continue
            metin += " " + bol[j][2]; j += 1
        n = len(re.findall(r"\w+(?:['’-]\w+)*", re.sub(r"^\s*anahtar kelimeler.*|^\s*keywords.*", "", metin, flags=re.M | re.I)))
        print(f"{s}: {n} sözcük (sınır {az}-{cok})")
        if n > cok or n < az:
            b.append(f"{s}: {n} sözcük, sınır {az}-{cok}")
    for g in gerek:
        if g not in sinir and not any(re.search(g, x[1]) for x in bol):
            b.append(f"başlık yok: {g}")
    if ay > sure:
        b.append(f"süre {ay} ay, tavan {sure}")
    t = tavan * max(1, ay / 12) if yillik else tavan
    if butce > t:
        b.append(f"bütçe {butce:,.0f} TL, tavan {t:,.0f} TL")
    if abs(sum(x["onem"] for x in pk) - 100) > .01:
        b.append(f"iş paketlerinin önem toplamı %{sum(x['onem'] for x in pk):g}, 100 olmalı")
    dolu = set()
    for x in pk:
        ad = f"İP{x.get('no')} {x.get('ad', '')}"
        if not 1 <= x["bas"] <= x["bit"] <= ay:
            b.append(f"{ad}: aylar {x['bas']}-{x['bit']} proje süresine uymuyor")
        dolu |= set(range(x["bas"], x["bit"] + 1))
        for k in ("hedef", "olcut", "cikti", "b_plani"):
            if not str(x.get(k) or "").strip():
                b.append(f"{ad}: {k} boş")
        if re.search(DEGIL, kucuk(str(x.get("ad", "")))):
            b.append(f"{ad}: literatür, rapor, yayılım, makale yazma ve satın alma iş paketi sayılmaz")
        if x.get("olcut") and not re.search(r"\d", str(x["olcut"])):
            b.append(f"{ad}: başarı ölçütünde sayı yok, ölçülebilir mi?")
    if set(range(1, ay + 1)) - dolu:
        b.append(f"iş paketi olmayan aylar: {sorted(set(range(1, ay + 1)) - dolu)}")
    bos = re.findall(r"\[(?:DOLDURULACAK|GİZLİ)[^\]]*\]", m)
    if bos:
        b.append(f"{len(bos)} doldurulacak yer var")
    print("\nZaman çizelgesi (her sütun bir ay)")
    for x in pk:
        print(f"İP{x.get('no'):<3}", "".join("█" if x["bas"] <= a <= x["bit"] else "·" for a in range(1, ay + 1)), f"%{x['onem']:g}")
    print(*(["", "SORUNLAR:"] + ["- " + x for x in b] if b else ["", "Sorun bulunmadı. Sayfa sayısını ve yazı tipini formda elle denetleyin."]), sep="\n")
    return 1 if b else 0


if __name__ == "__main__":
    sys.exit(main())
