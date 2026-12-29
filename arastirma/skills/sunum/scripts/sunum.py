"""Düzenlenebilir PowerPoint sunum ve poster üretir, denetler, resme çevirir.

  python sunum.py yap plan.json -o konusma.pptx
  python sunum.py poster poster.json -o poster.pptx
  python sunum.py denetle konusma.pptx [--poster] [--en-kucuk 18]
  python sunum.py resim konusma.pptx klasor        (PowerPoint gerekir; her slayt PNG olur)
Plan biçimi: <skill>/veri/plan.md. python-pptx ve Pillow ister.
"""
import argparse, json, re, sys
from pathlib import Path
from PIL import Image, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Cm, Emu, Pt

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
TEMA = {"ana": "1B2A4A", "vurgu": "0072B2", "metin": "222222", "zemin": "FFFFFF", "soluk": "5A5A5A", "yazi": "Calibri"}
FONT = {"calibri": "calibri", "arial": "arial", "segoe ui": "segoeui", "times new roman": "times", "verdana": "verdana", "tahoma": "tahoma", "georgia": "georgia"}


def olcer(ad, kalin):
    """1000 birimlik yazı tipi ölçer; bulunamazsa None."""
    kok = FONT.get((ad or "calibri").lower(), "calibri")
    son = {"calibri": "b", "segoeui": "b"}.get(kok, "bd") if kalin else ""
    for dosya in (f"C:/Windows/Fonts/{kok}{son}.ttf", "DejaVuSans-Bold.ttf" if kalin else "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(dosya, 1000)
        except OSError:
            continue


def satir_say(metin, pt, gen_pt, ad, kalin):
    f = olcer(ad, kalin)
    boy = lambda s: (f.getlength(s) / 1000 if f else .52 * len(s)) * pt
    n, uzun = 0, False
    for par in re.split(r"[\n\v]", metin):
        n += 1
        x = 0
        for k in par.split(" "):
            b = boy(k + " ")
            uzun |= boy(k) > gen_pt
            if x and x + boy(k) > gen_pt:
                n += 1
                x = 0
            x += b
    return n, uzun


class Yapici:
    def __init__(self, plan, kok, en, boy):
        self.t = {**TEMA, **plan.get("tema", {})}
        self.kok, self.p = kok, Presentation()
        self.p.slide_width, self.p.slide_height = en, boy
        self.en, self.boy, self.alt = en, boy, plan.get("altbilgi", "")

    def renk(self, r):
        return RGBColor.from_string(self.t.get(r, r).lstrip("#").upper())

    def slayt(self, zemin="zemin"):
        s = self.p.slides.add_slide(self.p.slide_layouts[5])  # yalnız başlık: ekran okuyucu ve anahat için
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = self.renk(zemin)
        return s

    def bicim(self, tf, metin, pt, renk, kalin=False, hiza=PP_ALIGN.LEFT, dikey=MSO_ANCHOR.TOP, madde=False, ara=0):
        tf.word_wrap, tf.vertical_anchor = True, dikey
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        for i, x in enumerate(metin if isinstance(metin, list) else [metin]):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment, p.space_after, p.line_spacing = hiza, Pt(ara), 1.0
            for j, parca in enumerate(re.split(r"\*\*(.+?)\*\*", x)):  # **kalın**
                if not parca:
                    continue
                r = p.add_run()
                r.text = parca
                r.font.size, r.font.bold, r.font.name = Pt(pt), kalin or j % 2 == 1, self.t["yazi"]
                r.font.color.rgb = self.renk(renk)
            if madde:
                pr = p._p.get_or_add_pPr()
                g = int(Pt(pt * .9))
                pr.set("marL", str(g)); pr.set("indent", str(-g))
                bu = pr.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}buChar", {"char": "•"})
                pr.append(bu)

    def baslik(self, s, metin, x, y, g, b, pt, renk="ana", **k):
        t = s.shapes.title
        t.left, t.top, t.width, t.height = x, y, g, b
        self.bicim(t.text_frame, metin, pt, renk, True, **k)

    def yazi(self, s, metin, x, y, g, b, pt, renk="metin", **k):
        self.bicim(s.shapes.add_textbox(x, y, g, b).text_frame, metin, pt, renk, **k)

    def resim(self, s, yol, x, y, g, b, alt):
        d = (self.kok / yol).resolve()
        if not d.is_file():
            sys.exit(f"HATA: resim bulunamadı: {yol}")
        with Image.open(d) as im:
            iw, ih = im.size
        o = min(g / iw, b / ih)
        w, h = int(iw * o), int(ih * o)
        pic = s.shapes.add_picture(str(d), x + (g - w) // 2, y + (b - h) // 2, w, h)
        pic._element.nvPicPr.cNvPr.set("descr", alt or "")

    def cubuk(self, s, x, y, g, b, renk):
        c = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, g, b)
        c.fill.solid()
        c.fill.fore_color.rgb = self.renk(renk)
        c.line.fill.background()
        return c


