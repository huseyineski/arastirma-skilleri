"""Çevrilen makaleyi özgün metinle karşılaştırır: sayı, p işareti, atıf, DOI, tablo/şekil no, başlık ve paragraf yapısı, terimler.
python ceviri_denetle.py ozgun.md ceviri.md --yon tr-en [--sozluk sozluk.csv] [--cikti ceviri_denetimi.md]
--yon: tr-en veya en-tr. Dosyalar .md veya .txt; Word'ü önce konu/scripts/dosya_oku.py ile metne çevirin.
sozluk.csv sütunları: ozgun,ceviri[,not]. Birden çok karşılık | ile ayrılır. Kurum adları da yazılır (MEB,MoNE).
Çıkış kodu: 0 fark yok, 1 fark var, 2 kullanım hatası.
Anlamı denetlemez: olumsuzluk, neden-sonuç ve kesinlik düzeyi için istemler/ceviri_denetim.md kullanılır. Ağa çıkmaz."""
import argparse, collections, csv, html, re, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
AYLAR = {"tr": "ocak şubat mart nisan mayıs haziran temmuz ağustos eylül ekim kasım aralık".split(),
         "en": "january february march april may june july august september october november december".split()}
SOZ = {"tr": {"bir": 1, "iki": 2, "üç": 3, "dört": 4, "beş": 5, "altı": 6, "yedi": 7, "sekiz": 8, "dokuz": 9, "on": 10, "yirmi": 20,
              "otuz": 30, "kırk": 40, "elli": 50, "altmış": 60, "yetmiş": 70, "seksen": 80, "doksan": 90, "yüz": 100, "bin": 1000,
              "birinci": 1, "ikinci": 2, "üçüncü": 3, "dördüncü": 4, "beşinci": 5, "altıncı": 6, "yedinci": 7, "sekizinci": 8,
              "dokuzuncu": 9, "onuncu": 10, "ilk": 1, "tek": 1, "yarısı": 50, "çift": 2},
       "en": {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
              "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
              "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90, "hundred": 100,
              "thousand": 1000, "first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8,
              "ninth": 9, "tenth": 10, "once": 1, "twice": 2, "half": 50, "single": 1, "both": 2}}
BAG = {"ve", "and", "vd", "ark", "et", "al", "diğerleri", "arkadaşları", "colleagues", "others", "aktaran", "cited", "in", "as", "by", "de", "da",
       "van", "von", "der", "den", "la", "le", "göre", "bkz", "see", "e.g", "örn", "ile", "with"}
ETIKET = {"tablo": "tablo", "table": "tablo", "çizelge": "tablo", "şekil": "sekil", "figure": "sekil", "fig": "sekil", "ek": "ek",
          "appendix": "ek", "denklem": "denklem", "eşitlik": "denklem", "equation": "denklem"}
EKSI = "−–"
BUYUK = "A-ZÇĞİÖŞÜÂÎÛÀ-ÖØ-Þ"


def kucult(s, dil="tr"):
    return (s.replace("İ", "i").replace("I", "ı") if dil == "tr" else s.replace("İ", "i")).lower()


def katla(s):
    """Ad karşılaştırması için: büyük/küçük ve İ/I/ı farkını yok sayar, harf işaretlerini korur."""
    return s.replace("İ", "i").replace("I", "i").replace("ı", "i").lower()


# ---------- sayılar ----------
def yalin(tam, kesir=""):
    t = re.sub(r"\D", "", tam).lstrip("0") or "0"
    return t + ("." + kesir if kesir else "")


def anlamlar(s, dil):
    """Bir yazımın olası okunuşları; ilki o dilin kuralına göre olandır. Her okunuş, sayılar demetidir."""
    s = s.strip()
    if re.fullmatch(r"\d+", s):
        return [(yalin(s),)]
    if m := re.fullmatch(r"[.,](\d+)", s):
        return [("0." + m[1],)]
    on, bin_ = (",", ".") if dil == "tr" else (".", ",")
    b = []
    if re.fullmatch(r"[1-9]\d{0,2}(?:%s\d{3})+(?:%s\d+)?" % (re.escape(bin_), re.escape(on)), s):
        p = s.split(on)
        b.append((yalin(p[0]), ) if len(p) == 1 else (yalin(p[0], p[1]),))
    if s.count(on) == 1 and bin_ not in s:
        b.append((yalin(*s.split(on)),))
    if s.count(bin_) == 1 and on not in s:
        b.append((yalin(*s.split(bin_)),))              # öteki dilin ondalık yazımı
    if re.fullmatch(r"[1-9]\d{0,2}(?:%s\d{3})+" % re.escape(on), s):
        b.append((yalin(s),))
    b.append(tuple(yalin(x) for x in re.split(r"[.,]", s) if x))   # liste: F(2,45), 1.2.3
    return list(dict.fromkeys(b))


