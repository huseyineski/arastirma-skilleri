"""Hakem yorumlarının atlanmadığını ve yanıtların makalede karşılığı olduğunu denetler. Dışarıya veri göndermez.
python yorum_denetle.py --mektup mektup.md --yorumlar yorumlar.json [--yanit yanit_mektubu.md] [--makale makale_v2.md]
Çıkış kodu: 0 açık madde yok, 1 var, 2 kullanım hatası."""
import argparse, json, re, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
KARAR = {"kabul", "kismen", "ret", "aciklama"}


def sade(s):
    """Boşluk, tırnak, tire ve işaretleme farklarını yok sayar."""
    s = s.translate(str.maketrans({"“": '"', "”": '"', "’": "'", "‘": "'", "–": "-", "—": "-", "\u00a0": " "}))
    return re.sub(r"\s+", " ", re.sub(r"(?m)^\s*>+ ?|[*_`#]", "", s)).strip()


def main():
    p = argparse.ArgumentParser()
    for x, z in (("--mektup", True), ("--yorumlar", True), ("--yanit", False), ("--makale", False)):
        p.add_argument(x, type=Path, required=z)
    a = p.parse_args()
    try:
        oku = lambda f: f.read_text(encoding="utf-8-sig")
        mektup, liste = sade(oku(a.mektup)), json.loads(oku(a.yorumlar))
        yanit = oku(a.yanit) if a.yanit else None
        makale = sade(oku(a.makale)) if a.makale else None
        assert isinstance(liste, list) and all(isinstance(x, dict) and x.get("no") for x in liste), "her yorumda 'no' olmalı"
    except (OSError, ValueError, AssertionError) as e:
        print("HATA:", e); return 2

    sorun, ortulu, gorulen = [], [False] * len(mektup), set()
    bolum = {}
    if yanit is not None:
        parca = re.split(r"(?m)^#{1,6}\s+((?:E|H\d+)\.\d+)\b.*$", yanit)
        for no, govde in zip(parca[1::2], parca[2::2]):
            if no in bolum:
                sorun.append(f"{no}: yanıt mektubunda iki kez var")
            bolum[no] = govde
    for x in liste:
        no, m = x["no"], sade(str(x.get("metin") or ""))
        if no in gorulen:
            sorun.append(f"{no}: numara yineleniyor")
        gorulen.add(no)
        bas = mektup.find(m) if m else -1
        if bas < 0:
            sorun.append(f"{no}: metin mektupta harfi harfine bulunamadı")
        while m and bas >= 0:
            ortulu[bas:bas + len(m)] = [True] * len(m)
            bas = mektup.find(m, bas + len(m))
        if yanit is None:
            continue
        govde = bolum.get(no)
        if govde is None:
            sorun.append(f"{no}: yanıt mektubunda yok")
        else:
            if m not in sade(govde):
                sorun.append(f"{no}: yanıt mektubunda yorumun özgün metni yok veya değişmiş")
            y = re.search(r"\*\*(?:Yanıt|Response):?\*\*:?(.*?)(?=\*\*(?:Değişiklik|Change)|\Z)", govde, re.S | re.I)
            if not y or len(sade(y.group(1))) < 10:
                sorun.append(f"{no}: yanıt boş")
        if x.get("tur") == "ovgu":
            continue
        if x.get("karar") not in KARAR:
            sorun.append(f"{no}: karar yok")
        if x.get("karar") in ("kabul", "kismen"):
            yeni = sade(str(x.get("yeni_metin") or ""))
            if not yeni and not str(x.get("yer") or "").strip():
                sorun.append(f"{no}: değişikliğin yeri ve yeni metni yazılmamış")
            elif makale is not None and yeni and yeni not in makale:
                sorun.append(f"{no}: 'yeni_metin' makalede bulunamadı")
            elif not yeni:
                print(f"BİLGİ {no}: yeni_metin boş (tablo, şekil veya silme mi?), elle bak: {x.get('yer')}")
    for no in sorted(set(bolum) - gorulen):
        sorun.append(f"{no}: yanıt mektubunda var, yorum listesinde yok")

    acik = [mektup[m.start():m.end()].strip(" .-:;") for m in re.finditer("0+", "".join("1" if o else "0" for o in ortulu))]
    acik = [x for x in acik if len(re.findall(r"\w", x)) >= 15]
    print(f"{len(liste)} madde. Hiçbir maddeye girmemiş bölümler ({len(acik)}):")
    for x in acik:
        print("  -", x[:300] + ("…" if len(x) > 300 else ""))
    metin = (yanit or "") + (oku(a.makale) if a.makale else "")
    if metin:
        print(f"Kalan [YAZAR: ...] alanı: {len(re.findall(r'\[YAZAR', metin))}")
    print(f"\n{len(sorun)} sorun" + "".join("\n- " + s for s in sorun))
    return 1 if sorun else 0


if __name__ == "__main__":
    sys.exit(main())
