"""Şekil dosyalarının piksel ölçüsünü ve basılacak genişlikteki gerçek çözünürlüğünü yazar (PNG, JPEG, TIFF).
python sekil_denetle.py sekiller/*.png --genislik-mm 85 [--en-az-dpi 300]
Genişliği ve en az DPI değerini derginin güncel yazım kurallarından alın."""
import argparse, glob, struct, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")


def olcu(p):
    b = p.read_bytes()
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", b[16:24])
    if b[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(b):
            if b[i] != 0xFF:
                raise ValueError("bozuk JPEG")
            t = b[i + 1]
            if t == 0xFF:
                i += 1
            elif 0xC0 <= t <= 0xCF and t not in (0xC4, 0xC8, 0xCC):
                y, g = struct.unpack(">HH", b[i + 5:i + 9])
                return g, y
            else:
                i += 2 + struct.unpack(">H", b[i + 2:i + 4])[0]
    if b[:4] in (b"II*\0", b"MM\0*"):
        u = "<" if b[:1] == b"I" else ">"
        k = struct.unpack(u + "I", b[4:8])[0]
        e = {}
        for j in range(struct.unpack(u + "H", b[k:k + 2])[0]):
            o = k + 2 + 12 * j
            ad, tip = struct.unpack(u + "HH", b[o:o + 4])
            if ad in (256, 257):
                e[ad] = struct.unpack(u + ("H" if tip == 3 else "I"), b[o + 8:o + (10 if tip == 3 else 12)])[0]
        return e[256], e[257]
    raise ValueError("PNG, JPEG veya TIFF değil (PDF, SVG ve EPS vektör olabilir; elle bakın)")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("dosya", nargs="+"); p.add_argument("--genislik-mm", type=float, required=True); p.add_argument("--en-az-dpi", type=float, default=300)
    a = p.parse_args()
    if a.genislik_mm <= 0:
        print("HATA: genişlik sıfırdan büyük olmalı"); return 2
    kotu = 0
    for p_ in [Path(y) for d in a.dosya for y in (sorted(glob.glob(d)) or [d])]:
        try:
            g, y = olcu(p_)
            dpi = g / (a.genislik_mm / 25.4)
            kotu += dpi < a.en_az_dpi
            print(f"{'DUSUK' if dpi < a.en_az_dpi else 'TAMAM':6} {p_.name}: {g}x{y} piksel, {a.genislik_mm:g} mm genişlikte {dpi:.0f} DPI")
        except (OSError, ValueError, KeyError, struct.error) as e:
            kotu += 1
            print(f"BAK    {p_.name}: {e}")
    return 1 if kotu else 0


if __name__ == "__main__":
    sys.exit(main())