def ters_ondalik(s, dil):
    """Hedef metinde öteki dilin ondalık ayırıcısı: İngilizcede 3,45; Türkçede 3.45."""
    s = s.lstrip("-")
    return bool(re.fullmatch(r"\d+,\d+" if dil == "en" else r"\d+\.\d+", s)) and not re.fullmatch(r"[1-9]\d{0,2}[.,]\d{3}", s)


SAYI = re.compile(r"(?<![\w.,])[.,]\d+|\d+(?:[.,]\d+)*")


def tarihler(m, dil):
    """Tarihleri ortak biçime çevirip metinden çıkarır."""
    t = []

    def ekle(g, a, y):
        t.append(f"{int(y)}-{int(a):02d}-{int(g):02d}")
        return " "
    d = kucult(m, dil)
    if len(d) != len(m):
        d = m.lower() if len(m.lower()) == len(m) else m
    kes = []
    for x in re.finditer(r"\b(\d{1,2})[./](\d{1,2})[./]((?:19|20)\d\d)\b", d):
        if int(x[2]) <= 12 and int(x[1]) <= 31:
            ekle(x[1], x[2], x[3]); kes.append(x.span())
    ay = "|".join(AYLAR[dil])
    for x in re.finditer(r"\b(\d{1,2})\s+(%s)\s+((?:19|20)\d\d)\b" % ay, d):
        ekle(x[1], AYLAR[dil].index(x[2]) + 1, x[3]); kes.append(x.span())
    if dil == "en":
        for x in re.finditer(r"\b(%s)\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+((?:19|20)\d\d)\b" % ay, d):
            ekle(x[2], AYLAR[dil].index(x[1]) + 1, x[3]); kes.append(x.span())
    for a, b in kes:
        m = m[:a] + " " * (b - a) + m[b:]
    return t, m


def sayilar(m, dil):
    c = []
    for x in SAYI.finditer(m):
        s = x[0]
        once = m[:x.start()]
        if once[-1:] and once[-1] in "-" + EKSI and (len(once) == 1 or once[-2] in " =(<>[;,:|≤≥"):
            isaret = "-"
        else:
            isaret = ""
        a = [tuple([isaret + d[0], *d[1:]]) for d in anlamlar(s, dil)]
        son = m[x.end():x.end() + 12]
        yuzde = bool(re.search(r"(%|yüzde)\s*$", once, re.I) or re.match(r"\s*(%|percent|per cent)", son, re.I))
        c.append({"yazim": isaret + s, "a": a, "yuzde": yuzde, "yer": m[max(0, x.start() - 25):x.end() + 15].strip()})
    return c


def eslestir(k, h):
    """Önce dilin kuralına uyan okunuş, sonra öteki okunuşlar. Kalanları döndürür."""
    k, h, zayif, cift = list(k), list(h), [], []
    for tam in (True, False):
        for x in list(k):
            for y in h:
                if x["a"][0] == y["a"][0] if tam else set(x["a"]) & set(y["a"]):
                    k.remove(x), h.remove(y), cift.append((x, y))
                    if not tam:
                        zayif.append((x, y))
                    break
    # biri "2,45" gibi tek parça, öteki "2" ve "45" olarak ayrı yazılmış
    for a, b in ((k, h), (h, k)):
        for x in list(a):
            for d in x["a"]:
                if len(d) < 2:
                    continue
                kalan, bul = list(b), []
                for s in d:
                    y = next((y for y in kalan if y["a"][0] == (s,)), None)
                    if not y:
                        break
                    kalan.remove(y), bul.append(y)
                else:
                    a.remove(x)
                    for y in bul:
                        b.remove(y)
                    break
    return k, h, zayif, cift


