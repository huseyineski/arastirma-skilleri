# Plan dosyaları

Yollar plan dosyasına göredir. `**kalın**` çalışır. Renk ve yazı tipi: `"tema": {"ana":"1B2A4A","vurgu":"0072B2","yazi":"Calibri"}`; kurum şablonu verilirse ondan al.

## plan.json (konuşma)

```json
{"altbilgi": "Ad Soyad, Kongre 2027", "slaytlar": [
 {"tur": "kapak", "baslik": "...", "altbaslik": "Ad Soyad\nÜniversite", "not": "konuşmacı notu"},
 {"tur": "bolum", "baslik": "Yöntem"},
 {"tur": "maddeler", "baslik": "İddia cümlesi", "maddeler": ["...", "..."], "resim": "g1.png", "alt_metin": "grafiğin ne gösterdiği", "kaynak": "Yazar, 2025", "not": "..."},
 {"tur": "resim", "baslik": "...", "resim": "g2.png", "alt_metin": "...", "aciklama": "..."},
 {"tur": "iki_sutun", "baslik": "...", "sol_baslik": "...", "sol": ["..."], "sag_baslik": "...", "sag": ["..."]},
 {"tur": "tablo", "baslik": "...", "tablo": [["Grup", "n"], ["Deney", "40"]]},
 {"tur": "sonuc", "baslik": "...", "ileti": "tek cümle"}]}
```

## poster.json

```json
{"boyut_cm": [84.1, 118.9], "baslik": "Ana bulgu cümle olarak", "yazarlar": "...", "altbilgi": "iletişim, kaynaklar, fon",
 "sutunlar": [[{"baslik": "Neden?", "metin": ["...", "..."]}, {"baslik": "Yöntem", "metin": ["..."], "resim": "akis.png", "alt_metin": "..."}],
              [{"baslik": "Bulgu", "metin": ["..."], "resim": "g1.png", "alt_metin": "..."}, {"baslik": "Sonuç", "metin": ["..."]}]]}
```
Yazı boyu içerik sığdığı sürece büyütülür (`metin_pt`, `bolum_pt`, `baslik_pt` ile sabitlenebilir). Dikey A0 için 2, yatay için 3 sütun.
