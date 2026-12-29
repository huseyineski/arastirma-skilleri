"""Görüşme kaydını bu bilgisayarda yazıya döker (ffmpeg içindeki whisper). Ses ve döküm dışarı gönderilmez.
python dokum.py durum                                   ffmpeg ve model hazır mı
python dokum.py kur --onay                              modeli bir kez indirir (575 MB, huggingface.co)
python dokum.py dok kayit.m4a [baska.mp3 ...] --klasor dokumler [--dil tr] [--bas 0] [--sure 120]
    her kayıt için zaman damgalı <ad>.md ve <ad>.srt; var olan dosyanın üzerine yazmaz
    --bas, --sure: saniye; doğruluğu önce kısa bir bölümde denemek için"""
import argparse, hashlib, os, re, shutil, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
YER = Path(os.environ.get("WHISPER_MODEL_KLASORU") or Path.home() / ".cache" / "whisper-ggml")
# Belirli sürüme sabit bağlantı, bayt, sha256
DOSYA = {
    "ggml-large-v3-turbo-q5_0.bin": ("https://huggingface.co/ggerganov/whisper.cpp/resolve/5359861c739e955e79d9a303bcbc70fb988958b1/", 574041195, "394221709cd5ad1f40c46e6031ca61bce88931e6e088c188294c6d5a55ffa7e2"),
    "ggml-silero-v5.1.2.bin": ("https://huggingface.co/ggml-org/whisper-vad/resolve/9ffd54a1e1ee413ddf265af9913beaf518d1639b/", 885098, "29940d98d42b91fbd05ce489f3ecf7c72f0a42f027e4875919a28fb4c04ea2cf"),
}
MODEL, VAD = DOSYA