def sozcukle(kalan, metin, dil):
    """Karşı metinde yazıyla geçen sayıyı düşer: '3 okul' -> 'three schools'."""
    sz = collections.Counter(re.findall(r"[^\W\d_]+", kucult(metin, dil)))
    deger = collections.Counter()
    for s, n in sz.items():
        for kok in ([s] + ([s[:i] for i in range(len(s) - 1, 2, -1)] if dil == "tr" else [])):
            if kok in SOZ[dil]:
                deger[SOZ[dil][kok]] += n
                break
    d = kucult(metin, dil).replace("-", " ")
    for a, b in re.findall(r"\b(\w+) (\w+)\b", d) + re.findall(r"\b\w+ (\w+) (\w+)\b", d):
        x, y = SOZ[dil].get(a, 0), SOZ[dil].get(b, 0)
        if x in range(10, 100, 10) and 0 < y < 10:
            deger[x + y] += 1
        elif 0 < x < 100 and y in (100, 1000):
            deger[x * y] += 1
    son = []
    for x in kalan:
        v = x["a"][0][0]
        if len(x["a"][0]) == 1 and v.isdigit() and deger[int(v)] > 0:
            deger[int(v)] -= 1
        else:
            son.append(x)
    return son


# ---------- atıf, işaret, adres, etiket ----------
YIL = r"(?:1[5-9]\d\d|20\d\d)[a-z]?|t\.y\.|n\.d\.|baskıda|in press"


def atiflar(m):
    """(yıla en yakın soyad, yıl) çiftleri. Kural: 'Yılmaz ve Demir (2020)' -> (demir, 2020)."""
    c = []
    for x in re.finditer(r"(?<![\w./-])(%s)(?![\w/]|-\d)" % YIL, m):
        yil = {"t.y.": "nd", "n.d.": "nd", "baskıda": "press", "in press": "press"}.get(x[1], x[1])
        once = m[max(0, x.start() - 90):x.start()]
        ic = once.rfind("(") > once.rfind(")") or once.rfind("[") > once.rfind("]")
        if not ic:
            continue
        # aynı yazarın ikinci yılı: (Yılmaz, 2019, 2020)
        once = re.sub(r"(?:(?:%s)\s*[,;&]\s*)+$" % YIL, "", once)
        s = re.split(r"[;:.!?](?=\s)(?<!vd\.)(?<!ark\.)(?<!al\.)(?<!\b[%s]\.)" % BUYUK, once)[-1]
        s = re.sub(r"['’]\w+", "", s)
        ad = None
        for w in reversed(re.findall(r"[^\W\d_](?:[\w.-]*\w)?", s)):
            if w[0].isupper() and kucult(w) not in BAG and len(w) > 1:
                ad = w
                break
            if kucult(w).strip(".") not in BAG:
                break
        if ad:
            c.append((katla(ad), yil))
    return collections.Counter(c)


def anahtarlar(m):
    return collections.Counter(re.findall(r"(?<![\w.])@([\w][\w:.-]*\w)", re.sub(r"\S+@\S+\.\w+", " ", m)))


def isaretler(m, dil):
    """p < ,05 gibi karşılaştırmalar: (simge, işaret, değer)."""
    c = []
    m = re.sub(r"[*_$\\]", "", m).replace("&lt;", "<").replace("&gt;", ">").replace("<=", "≤").replace(">=", "≥")
    for x in re.finditer(r"([^\W\d_]{1,3}²?)?\s*([<>≤≥])\s*(\d*[.,]?\d+)", m):
        c.append((x[2], anlamlar(x[3], dil)[0]))
    return collections.Counter(c)


def adresler(m):
    d = re.findall(r"10\.\d{4,9}/[^\s\])>\"]+", m)
    u = [x for x in re.findall(r"https?://[^\s\])>\"]+", m) if "10." not in x]
    return collections.Counter(re.sub(r"[.,;)]+$", "", x).lower() for x in d + u)


def etiketler(m):
    c = collections.Counter()
    for a, n in re.findall(r"\b([^\W\d_]+)\.?\s+(\d+|[A-H])\b", m):
        if (e := ETIKET.get(kucult(a))) and (n.isdigit() or e == "ek"):
            c[(e, n)] += 1
    for n, a in re.findall(r"\b(\d+)\s*(?:numaralı|no'lu|nolu)\s+([^\W\d_]+)", m):
        if e := ETIKET.get(kucult(a)):
            c[(e, n)] += 1
    return c


