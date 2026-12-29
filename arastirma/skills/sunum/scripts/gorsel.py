"""Yayın kalitesinde grafik biçimi ve akış şeması.

  python gorsel.py akis akis.json -o sekil.png     (uzantı pdf veya svg de olabilir)
Python içinden:  from gorsel import stil, kaydet;  stil(genislik_cm=8.5); fig, ax = plt.subplots(); ...; kaydet(fig, "sekil1")
akis.json: {"yon": "asagi|saga", "kutular": [{"id":"a","metin":"...","sira":0,"kol":0,"renk":"mavi"}], "oklar": [["a","b","etiket"]], "genislik_cm": 17}
sira = akış yönündeki adım, kol = yan yana yer (0, 1, 2; ondalık olabilir).
"""
import argparse, json, sys, textwrap
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

# Okabe-Ito: renk körlüğünde ayırt edilir
RENK = {"siyah": "#000000", "turuncu": "#E69F00", "gok": "#56B4E9", "yesil": "#009E73", "sari": "#F0E442", "mavi": "#0072B2", "kirmizi": "#D55E00", "mor": "#CC79A7"}


def stil(genislik_cm=8.5, oran=.72, punto=8, virgul=False):
    """Tek sütun 8,5 cm, çift sütun 17-18 cm; punto son boyuttadır. Slaytta stil(15, punto=16). virgul=True: eksende 62,5."""
    if virgul:
        import locale
        for ad in ("tr_TR.UTF-8", "Turkish_Turkey.1254", "tr_TR"):
            try:
                locale.setlocale(locale.LC_NUMERIC, ad)
                break
            except locale.Error:
                pass
    plt.rcParams["axes.formatter.use_locale"] = virgul
    plt.rcParams.update({
        "figure.figsize": (genislik_cm / 2.54, genislik_cm / 2.54 * oran), "figure.constrained_layout.use": True, "savefig.dpi": 600,
        "font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans"], "font.size": punto, "axes.titlesize": punto + 1, "axes.labelsize": punto,
        "xtick.labelsize": punto - 1, "ytick.labelsize": punto - 1, "legend.fontsize": punto - 1, "legend.frameon": False,
        "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": .7, "lines.linewidth": 1.3, "lines.markersize": 4,
        "axes.prop_cycle": plt.cycler(color=[RENK[k] for k in ("mavi", "kirmizi", "yesil", "turuncu", "mor", "gok", "siyah")]),
        "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none"})


def kaydet(fig, ad, bicimler=("pdf", "png")):
    for b in bicimler:
        fig.savefig(f"{ad}.{b}")
    sys.stdout.reconfigure(encoding="utf-8")
    print("Yazıldı:", ", ".join(f"{ad}.{b}" for b in bicimler))


def akis(v, cikti):
    saga = v.get("yon", "asagi") == "saga"
    kutu = {k["id"]: dict(k) for k in v["kutular"]}
    if len(kutu) != len(v["kutular"]):
        sys.exit("HATA: aynı id iki kutuda")
    for o in v["oklar"]:
        for u in o[:2]:
            if u not in kutu:
                sys.exit(f"HATA: okta bilinmeyen kutu: {u}")
    punto, gen = v.get("punto", 9), v.get("genislik_cm", 17)
    yatay = [k["sira"] if saga else k.get("kol", 0) for k in kutu.values()]
    n = max(yatay) - min(yatay) + 1
    adim = gen / n
    kw = adim * (.72 if saga else .84)
    harf = max(8, int(kw / (punto * .0353 * .53)) - 2)
    for k in kutu.values():
        k["s"] = "\n".join(textwrap.fill(p, harf, break_long_words=False) for p in k["metin"].split("\n"))
        k["h"] = (k["s"].count("\n") + 1) * punto * .0353 * 1.3 + .55
    seviye = sorted({k.get("kol", 0) if saga else k["sira"] for k in kutu.values()})
    yer, y = {}, 0
    for s in seviye:
        h = max(k["h"] for k in kutu.values() if (k.get("kol", 0) if saga else k["sira"]) == s)
        yer[s] = y - h / 2
        y -= h + (.8 if saga else 1.0)
    boy = -y - (.8 if saga else 1.0) + .4
    fig, ax = plt.subplots(figsize=(gen / 2.54, boy / 2.54))
    ax.set(xlim=(0, gen), ylim=(-boy + .2, .2))
    ax.axis("off")
    fig.subplots_adjust(0, 0, 1, 1)
    for k in kutu.values():
        k["x"] = ((k["sira"] if saga else k.get("kol", 0)) - min(yatay) + .5) * adim
        k["y"] = yer[k.get("kol", 0) if saga else k["sira"]]
        r = RENK.get(k.get("renk", "mavi"), k.get("renk", "mavi"))
        ax.add_patch(FancyBboxPatch((k["x"] - kw / 2, k["y"] - k["h"] / 2), kw, k["h"], boxstyle="round,pad=0,rounding_size=.12", fc=matplotlib.colors.to_rgba(r, .12), ec=r, lw=1.1))
        t = ax.text(k["x"], k["y"], k["s"], ha="center", va="center", fontsize=punto, color="#111111")
        k["t"] = t
    for o in v["oklar"]:
        a, b = kutu[o[0]], kutu[o[1]]
        dx, dy = b["x"] - a["x"], b["y"] - a["y"]
        if abs(dy) < .01 or (saga and abs(dx) > .01):
            i = 1 if dx > 0 else -1
            p, q = (a["x"] + i * kw / 2, a["y"]), (b["x"] - i * kw / 2, b["y"])
            bag = "arc3"
        else:
            i = 1 if dy > 0 else -1
            p, q = (a["x"], a["y"] + i * a["h"] / 2), (b["x"], b["y"] - i * b["h"] / 2)
            bag = "arc3"
        ax.annotate("", q, p, arrowprops=dict(arrowstyle="-|>,head_width=.22,head_length=.4", lw=1.1, color="#333333", shrinkA=0, shrinkB=0, connectionstyle=bag))
        if len(o) > 2 and o[2]:
            ax.text((p[0] + q[0]) / 2 + (.12 if abs(dx) < .01 else 0), (p[1] + q[1]) / 2 + (.1 if abs(dy) < .01 else 0), o[2], fontsize=punto - 1, ha="left" if abs(dx) < .01 else "center",
                    va="bottom" if abs(dy) < .01 else "center", color="#333333", bbox=dict(fc="white", ec="none", pad=.6))
    fig.canvas.draw()
    for k in kutu.values():
        w = k["t"].get_window_extent().width / fig.dpi * 2.54
        if w > kw - .1:
            print(f"UYARI: '{k['id']}' metni kutuya sığmıyor; kısaltın veya genislik_cm büyütün")
    fig.savefig(cikti, dpi=600)
    print("Yazıldı:", cikti)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("is_", choices=["akis"])
    p.add_argument("json", type=Path)
    p.add_argument("-o", "--cikti", type=Path, required=True)
    a = p.parse_args()
    try:
        stil()
        plt.rcParams["figure.constrained_layout.use"] = False
        akis(json.loads(a.json.read_text(encoding="utf-8-sig")), a.cikti)
    except (OSError, ValueError, KeyError) as e:
        sys.exit(f"HATA: {type(e).__name__}: {e}")
