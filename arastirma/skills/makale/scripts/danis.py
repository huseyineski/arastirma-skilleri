"""Makale metnini izinli olarak ChatGPT'ye (Codex CLI) veya Gemini'ye (Antigravity CLI, yoksa API) inceletir.
python danis.py durum
python danis.py gemini-deneme                      makale göndermeden "merhaba" ile bağlantıyı dener
python danis.py gemini-veri-kapali                 kullanıcı Antigravity'de Enable Telemetry ayarını kapattığını SÖYLEDİKTEN sonra; bu kayıt olmadan metin gitmez
python danis.py chatgpt|gemini --proje KLASOR --istem ISTEM.md --dosya TASLAK.md --cikti SONUC.md
Antigravity modeli: MAKALE_AGY_MODEL (boşsa planın varsayılanı; yalnızca Gemini modeli yazılır). API modeli: MAKALE_GEMINI_MODEL (varsayılan gemini-4-carbon)."""
import argparse, csv, datetime, hashlib, json, os, shutil, subprocess, sys, tempfile
import urllib.error, urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
METIN = {".md", ".txt", ".tex"}
MODEL = os.environ.get("MAKALE_GEMINI_MODEL") or "gemini-4-carbon"


def codex_yolu():
    y = shutil.which("codex")
    if y:
        return y
    aday = Path(os.environ.get("APPDATA", "")) / "npm" / "codex.cmd"
    if aday.is_file():
        return str(aday)
    # ChatGPT/Codex masaüstü uygulamasıyla gelen CLI; klasör adı sürümle değişir
    kok = Path(os.environ.get("LOCALAPPDATA", "")) / "OpenAI" / "Codex" / "bin"
    exeler = sorted(kok.glob("*/codex.exe"), key=lambda e: e.stat().st_mtime)
    return str(exeler[-1]) if exeler else None


def gemini_anahtari():
    if os.environ.get("GEMINI_API_KEY"):
        return os.environ["GEMINI_API_KEY"]
    try:  # Uygulama açıkken eklenen kullanıcı değişkeni
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            return winreg.QueryValueEx(k, "GEMINI_API_KEY")[0]
    except (ImportError, OSError):
        return None


def agy_yolu():
    y = shutil.which("agy")
    if y:
        return y
    aday = Path(os.environ.get("LOCALAPPDATA", "")) / "agy" / "bin" / "agy.exe"
    return str(aday) if aday.is_file() else None


VERI_KAYDI = Path.home() / ".claude" / "makale_gemini.json"  # Ayar hesapta durur, araçtan okunamaz; kullanıcının beyanı tutulur


def veri_kapali():
    try:
        return json.loads(VERI_KAYDI.read_text(encoding="utf-8")).get("telemetri_kapali")
    except (OSError, ValueError):
        return None


def durum():
    c = codex_yolu()
    if not c:
        print("ChatGPT: HAZIR DEĞİL (Codex CLI kurulu değil)")
    else:
        try:
            r = subprocess.run([c, "login", "status"], capture_output=True, timeout=60)
            print("ChatGPT:", "HAZIR" if r.returncode == 0 else "HAZIR DEĞİL (codex login gerekli)")
        except (OSError, subprocess.TimeoutExpired) as e:
            print("ChatGPT: HAZIR DEĞİL", e)
    if agy_yolu():
        print("Gemini:", f"ANTIGRAVITY KURULU, veri toplama kapalı beyanı {veri_kapali()} (giriş için: gemini-deneme)" if veri_kapali()
              else "HAZIR DEĞİL (Antigravity kurulu; kullanıcı Enable Telemetry ayarını kapattığını söylemedi)")
    else:
        print("Gemini:", f"API ANAHTARI VAR, model {MODEL} (çağrıyla denenmedi)" if gemini_anahtari()
              else "HAZIR DEĞİL (Antigravity CLI kurulu değil, GEMINI_API_KEY yok)")


def chatgpt(istem):
    c = codex_yolu()
    if not c:
        raise RuntimeError("Codex CLI kurulu değil")
    # Boş klasör + salt okunur kum havuzu: proje dosyaları Codex'e açılmaz
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        son = Path(t) / "son.md"
        r = subprocess.run([c, "exec", "--sandbox", "read-only", "--skip-git-repo-check",
                            "--ephemeral", "--ignore-user-config", "-C", t, "-o", str(son), "-"],
                           input=istem.encode("utf-8"), capture_output=True, timeout=1500, cwd=t)
        if r.returncode or not son.is_file():
            raise RuntimeError("Codex hatası: " + r.stderr.decode("utf-8", "replace")[-1500:])
        return son.read_text(encoding="utf-8")