# ---------- yapı ----------
def bloklar(yol):
    m = html.unescape(html.unescape(Path(yol).read_text(encoding="utf-8-sig")))
    m = re.sub(r"<!--.*?-->", "", m, flags=re.S).replace("\r\n", "\n").replace("\u00a0", " ")
    c = []
    for p in re.split(r"\n\s*\n", m):
        satir = [s for s in p.split("\n") if s.strip()]
        for s in satir:
            tur = "baslik" if re.match(r"#{1,6}\s", s) else "tablo" if s.lstrip().startswith("|") else \
                "liste" if re.match(r"\s*([-*+]\s|\d+[.)]\s+[^a-zçğıöşü])", s) else "metin"
            if tur == "tablo" and re.fullmatch(r"[\s|:-]+", s):
                continue
            if c and tur == "metin" and s is not satir[0] and c[-1]["tur"] in ("metin", "liste"):
                c[-1]["m"] += " " + s.strip()
            else:
                c.append({"tur": tur, "duzey": len(s) - len(s.lstrip("#")) if tur == "baslik" else 0,
                          "m": re.sub(r"^\s*\d+[.)]\s", "", s) if tur == "liste" else s.strip()})
    return c


def bolumle(b):
    c = [{"ad": "(baş)", "duzey": 0, "b": []}]
    for x in b:
        if x["tur"] == "baslik":
            c.append({"ad": x["m"].lstrip("# "), "duzey": x["duzey"], "b": []})
        c[-1]["b"].append(x)
    return c


def birimler(k, h):
    """Karşılaştırılacak (yer, özgün, çeviri) üçlüleri; yapı uymuyorsa daha geniş birime düşer."""
    kb, hb, fark = bolumle(k), bolumle(h), []
    if [x["duzey"] for x in kb] != [x["duzey"] for x in hb]:
        fark.append(f"Başlık yapısı farklı: özgün {len(kb) - 1}, çeviri {len(hb) - 1} başlık. Karşılaştırma bütün metin üzerinden yapıldı.")
        fark.append("Özgün: " + " / ".join(x["ad"] for x in kb[1:]))
        fark.append("Çeviri: " + " / ".join(x["ad"] for x in hb[1:]))
        return [("bütün metin", "\n".join(x["m"] for x in k), "\n".join(x["m"] for x in h))], fark
    c = []
    for a, b in zip(kb, hb):
        ta, tb = [x["tur"] for x in a["b"]], [x["tur"] for x in b["b"]]
        if ta == tb:
            c += [(f"{a['ad'][:50]}, {i + 1}. parça", x["m"], y["m"]) for i, (x, y) in enumerate(zip(a["b"], b["b"]))]
        else:
            s = lambda t: ", ".join(f"{n} {k}" for k, n in collections.Counter(t).items())
            fark.append(f"\"{a['ad'][:50]}\" bölümünde parça sayısı farklı: özgün {s(ta)}; çeviri {s(tb)}. Atlanan veya bölünen paragraf olabilir.")
            c.append((a["ad"][:50] + ", bölümün tamamı", "\n".join(x["m"] for x in a["b"]), "\n".join(x["m"] for x in b["b"])))
    return c, fark


