"""Bir iddiayı destekleyen, çürüten ve sınırlayan yayınları tek haritada gösterir. Ağa çıkmaz.
python harita.py harita.json [--dogrulama dogrulama.json] [--cikti harita]      harita.md ve harita.png yazar
harita.json: {"soru": "...", "iddia": "...", "karsi_arama": ["çürütmek için kullanılan sorgu", ...],
  "kanitlar": [{"id": "S1", "yon": "destekler|curutur|sinirlar", "kaynak": "Yazar (yıl)", "kaynak_id": "...", "doi": "...",
                "bulgu": "...", "kapsam": "desen, örneklem, ülke", "okunan": "tam metin|ozet", "yer": "s. 5, Tablo 2", "alinti": "...", "neden": "iddiayla ilişkisi"}],
  "eksik": [{"id": "E1", "ne": "...", "sonucu": "bulunursa karar nasıl değişir"}],
  "karar": "kanıtın izin verdiği en geniş ifade"}"""
import argparse, collections, json, re, sys, textwrap
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
YON = {"destekler": ("Destekleyen", "#1b7f5c"), "curutur": ("Çürüten", "#b3372f"), "sinirlar": ("Sınırlayan", "#a86a00")}
temiz = lambda d: re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", (d or "").strip(), flags=re.I).lower()


def denetle(h, dog):
    hata, uyari = [], []
    for k in ("soru", "iddia", "karar"):
        if not str(h.get(k) or "").strip():
            hata.append(f"'{k}' boş")
    idler = [x.get("id") for x in h.get("kanitlar", []) + h.get("eksik", [])]
    if None in idler or len(set(idler)) != len(idler):
        hata.append("her öğenin benzersiz 'id' değeri olmalı")
    for x in h.get("kanitlar", []):
        i = x.get("id")
        if x.get("yon") not in YON:
            hata.append(f"{i}: yon destekler, curutur veya sinirlar olmalı")
        for k in ("kaynak", "bulgu", "kapsam", "neden", "alinti"):
            if not str(x.get(k) or "").strip():
                hata.append(f"{i}: '{k}' boş")
        if x.get("okunan") not in ("tam metin", "ozet"):
            hata.append(f"{i}: okunan 'tam metin' veya 'ozet' olmalı")
        if x.get("okunan") == "tam metin" and not x.get("yer"):
            hata.append(f"{i}: tam metinde 'yer' (sayfa, tablo) gerekli")
        if dog is not None:
            d = (dog.get(x.get("kaynak_id")) or {}).get("durum")
            if d not in ("DOGRULANDI", "ELLE_ONAYLI"):
                hata.append(f"{i}: kaynak_id doğrulanmış kaynaklarda yok ({d or 'kayıt yok'})")
    for x in h.get("eksik", []):
        if not x.get("ne") or not x.get("sonucu"):
            hata.append(f"{x.get('id')}: 'ne' ve 'sonucu' gerekli")
    n = collections.Counter(x.get("yon") for x in h.get("kanitlar", []))
    if not h.get("kanitlar"):
        hata.append("hiç kanıt yok")
    if not n["curutur"] + n["sinirlar"]:
        if not h.get("karsi_arama"):
            hata.append("karşı kanıt yok ve 'karsi_arama' boş: önce iddiayı çürütecek yayınları arayın")
        uyari.append("Karşı kanıt bulunmadı; bu, olmadığını göstermez.")
    if not h.get("eksik"):
        uyari.append("Eksik kanıt yazılmamış; kararı değiştirebilecek bilinmeyen gerçekten yok mu?")
    say = collections.Counter(temiz(x.get("doi")) or x.get("kaynak") for x in h.get("kanitlar", []))
    uyari += [f"{k}: {v} kez kullanılmış, ayrı çalışma gibi sayılmamalı" for k, v in say.items() if v > 1]
    oz = sum(x.get("okunan") == "ozet" for x in h.get("kanitlar", []))
    if oz:
        uyari.append(f"{oz} kanıtın yalnızca özeti okundu.")
    return hata, uyari