def yap(plan, kok, cikti):
    y = Yapici(plan, kok, Cm(33.867), Cm(19.05))
    K, G = Cm(1.6), Cm(33.867) - 2 * Cm(1.6)
    ust, alt = Cm(4.0), Cm(16.6)
    for i, d in enumerate(plan["slaytlar"], 1):
        tur = d.get("tur", "maddeler")
        koyu = tur in ("kapak", "bolum")
        s = y.slayt("ana" if koyu else "zemin")
        if tur == "kapak":
            y.baslik(s, d["baslik"], K, Cm(4.5), G, Cm(5.5), 40, "FFFFFF", dikey=MSO_ANCHOR.BOTTOM)
            y.yazi(s, d.get("altbaslik", ""), K, Cm(10.8), G, Cm(4), 22, "D5E3F0")
        elif tur == "bolum":
            y.baslik(s, d["baslik"], K, Cm(6.5), G, Cm(6), 40, "FFFFFF", dikey=MSO_ANCHOR.MIDDLE)
        else:
            y.baslik(s, d["baslik"], K, Cm(1.0), G, Cm(2.5), 30, dikey=MSO_ANCHOR.MIDDLE)
            b = alt - ust - (Cm(1.2) if d.get("aciklama") else 0)
            if tur == "maddeler":
                g = int(G * .46) if d.get("resim") else G
                y.yazi(s, d.get("maddeler", []), K, ust, g, b, 24, madde=True, ara=12)
                if d.get("resim"):
                    y.resim(s, d["resim"], K + g + Cm(1), ust, G - g - Cm(1), b, d.get("alt_metin"))
            elif tur == "resim":
                y.resim(s, d["resim"], K, ust, G, b, d.get("alt_metin"))
            elif tur == "iki_sutun":
                g = (G - Cm(1.6)) // 2
                for j, yan in enumerate(("sol", "sag")):
                    x = K + j * (g + Cm(1.6))
                    y.yazi(s, d.get(yan + "_baslik", ""), x, ust, g, Cm(1.3), 24, "vurgu", kalin=True)
                    y.yazi(s, d.get(yan, []), x, ust + Cm(1.6), g, b - Cm(1.6), 22, madde=True, ara=10)
            elif tur == "tablo":
                r = d["tablo"]
                t = s.shapes.add_table(len(r), len(r[0]), K, ust, G, Cm(1.25) * len(r)).table
                for a, sat in enumerate(r):
                    for c, h in enumerate(sat):
                        hu = t.cell(a, c)
                        hu.fill.solid()
                        hu.fill.fore_color.rgb = y.renk("ana" if a == 0 else ("F2F5F9" if a % 2 == 0 else "FFFFFF"))
                        sayi = c > 0 and all(re.fullmatch(r"[-+<≤≥%\d.,;\[\]() ]*", str(q[c])) for q in r[1:])
                        y.bicim(hu.text_frame, str(h), 18, "FFFFFF" if a == 0 else "metin", a == 0, PP_ALIGN.RIGHT if sayi else PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE)
                        hu.margin_left = hu.margin_right = Cm(.25)
            elif tur == "sonuc":
                y.yazi(s, d["ileti"], K + Cm(2), ust, G - Cm(4), b, 32, "vurgu", kalin=True, hiza=PP_ALIGN.CENTER, dikey=MSO_ANCHOR.MIDDLE)
            else:
                sys.exit(f"HATA: {i}. slayt: bilinmeyen tür '{tur}'")
            if d.get("aciklama"):
                y.yazi(s, d["aciklama"], K, alt - Cm(1.1), G, Cm(1.1), 18, hiza=PP_ALIGN.CENTER)
            y.yazi(s, d.get("kaynak", ""), K, Cm(16.8), G, Cm(.8), 14, "soluk")
            y.yazi(s, y.alt, K, Cm(17.9), Cm(24), Cm(.7), 14, "soluk")
            y.yazi(s, str(i), K + G - Cm(2), Cm(17.9), Cm(2), Cm(.7), 14, "soluk", hiza=PP_ALIGN.RIGHT)
        for sh in list(s.shapes):  # boş metin kutuları kalmasın
            if sh.shape_type == MSO_SHAPE_TYPE.TEXT_BOX and not sh.text_frame.text.strip():
                sh._element.getparent().remove(sh._element)
        if d.get("not"):
            s.notes_slide.notes_text_frame.text = d["not"]
    kaydet(y.p, cikti)