def oku_sozluk(yol):
    if not yol:
        return []
    with open(yol, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        if not {"ozgun", "ceviri"} <= set(r.fieldnames or []):
            raise ValueError("sozluk.csv sütunları ozgun,ceviri olmalı")
        return [([y.strip() for y in x["ozgun"].split("|") if y.strip()], [y.strip() for y in x["ceviri"].split("|") if y.strip()])
                for x in r if (x["ozgun"] or "").strip() and (x["ceviri"] or "").strip()]


def gecer(terim, metin, dil):
    """Terim metinde var mı; kısaltma büyük harfe duyarlı, diğerleri çekim ekine açık."""
    if len(terim) > 1 and terim.isupper():
        return bool(re.search(r"(?<!\w)%s(?![^\W\d_]*[%s])" % (re.escape(terim), BUYUK), metin))
    t = kucult(terim, dil).split()
    if dil == "en":
        t[-1] = re.sub(r"(ies|y|s)$", "", t[-1]) if len(t[-1]) > 3 else t[-1]
        return bool(re.search(r"\b" + r"[\s-]+".join(map(re.escape, t)) + r"\w{0,3}\b", kucult(metin, "en")))
    d = [re.escape(x[:-1]) + (r"[%s]" % (x[-1] + {"k": "ğ", "ç": "c", "p": "b", "t": "d"}.get(x[-1], ""))) + r"\w*" if len(x) > 2
         else re.escape(x) + r"\w*" for x in t]
    return bool(re.search(r"\b" + r"\s+".join(d), kucult(metin, "tr")))


# ---------- denetim ----------
def denetle(ozgun, ceviri, yon, sozluk=()):
    kd, hd = yon.split("-")
    k, h = bloklar(ozgun), bloklar(ceviri)
    if not k or not h:
        raise ValueError("dosyalardan biri boş")
    bir, yapi = birimler(k, h)
    hata, uyari = [], []
    say = collections.Counter()
    kurum = {katla(a): {katla(b) for b in cs} for os_, cs in sozluk for a in os_}
    for yer, a, b in bir:
        H = lambda tur, x: hata.append((yer, tur, x))
        U = lambda tur, x: uyari.append((yer, tur, x))
        # adresler
        x, y = adresler(a), adresler(b)
        say["adres"] += sum(x.values())
        for d in (x - y):
            H("DOI veya adres", f"çeviride yok veya farklı: {d}")
        for d in (y - x):
            H("DOI veya adres", f"özgünde yok: {d}")
        a2, b2 = (re.sub(r"https?://\S+|10\.\d{4,9}/\S+", " ", z) for z in (a, b))
        # atıflar
        x, y = anahtarlar(a2), anahtarlar(b2)
        say["atıf"] += sum(x.values())
        for d, n in (x - y).items():
            H("Atıf", f"çeviride eksik: @{d}" + (f" ({n} kez)" if n > 1 else ""))
        for d in (y - x):
            H("Atıf", f"özgünde yok: @{d}")
        x, y = atiflar(a2), atiflar(b2)
        say["atıf"] += sum(x.values())
        ex, fz = list((x - y).elements()), list((y - x).elements())
        for s in list(ex):                       # sözlükteki kurum adı veya ayrı seçilmiş ortak yazar
            for t in fz:
                karsilik = {w for v in kurum.get(s[0], ()) for w in v.split()} | kurum.get(s[0], set())
                if s[1] == t[1] and t[0] in karsilik:
                    ex.remove(s), fz.remove(t)
                    break
        for s in ex:
            H("Atıf", f"çeviride bulunamadı: {s[0].title()}, {s[1]}" + (f" (çeviride aynı yılla: {', '.join(t[0].title() for t in fz if t[1] == s[1])})" if any(t[1] == s[1] for t in fz) else ""))
        for t in fz:
            if not any(t[1] == s[1] for s in ex):
                H("Atıf", f"özgünde bulunamadı: {t[0].title()}, {t[1]}")
        a2, b2 = (re.sub(r"@[\w][\w:.-]*\w", " ", z) for z in (a2, b2))
        # karşılaştırma işaretleri
        x, y = isaretler(a2, kd), isaretler(b2, hd)
        say["işaret"] += sum(x.values())
        if x != y:
            g = lambda c: ", ".join(f"{o} {'/'.join(v)}" for o, v in c.elements()) or "yok"
            H("İşaret", f"özgün: {g(x - y)}; çeviri: {g(y - x)}")
        # tarih ve sayı
        tx, a3 = tarihler(a2, kd)
        ty, b3 = tarihler(b2, hd)
        if collections.Counter(tx) != collections.Counter(ty):
            H("Tarih", f"özgün: {', '.join(tx) or 'yok'}; çeviri: {', '.join(ty) or 'yok'}")
        sx, sy = sayilar(a3, kd), sayilar(b3, hd)
        say["sayı"] += len(sx) + len(tx)
        kx, ky, zayif, cift = eslestir(sx, sy)
        kx, ky = sozcukle(kx, b3, hd), sozcukle(ky, a3, kd)
        for s in kx:
            H("Sayı", f"çeviride yok: {s['yazim']} (…{s['yer']}…)")
        for s in ky:
            H("Sayı", f"özgünde yok: {s['yazim']} (…{s['yer']}…)")
        for s, t in cift:
            if (s, t) in zayif or ters_ondalik(t["yazim"], hd):
                U("Ondalık yazımı", f"{s['yazim']} -> {t['yazim']}: aynı sayı mı, hedef dilin biçimine uygun mu bakın")
        if a.startswith("|") and b.startswith("|") and not kx and not ky and [s["a"][0] for s in sx] != [t["a"][0] for t in sy] and not zayif:
            H("Tablo sırası", f"satırdaki sayıların sırası farklı: {' / '.join(s['yazim'] for s in sx)} -> {' / '.join(t['yazim'] for t in sy)}")
        if not kx and not ky:
            px, py = sum(s["yuzde"] for s in sx), sum(s["yuzde"] for s in sy)
            if px != py:
                U("Yüzde", f"özgünde {px}, çeviride {py} sayının yanında yüzde işareti var")
        # etiketler
        x, y = etiketler(a2), etiketler(b2)
        if set(x) != set(y):
            g = lambda c: ", ".join(f"{e} {n}" for e, n in sorted(c)) or "yok"
            H("Tablo/şekil no", f"özgün: {g(set(x) - set(y))}; çeviri: {g(set(y) - set(x))}")
        # köşeli notlar
        if (n1 := len(re.findall(r"\[EKSİK", a))) != (n2 := len(re.findall(r"\[EKSİK|\[MISSING", b))):
            H("Eksik notu", f"özgünde {n1}, çeviride {n2} [EKSİK] notu")
        # terimler
        for os_, cs in sozluk:
            if any(gecer(o, a, kd) for o in os_):
                say["terim"] += 1
                if not any(gecer(c, b, hd) for c in cs):
                    U("Terim", f"\"{os_[0]}\" için \"{' | '.join(cs)}\" bulunamadı")
        # çevrilmeden kalan
        if len(a) > 60 and re.sub(r"\W+", "", a.lower()) == re.sub(r"\W+", "", b.lower()) and not re.search(r"10\.\d{4}|\((?:%s)\)" % YIL, a):
            U("Çevrilmemiş", "metin özgünle aynı")
        elif hd == "en" and not re.search(r"\(\s*(?:%s)\s*\)\.\s" % YIL, b):
            z = re.findall(r"\b(ve|ile|için|olarak|göre|bir|bu|vd|tablo|şekil|sd|ort)\b", re.sub(r"[\"“][^\"”]*[\"”]|\*[^*]+\*", " ", b).lower())
            z = [w for w in z if w != "sd" or re.search(r"\bsd\b", b)]
            if z:
                U("Çevrilmemiş", "Türkçe kalmış olabilir: " + ", ".join(sorted(set(z))))
    return bir, yapi, hata, uyari, say


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("ozgun"), a.add_argument("ceviri")
    a.add_argument("--yon", required=True, choices=["tr-en", "en-tr"])
    a.add_argument("--sozluk"), a.add_argument("--cikti")
    a = a.parse_args()
    for y in (a.ozgun, a.ceviri):
        if Path(y).suffix.lower() not in (".md", ".txt"):
            print(f"HATA: {y}: .md veya .txt verin"); return 2
    try:
        bir, yapi, hata, uyari, say = denetle(a.ozgun, a.ceviri, a.yon, oku_sozluk(a.sozluk))
    except (OSError, ValueError, UnicodeDecodeError) as e:
        print(f"HATA: {e}"); return 2
    c = ["# Çeviri denetimi", "", f"Özgün: {Path(a.ozgun).name} · Çeviri: {Path(a.ceviri).name} · {a.yon}",
         f"Karşılaştırılan: {len(bir)} parça, {say['sayı']} sayı, {say['atıf']} atıf, {say['işaret']} karşılaştırma işareti, {say['adres']} adres"
         + (f", {say['terim']} terim kullanımı" if a.sozluk else "; sözlük verilmedi, terimler denetlenmedi"), ""]
    if yapi:
        c += ["## Yapı farkı", ""] + [f"- {x}" for x in yapi] + [""]
    for ad, l in (("Fark (düzelt veya nedenini yaz)", hata), ("Gözle bakılacak", uyari)):
        if l:
            c += [f"## {ad}: {len(l)}", "", "| Yer | Tür | Bulgu |", "|---|---|---|"]
            c += ["| " + " | ".join(str(y).replace("|", "/").replace("\n", " ") for y in x) + " |" for x in l] + [""]
    if not (yapi or hata or uyari):
        c += ["Fark bulunmadı.", ""]
    c.append("Bu denetim anlamı ölçmez. Olumsuzluk, neden-sonuç dili ve kesinlik düzeyi ayrıca okunmalıdır.")
    m = "\n".join(c)
    if a.cikti:
        Path(a.cikti).write_text(m + "\n", encoding="utf-8")
    print(m)
    return 1 if yapi or hata else 0


if __name__ == "__main__":
    sys.exit(main())