def ciz(h, yol):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib kurulu değil, yalnızca metin yazıldı")
        return False
    sutun = [(YON[y][0], YON[y][1], [(f"{x['id']}  {x['kaynak']}" + (" *" if x["okunan"] == "ozet" else ""), x["bulgu"], x["kapsam"]) for x in h["kanitlar"] if x["yon"] == y]) for y in YON]
    sutun.append(("Eksik kanıt", "#5b6470", [(x["id"], x["ne"], "") for x in h.get("eksik", [])]))
    sar = lambda t, n: "\n".join(textwrap.wrap(str(t), n)) if t else ""
    G, SATIR = 45, .165  # sütun genişliği (karakter), satır yüksekliği (inç)
    kart = [[(sar(b, G - 3), sar(m, G), sar(k, G)) for b, m, k in s[2]] for s in sutun]
    boy = lambda c: sum(p.count("\n") + 1 for p in c if p) * SATIR + .3
    ust = sar("İddia: " + h["iddia"], 120); alt = sar("Karar: " + h["karar"], 135)
    H_ust, H_alt = (ust.count("\n") + 1) * .24 + .4, (alt.count("\n") + 1) * .21 + .55
    govde = max([sum(boy(c) + .12 for c in s) for s in kart] + [.6]) + .5
    H, W = H_ust + govde + H_alt, 13.2
    f = plt.figure(figsize=(W, H)); ax = f.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")
    ax.text(W / 2, H - H_ust / 2, ust, ha="center", va="center", fontsize=12.5, weight="bold")
    for i, ((ad, renk, _), ks) in enumerate(zip(sutun, kart)):
        x, y = .2 + i * 3.23, H - H_ust
        ax.text(x, y - .2, f"{ad} ({len(ks)})", fontsize=11.5, weight="bold", color=renk, va="center")
        ax.plot([x, x + 3.08], [y - .38] * 2, color=renk, lw=2)
        y -= .5
        for b, m, k in ks:
            q = boy((b, m, k))
            ax.add_patch(plt.Rectangle((x, y - q), 3.08, q, fc="#f6f7f8", ec="#d5d9dd", lw=.8))
            ax.add_patch(plt.Rectangle((x, y - q), .05, q, fc=renk, ec="none"))
            z = y - .13
            for p, st in ((b, dict(weight="bold")), (m, {}), (k, dict(color="#5b6470", style="italic"))):
                if p:
                    ax.text(x + .14, z, p, fontsize=8.6, va="top", linespacing=1.22, **st)
                    z -= (p.count("\n") + 1) * SATIR
            y -= q + .12
        if not ks:
            ax.text(x, y - .15, "bulunmadı", fontsize=9, color="#5b6470", style="italic", va="center")
    ax.text(.2, H_alt - .1, alt, fontsize=10.5, va="top")
    if any(x["okunan"] == "ozet" for x in h["kanitlar"]):
        ax.text(.2, .12, "* yalnızca özeti okundu", fontsize=8.5, color="#5b6470")
    f.savefig(yol, dpi=200, facecolor="white"); plt.close(f)
    return True


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("harita", type=Path); p.add_argument("--dogrulama", type=Path); p.add_argument("--cikti", type=Path)
    a = p.parse_args()
    try:
        h = json.loads(a.harita.read_text(encoding="utf-8-sig"))
        dog = json.loads(a.dogrulama.read_text(encoding="utf-8-sig")) if a.dogrulama else None
    except (OSError, ValueError) as e:
        print("HATA:", e); return 1
    if isinstance(dog, dict) and isinstance(dog.get("kaynaklar"), dict):
        dog = dog["kaynaklar"]
    hata, uyari = denetle(h, dog)
    if hata:
        print("HATA: harita çizilmedi\n  " + "\n  ".join(hata)); return 1
    if dog is None:
        uyari.append("--dogrulama verilmedi: kaynakların varlığı denetlenmedi.")
    taban = a.cikti or a.harita.with_suffix("")
    taban.parent.mkdir(parents=True, exist_ok=True)
    png = taban.with_name(taban.name + ".png"); resim = ciz(h, png)
    g = lambda t: str(t or "").replace("|", "/").replace("\n", " ")
    c = [f"# Çelişki haritası: {h['soru']}", "", f"**İddia:** {h['iddia']}", "", f"**Kanıtın izin verdiği ifade:** {h['karar']}", ""] + ([f"![Çelişki haritası]({png.name})", ""] if resim else [])
    for y, (ad, _) in YON.items():
        xs = [x for x in h["kanitlar"] if x["yon"] == y]
        c += [f"## {ad} ({len(xs)})", ""]
        if xs:
            c += ["| No | Kaynak | Bulgu | Kapsam | İddiayla ilişkisi | Dayanak |", "|---|---|---|---|---|---|"]
            c += [f"| {x['id']} | {g(x['kaynak'])}{' https://doi.org/' + temiz(x['doi']) if x.get('doi') else ''} | {g(x['bulgu'])} | {g(x['kapsam'])} | {g(x['neden'])} | {x['okunan']}{', ' + g(x['yer']) if x.get('yer') else ''}: \"{g(x['alinti'])}\" |" for x in xs]
        else:
            c += ["Bulunmadı."]
        c += [""]
    c += [f"## Eksik kanıt ({len(h.get('eksik', []))})", ""] + [f"- **{x['id']}** {x['ne']} Bulunursa: {x['sonucu']}" for x in h.get("eksik", [])]
    if h.get("karsi_arama"):
        c += ["", "Karşı kanıt için aranan: " + "; ".join(f"`{s}`" for s in h["karsi_arama"])]
    c += ["", "Yayın sayısı oy değildir: sütunların uzunluğu kanıtın gücünü göstermez."] + ["", "**Uyarılar**", ""] * bool(uyari) + [f"- {u}" for u in uyari]
    md = taban.with_name(taban.name + ".md"); md.write_text("\n".join(c) + "\n", encoding="utf-8")
    print("Yazıldı:", md, png if resim else "")
    for u in uyari:
        print("UYARI:", u)
    return 0


if __name__ == "__main__":
    sys.exit(main())