def agy(istem):
    """Resmî CLI, değiştirilmeden, başsız kipte. Bütün araçlar kapalı, klasör boş: yalnızca verilen metni okur."""
    model = os.environ.get("MAKALE_AGY_MODEL")
    if model and "gemini" not in model.lower():
        raise RuntimeError("MAKALE_AGY_MODEL bir Gemini modeli değil; başka modeller veri saklamayı zorunlu tutabilir")
    ayar = {"agentMode": "", "toolPermission": "strict", "useG1Credits": False,
            "permissions": {"allow": [], "deny": [f"{x}(*)" for x in ("read_file", "write_file", "command", "read_url", "execute_url", "mcp")]}}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        (Path(t) / "ayar.json").write_text(json.dumps(ayar), encoding="utf-8")
        bos = Path(t) / "bos"; bos.mkdir()
        k = [agy_yolu(), "--input-format", "stream-json", "--output-format", "stream-json", "--print-timeout", "20m",
             "--settings", str(Path(t) / "ayar.json")] + (["--model", model] if model else [])
        # Metin komut satırına sığmaz ve orada görünmemeli; standart girdiden gider
        r = subprocess.run(k, input=(json.dumps({"event": "user", "message": {"content": istem}}) + "\n").encode("utf-8"),
                           capture_output=True, timeout=1500, cwd=bos)
    son, arac = None, set()
    for s in r.stdout.decode("utf-8", "replace").splitlines():
        try:
            d = json.loads(s)
        except ValueError:
            continue
        if d.get("event") == "result":
            son = d.get("result") or {}
        elif (d.get("step_update") or {}).get("step_type") == "tool":
            arac.add(d["step_update"].get("tool_name") or "?")
    if arac:
        print("UYARI: Gemini araç kullanmayı denedi:", ", ".join(sorted(arac)), file=sys.stderr)
    if r.returncode or not son or son.get("status") != "SUCCESS":
        raise RuntimeError("Antigravity hatası: " + str((son or {}).get("error") or r.stderr.decode("utf-8", "replace")[-1200:] or "yanıt yok"))
    return son.get("response") or ""


def gemini(istem):
    if agy_yolu():
        # Antigravity hata verirse API'ye kendiliğinden geçilmez: koşulları farklıdır
        if not veri_kapali():
            raise RuntimeError("GÖNDERİLMEDİ: Antigravity'de veri toplama kapatılmadı. Kullanıcıya sorun, sonra gemini-veri-kapali")
        return agy(istem)
    anahtar = gemini_anahtari()
    if not anahtar:
        raise RuntimeError("GEMINI_API_KEY tanımlı değil")
    istek = urllib.request.Request(
        "https://generativelanguage.googleapis.com/v1beta/interactions",
        data=json.dumps({"model": MODEL, "input": istem, "store": False}).encode("utf-8"),
        headers={"x-goog-api-key": anahtar, "Content-Type": "application/json",
                 "Api-Revision": "2026-05-20"})
    try:
        with urllib.request.urlopen(istek, timeout=900) as y:
            d = json.loads(y.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Gemini HTTP {e.code}: " + e.read().decode("utf-8", "replace")[:800])
    if d.get("status") != "completed":
        raise RuntimeError(f"Gemini yanıtı tamamlanmadı, durum: {d.get('status')}")
    return "\n".join(c["text"] for s in d.get("steps", []) if s.get("type") == "model_output"
                     for c in s.get("content", []) if c.get("type") == "text")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("hedef", choices=["durum", "chatgpt", "gemini", "gemini-deneme", "gemini-veri-kapali"])
    for x in ("--proje", "--istem", "--dosya", "--cikti"):
        p.add_argument(x, type=Path)
    a = p.parse_args()
    if a.hedef == "durum":
        durum(); return 0
    if a.hedef == "gemini-veri-kapali":
        VERI_KAYDI.write_text(json.dumps({"telemetri_kapali": datetime.date.today().isoformat()}), encoding="utf-8")
        print("Kaydedildi:", VERI_KAYDI); return 0
    if a.hedef == "gemini-deneme":
        if not agy_yolu():
            print("HATA: Antigravity CLI kurulu değil"); return 1
        try:
            print("Yanıt:", agy("Yalnızca şu sözcüğü yaz: merhaba").strip()[:200]); return 0
        except (RuntimeError, OSError, subprocess.TimeoutExpired) as e:
            print("HATA:", e); return 1
    if not all((a.proje, a.istem, a.dosya, a.cikti)):
        p.error("--proje, --istem, --dosya ve --cikti gerekli")
    try:
        izin = json.loads((a.proje / "proje.json").read_text(encoding="utf-8-sig")).get("izin", {})
    except (OSError, ValueError) as e:
        print("proje.json okunamadı:", e); return 2
    if izin.get(a.hedef) is not True:
        print(f"GÖNDERİLMEDİ: proje.json içinde {a.hedef} izni yok. Önce kullanıcıya sorun."); return 3
    if a.dosya.suffix.lower() not in METIN:
        print("GÖNDERİLMEDİ: yalnızca makale metni (.md, .txt, .tex) gönderilebilir."); return 3
    metin = a.dosya.read_text(encoding="utf-8-sig")
    istem = a.istem.read_text(encoding="utf-8-sig") + "\n\n===== TASLAK BAŞI =====\n" + metin + "\n===== TASLAK SONU =====\n"
    sonuc, hata = "tamam", None
    try:
        yanit = (chatgpt if a.hedef == "chatgpt" else gemini)(istem)
        if not yanit.strip():
            raise RuntimeError("boş yanıt")
    except (RuntimeError, OSError, ValueError, subprocess.TimeoutExpired) as e:
        sonuc, hata = "hata", str(e)
    gunluk = a.proje / "gonderim_gunlugu.csv"
    yeni = not gunluk.exists()
    with gunluk.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if yeni:
            w.writerow(["zaman", "hedef", "model", "dosya", "karakter", "sha256", "sonuc"])
        w.writerow([datetime.datetime.now().isoformat(timespec="seconds"), a.hedef,
                    (f"antigravity {os.environ.get('MAKALE_AGY_MODEL') or 'varsayılan'}" if agy_yolu() else MODEL) if a.hedef == "gemini" else "codex varsayılanı", a.dosya.name,
                    len(metin), hashlib.sha256(metin.encode()).hexdigest()[:16], sonuc])
    if hata:
        print("HATA:", hata); return 1
    a.cikti.parent.mkdir(parents=True, exist_ok=True)
    a.cikti.write_text(yanit, encoding="utf-8")
    print("Yazıldı:", a.cikti)
    return 0


if __name__ == "__main__":
    sys.exit(main())