def ozet(yol):
    h = hashlib.sha256()
    with yol.open("rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def durum():
    sorun = []
    if not shutil.which("ffmpeg"):
        sorun.append("ffmpeg yok (winget install Gyan.FFmpeg)")
    elif "whisper" not in subprocess.run(["ffmpeg", "-hide_banner", "-h", "filter=whisper"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.split("\n")[0]:
        sorun.append("bu ffmpeg whisper içermiyor (8.0 ve üzeri tam sürüm gerekir)")
    for ad, (_, boy, _) in DOSYA.items():
        if not (YER / ad).exists() or (YER / ad).stat().st_size != boy:
            sorun.append(f"model yok: {ad} ({boy / 1e6:.0f} MB) -> kullanıcı onaylarsa: python dokum.py kur --onay")
    return sorun


def kur(a):
    if not a.onay:
        raise RuntimeError(f"İndirme onay ister: 575 MB, huggingface.co, hedef {YER}. Onaylandıysa --onay ekleyin.")
    YER.mkdir(parents=True, exist_ok=True)
    for ad, (kok, boy, sha) in DOSYA.items():
        hedef = YER / ad
        if hedef.exists() and ozet(hedef) == sha:
            print("Hazır:", ad); continue
        if shutil.disk_usage(YER).free < boy + 2e9:
            raise RuntimeError("diskte yeterli yer yok")
        gecici = hedef.with_suffix(".indiriliyor")
        with urllib.request.urlopen(urllib.request.Request(kok + ad, headers={"User-Agent": "model-download/1.0"}), timeout=60) as y, gecici.open("wb") as f:
            shutil.copyfileobj(y, f, 1 << 20)
        if ozet(gecici) != sha:
            gecici.unlink()
            raise RuntimeError(f"{ad}: indirilen dosyanın özeti beklenenle aynı değil, silindi")
        gecici.replace(hedef); print("İndirildi ve doğrulandı:", ad)


def san(t):
    s, d, r = t.replace(",", ".").split(":"); return int(s) * 3600 + int(d) * 60 + float(r)


def saat(x):
    return f"{int(x // 3600):02d}:{int(x % 3600 // 60):02d}:{int(x % 60):02d}"


def uzunluk(yol):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(yol)], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        raise RuntimeError(f"{yol.name}: ses okunamadı. {r.stderr.strip()[:200]}")


def dok(a):
    s = durum()
    if s:
        raise RuntimeError("; ".join(s))
    a.klasor.mkdir(parents=True, exist_ok=True)
    for k in a.kayit:
        md, srt = a.klasor / (k.stem + ".md"), a.klasor / (k.stem + ".srt")
        if md.exists() or srt.exists():
            print(f"ATLANDI: {md} var, düzeltmeleriniz silinmesin diye üzerine yazılmadı"); continue
        tam = uzunluk(k)
        sure = min(a.sure or tam, tam - a.bas)
        if sure <= 0:
            raise RuntimeError(f"{k.name}: --bas kayıttan uzun")
        t0 = time.time()
        with tempfile.TemporaryDirectory() as g:
            # Süzgeç içinde Windows yolu (C:\) kaçış ister; bu yüzden model klasöründe göreli adla çalış
            gecici = Path(g) / "ses.wav"
            r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a.bas), "-t", str(sure), "-i", str(k.resolve()), "-vn", "-ac", "1", "-ar", "16000", str(gecici)], capture_output=True, text=True, encoding="utf-8", errors="replace")
            if r.returncode:
                raise RuntimeError(f"{k.name}: ses çevrilemedi. {r.stderr[:300]}")
            ad = f"dokum_{os.getpid()}.srt"
            try:
                r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(gecici), "-af", f"whisper=model={MODEL}:vad_model={VAD}:language={a.dil}:queue=30:format=srt:destination={ad}", "-f", "null", "-"], cwd=YER, capture_output=True, text=True, encoding="utf-8", errors="replace")
                if r.returncode or not (YER / ad).exists():
                    raise RuntimeError(f"{k.name}: döküm başarısız. {r.stderr[-400:]}")
                ham = (YER / ad).read_text(encoding="utf-8", errors="replace")
            finally:
                (YER / ad).unlink(missing_ok=True)
        par = [(san(m[1]) + a.bas, san(m[2]) + a.bas, m[3].strip().replace("\n", " ")) for m in re.finditer(r"(\d+:\d\d:\d\d[.,]\d+) --> (\d+:\d\d:\d\d[.,]\d+)\r?\n(.*?)(?=\r?\n\r?\n|\r?\n\d+\r?\n\d+:|\Z)", ham, re.S)]
        par = [p for p in par if p[2]]
        if not par:
            raise RuntimeError(f"{k.name}: konuşma bulunamadı")
        uyari = []
        for i in range(2, len(par)):
            if par[i][2] == par[i - 1][2] == par[i - 2][2]:
                uyari.append(f"{saat(par[i][0])}: aynı cümle art arda yineleniyor, uydurma olabilir")
        for (x, y) in zip([(0, a.bas, "")] + par, par):
            if y[0] - x[1] > 20:
                uyari.append(f"{saat(x[1])}-{saat(y[0])}: döküm yok; sessizlik mi, kaçan konuşma mı dinleyin")
        if a.bas + sure - par[-1][1] > 20:
            uyari.append(f"{saat(par[-1][1])} sonrası: döküm yok")
        c = [f"# Döküm: {k.name}", "", f"Bölüm: {saat(a.bas)}-{saat(a.bas + sure)} | dil: {a.dil} | otomatik döküm (whisper large-v3-turbo), **kayıtla karşılaştırılmadı** | konuşmacılar ayrılmadı", ""]
        c += ["DİNLENECEK YERLER"] + ["- " + u for u in uyari] + [""] if uyari else []
        c += [f"[{saat(b)}] K?: {m}" for b, _, m in par]
        md.write_text("\n".join(c) + "\n", encoding="utf-8")
        z = lambda x: f"{saat(x)},{int(x * 1000) % 1000:03d}"
        srt.write_text("\n".join(f"{i}\n{z(b)} --> {z(s)}\n{m}\n" for i, (b, s, m) in enumerate(par, 1)), encoding="utf-8")
        print(f"{k.name}: {saat(sure)} kayıt, {time.time() - t0:.0f} sn sürdü, {len(par)} bölüm, {len(uyari)} uyarı -> {md}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    alt = p.add_subparsers(dest="is_", required=True)
    alt.add_parser("durum")
    alt.add_parser("kur").add_argument("--onay", action="store_true")
    d = alt.add_parser("dok"); d.add_argument("kayit", type=Path, nargs="+"); d.add_argument("--klasor", type=Path, required=True)
    d.add_argument("--dil", default="tr"); d.add_argument("--bas", type=float, default=0); d.add_argument("--sure", type=float)
    a = p.parse_args()
    try:
        if a.is_ == "durum":
            s = durum(); print("Hazır" if not s else "\n".join("EKSİK: " + x for x in s)); return bool(s)
        {"kur": kur, "dok": dok}[a.is_](a)
    except (RuntimeError, OSError) as e:
        print("HATA:", e); return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