def poster(plan, kok, cikti):
    en, boy = plan.get("boyut_cm", [84.1, 118.9])
    y = Yapici(plan, kok, Cm(en), Cm(boy))
    kucuk = min(en, boy)
    pt = lambda oran: max(24, round(kucuk * oran))
    K, s = Cm(kucuk * .035), y.slayt()
    ust = Cm(boy * (.13 if boy > en else .17))
    y.cubuk(s, 0, 0, Cm(en), ust, "ana")
    baslik_ele = s.shapes.title._element
    s.shapes._spTree.remove(baslik_ele); s.shapes._spTree.append(baslik_ele)  # başlık şeridin üstünde
    y.baslik(s, plan["baslik"], K, int(ust * .1), Cm(en) - 2 * K, int(ust * .55), plan.get("baslik_pt", pt(.95)), "FFFFFF", dikey=MSO_ANCHOR.MIDDLE)
    y.yazi(s, plan.get("yazarlar", ""), K, int(ust * .68), Cm(en) - 2 * K, int(ust * .27), pt(.42), "D5E3F0")
    say = len(plan["sutunlar"])
    g = (Cm(en) - K * (say + 1)) // say
    dip = Cm(boy) - Cm(kucuk * .05)

    def dog(b):  # resmin sütun genişliğindeki doğal yüksekliği
        d = (kok / b["resim"]).resolve()
        if not d.is_file():
            sys.exit(f"HATA: resim bulunamadı: {b['resim']}")
        with Image.open(d) as im:
            return int(g * im.size[1] / im.size[0])

    def olc(carp):
        bp, mp = plan.get("bolum_pt", round(pt(.55) * carp)), plan.get("metin_pt", round(pt(.36) * carp))
        sonuc = []
        for sut in plan["sutunlar"]:
            hs = []
            for b in sut:
                h = Pt(bp * 1.5)
                for m in b.get("metin", []):
                    h += Pt(satir_say(m.replace("**", ""), mp, g / 12700 - mp * .9 - 2, y.t["yazi"], False)[0] * mp * 1.22 + mp * .45)
                hs.append([int(h), dog(b) + Cm(.6) if b.get("resim") else 0])
            sonuc.append((hs, dip - ust - K - sum(a + c for a, c in hs) - K * (len(sut) - 1)))
        return bp, mp, sonuc

    for carp in [x / 20 for x in range(36, 19, -1)]:  # metin ve resim sığdıkça yazıyı büyüt
        bp, mp, olcu = olc(carp)
        if min(q[1] for q in olcu) >= 0:
            break
    for i, (sut, (hs, bos)) in enumerate(zip(plan["sutunlar"], olcu)):
        x, yy = K + i * (g + K), ust + K
        if bos < 0:  # en küçük yazıda da sığmadı: resimler küçülür
            top = sum(c for _, c in hs)
            o = max(.4, 1 + bos / top) if top else 1
            hs = [[a, int(c * o)] for a, c in hs]
            bos += int(top * (1 - o))
            if bos < 0:
                print(f"UYARI: {i + 1}. sütun {bos / -360000:.1f} cm taşıyor; metni kısaltın")
        pay = K + min(max(bos, 0) // max(len(sut) - 1, 1), 3 * K)
        for b, (h, rh) in zip(sut, hs):
            y.yazi(s, b["baslik"], x, yy, g, Pt(bp * 1.3), bp, "vurgu", kalin=True)
            if b.get("metin"):
                y.yazi(s, b["metin"], x, yy + Pt(bp * 1.5), g, h - Pt(bp * 1.5), mp, madde=len(b["metin"]) > 1, ara=mp * .4)
            yy += h
            if rh:
                y.resim(s, b["resim"], x, yy, g, rh - Cm(.6), b.get("alt_metin"))
                yy += rh
            yy += pay
    print(f"Yazı boyları: bölüm {bp} pt, metin {mp} pt")
    if max(q[1] for q in olcu) > .3 * (dip - ust):
        print("NOT: bir sütunun üçte birinden çoğu boş; içeriği dengeleyin")
    y.yazi(s, plan.get("altbilgi", ""), K, dip + Cm(kucuk * .008), Cm(en) - 2 * K, Cm(kucuk * .03), pt(.29), "soluk")
    kaydet(y.p, cikti)


def kaydet(p, cikti):
    try:
        p.save(cikti)
    except PermissionError:
        sys.exit(f"HATA: {cikti} yazılamadı; dosya PowerPoint'te açık olabilir")
    print(f"Yazıldı: {cikti} ({len(p.slides)} slayt). Şimdi 'denetle' ve 'resim' çalıştırın.")


def parlak(c):
    k = [v / 255 for v in (c[0], c[1], c[2])]
    k = [v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4 for v in k]
    return .2126 * k[0] + .7152 * k[1] + .0722 * k[2]


def denetle(yol, esik, afis):
    p = Presentation(yol)
    bulgu, dogrulanamayan = [], 0
    for i, s in enumerate(p.slides, 1):
        ek = lambda m: bulgu.append(f"slayt {i}: {m}")
        kutu, kelime = [], 0
        try:
            zemin = s.background.fill.fore_color.rgb
        except (TypeError, AttributeError):
            zemin = None
        if s.shapes.title is None or not s.shapes.title.text_frame.text.strip():
            ek("başlık yok")
        for sh in s.shapes:
            if sh.left is None:
                dogrulanamayan += 1
                continue
            if sh.left < 0 or sh.top < 0 or sh.left + sh.width > p.slide_width + 9 or sh.top + sh.height > p.slide_height + 9:
                ek(f"'{sh.name}' sayfanın dışına çıkıyor")
            if sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
                kutu.append((sh.name, sh.left, sh.top, sh.width, sh.height))
                iw, ih = sh.image.size
                kw, kh = iw * (1 - sh.crop_left - sh.crop_right), ih * (1 - sh.crop_top - sh.crop_bottom)
                if abs((sh.width / sh.height) / (kw / kh) - 1) > .03:
                    ek(f"'{sh.name}' oranı bozulmuş")
                if sh.image.ext not in ("wmf", "emf") and kw / (sh.width / 914400) < (100 if afis else 120):
                    ek(f"'{sh.name}' çözünürlüğü düşük ({kw / (sh.width / 914400):.0f} dpi)")
                if not sh._element.nvPicPr.cNvPr.get("descr"):
                    ek(f"'{sh.name}' alternatif metni yok")
                continue
            if sh.has_text_frame and sh.text_frame.text.strip():
                tf, h, en_pt = sh.text_frame, 0.0, 0
                ml, mr, mt, mb = (m if m is not None else 91440 for m in (tf.margin_left, tf.margin_right, tf.margin_top, tf.margin_bottom))
                gen = (sh.width - ml - mr) / 12700
                for par in tf.paragraphs:
                    r = [x for x in par.runs if x.text.strip()]
                    if not r:
                        continue
                    if any(x.font.size is None for x in r):
                        dogrulanamayan += 1
                    pt = max((x.font.size.pt for x in r if x.font.size), default=24)
                    en_pt = max(en_pt, pt)
                    mar = int(par._p.pPr.get("marL", 0)) / 12700 if par._p.pPr is not None else 0
                    n, uzun = satir_say("".join(x.text for x in par.runs), pt, gen - mar, r[0].font.name, bool(r[0].font.bold))
                    h += n * pt * 1.2 + (par.space_after.pt if par.space_after is not None else 0)
                    if uzun:
                        ek(f"tek sözcük kutuya sığmıyor: '{par.text[:40]}'")
                    dip = sh.top > p.slide_height * .87
                    if pt < (24 if afis else 12 if dip else esik):
                        ek(f"yazı küçük ({pt:g} pt): '{par.text[:40]}'")
                    if zemin is not None and sh.shape_type == MSO_SHAPE_TYPE.TEXT_BOX and not afis:
                        try:
                            a, b = sorted((parlak(r[0].font.color.rgb), parlak(zemin)))
                            if (b + .05) / (a + .05) < (3 if pt >= 24 else 4.5):
                                ek(f"karşıtlık düşük: '{par.text[:40]}'")
                        except (AttributeError, TypeError):
                            pass
                    kelime += len(par.text.split())
                if h > (sh.height - mt - mb) / 12700 + en_pt * .35:
                    ek(f"metin kutudan taşıyor (gereken {h:.0f} pt, var {(sh.height - mt - mb) / 12700:.0f} pt): '{tf.text[:40]}'")
                kutu.append((sh.name, sh.left, sh.top, sh.width, sh.height))
            if sh.has_table if hasattr(sh, "has_table") else False:
                kutu.append((sh.name, sh.left, sh.top, sh.width, sh.height))
                t, top = sh.table, 0
                for ri, row in enumerate(t.rows):
                    gerek = 0
                    for c, col in zip(row.cells, t.columns):
                        r = [x for q in c.text_frame.paragraphs for x in q.runs]
                        pt = max((x.font.size.pt for x in r if x.font.size), default=18)
                        if r and pt < min(esik, 14):
                            ek(f"tablo yazısı küçük ({pt:g} pt)")
                        gerek = max(gerek, satir_say(c.text_frame.text, pt, (col.width - c.margin_left - c.margin_right) / 12700, r[0].font.name if r else None, False)[0] * pt * 1.2)
                        kelime += len(c.text_frame.text.split())
                    top += max(row.height, gerek * 12700)
                if sh.top + top > p.slide_height * .93:
                    ek("tablo aşağı taşıyor")
                if len(t.rows) > 8 or len(t.columns) > 6:
                    ek(f"tablo büyük ({len(t.rows)}x{len(t.columns)}); grafik ya da özet düşünün")
        for a in range(len(kutu)):
            for b in range(a + 1, len(kutu)):
                A, B = kutu[a], kutu[b]
                w, h = min(A[1] + A[3], B[1] + B[3]) - max(A[1], B[1]), min(A[2] + A[4], B[2] + B[4]) - max(A[2], B[2])
                if w > 36000 and h > 36000 and w * h > .03 * min(A[3] * A[4], B[3] * B[4]):
                    ek(f"'{A[0]}' ile '{B[0]}' üst üste")
        if not afis and kelime > 75:
            ek(f"{kelime} kelime; konuşmada okunmaz, bölün")
        if afis and kelime > 800:
            ek(f"posterde {kelime} kelime; 300-800 hedefleyin")
    print("\n".join("- " + b for b in bulgu) or "Bulgu yok.")
    if dogrulanamayan:
        print(f"{dogrulanamayan} öğenin konumu veya yazı boyu şablondan geliyor, ölçülemedi.")
    print("Ölçüm tahmindir; 'resim' ile her slayta gözle bakın.")
    return bool(bulgu)


def resim(yol, klasor):
    try:
        import win32com.client as w
    except ImportError:
        w = None
    klasor.mkdir(parents=True, exist_ok=True)
    if w is None:  # pywin32 yoksa aynı iş PowerShell ile
        import subprocess
        q = lambda v: "'" + str(Path(v).resolve()).replace("'", "''") + "'"
        kod = ("$ErrorActionPreference='Stop';$a=New-Object -ComObject PowerPoint.Application;$once=$a.Presentations.Count;"
               f"$p=$a.Presentations.Open({q(yol)},-1,0,0);try{{$o=$p.PageSetup.SlideHeight/$p.PageSetup.SlideWidth;"
               f"foreach($s in $p.Slides){{$s.Export((Join-Path {q(klasor)} ('slayt_{{0:d2}}.png' -f $s.SlideIndex)),'PNG',1600,[int](1600*$o))}}}}"
               "finally{$p.Close();if($once -eq 0){$a.Quit()}}")
        r = subprocess.run(["powershell", "-NoProfile", "-Command", kod], capture_output=True, text=True, errors="replace")
        if r.returncode:
            sys.exit("HATA: PowerPoint ile resme çevrilemedi: " + r.stderr.strip()[:300])
    else:
        a = w.Dispatch("PowerPoint.Application")
        once = a.Presentations.Count
        p = a.Presentations.Open(str(yol.resolve()), True, False, False)
        try:
            o = p.PageSetup.SlideHeight / p.PageSetup.SlideWidth
            for s in p.Slides:
                s.Export(str((klasor / f"slayt_{s.SlideIndex:02d}.png").resolve()), "PNG", 1600, int(1600 * o))
        finally:
            p.Close()
            if once == 0:  # kullanıcının açık PowerPoint'i kapatılmaz
                a.Quit()
    print(f"{len(list(klasor.glob('slayt_*.png')))} resim: {klasor}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="is_", required=True)
    for k in ("yap", "poster"):
        a = s.add_parser(k)
        a.add_argument("plan", type=Path)
        a.add_argument("-o", "--cikti", type=Path, required=True)
    a = s.add_parser("denetle")
    a.add_argument("dosya", type=Path)
    a.add_argument("--poster", action="store_true")
    a.add_argument("--en-kucuk", type=float, default=18)
    a = s.add_parser("resim")
    a.add_argument("dosya", type=Path)
    a.add_argument("klasor", type=Path)
    a = p.parse_args()
    try:
        if a.is_ in ("yap", "poster"):
            plan = json.loads(a.plan.read_text(encoding="utf-8-sig"))
            (yap if a.is_ == "yap" else poster)(plan, a.plan.parent, a.cikti)
        elif a.is_ == "denetle":
            return denetle(a.dosya, a.en_kucuk, a.poster)
        else:
            resim(a.dosya, a.klasor)
    except (OSError, ValueError) as e:
        sys.exit(f"HATA: {e}")
    except KeyError as e:
        sys.exit(f"HATA: planda {e} alanı eksik")


if __name__ == "__main__":
    sys.exit(main())
