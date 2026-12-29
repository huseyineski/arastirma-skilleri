# Deney deseni ve rastgele atama

Yalnızca bir uygulamanın (öğretim yöntemi, eğitim, tedavi, araç) etkisi sınanacaksa kullan. Anket, görüşme, derleme ve ölçek çalışmasında gerekmez.

## Desen seçimi

| Durum | Desen | Dikkat |
|---|---|---|
| Kişiler tek tek atanabiliyor | Ön test-son test kontrol gruplu, bireysel rastgele atama | Gruplar arası bulaşma: aynı sınıftaki öğrenciler malzemeyi paylaşabilir |
| Yalnızca sınıf, okul, servis atanabiliyor | Küme ataması | Birim kümedir. Grup başına bir sınıf varsa sınıf ve öğretmen etkisi uygulamadan ayrılamaz; grup başına 4'ten az küme kırılgandır |
| Gruplar hazır, atama yapılamıyor | Yarı deneysel: ön testli eşdeğer olmayan gruplar, kesintili zaman serisi, farkların farkı | Nedensellik dili yumuşatılır; "rastgele atandı" yazılmaz |
| Herkes her koşulu sırayla görebiliyor, etki kalıcı değil | Çapraz (crossover) | Sıra rastgele atanır; taşınma ve öğrenme etkisi. Öğretim deneylerinde çoğu zaman uygun değildir |
| İki uygulama ve birlikte etkileri merak ediliyor | 2x2 faktöriyel | Etkileşim için gereken örneklem ana etkininkinden çok büyüktür |
| Çok sayıda teknik etken taranacak (mühendislik) | Kesirli faktöriyel, tepki yüzeyi | Hangi etkilerin birbirine karıştığı yazılır |

Her desende: karşılaştırma grubunun ne alacağı, süre ve yoğunluğun eşitliği, uygulayıcının kim olduğu, ölçümü yapanın grubu bilip bilmediği, birincil sonuç ölçüsü ve izleme ölçümü baştan yazılır. Kontrol grubunun uygulamadan sonradan yararlanması etik açıdan düşünülür.

**Sahte tekrar:** uygulama hangi düzeyde atandıysa bağımsız birim odur. İki sınıftaki 60 öğrenci, sınıflar atandıysa 60 değil 2 birimdir.

## Atama

Betik: `python "<konu>/scripts/atama.py"` (seçenekler dosyanın başında).
- Liste belliyse `--liste`; önemli bir özellik dengelenecekse `--katman` (cinsiyet, okul türü), ön test puanı varsa `--esle`. Çok katman küçük örneklemde işe yaramaz, bir veya iki tane seç.
- Katılımcılar zamanla geliyorsa `--n`; listeyi katılımcı kabul eden kişi görmemeli.
- Kümeler atanacaksa `--kume sinif`.
- Sıra: etik kurul izni ve ön kayıt, onam, ön test, sonra atama.
- Kura bir kez çekilir. Sonuç beğenilmediği için yeniden çekilmez; betik bu yüzden üzerine yazmaz. `_kaydi.json` dosyası (tohum, yöntem, tarih, denge) saklanır, makalenin yöntem bölümüne bundan yazılır.
- Listede ad yerine katılımcı numarası kullan. Liste ve atama hiçbir dış modele gönderilmez.
- Çözümleme atamaya uymalı: katman ve ön test modele girer, küme atamasında çok düzeyli model veya küme düzeyinde çözümleme yapılır.

---
Desen seçimi ve atama kaydı fikirleri K-Dense Scientific Agent Skills paketinden (https://github.com/K-Dense-AI/scientific-agent-skills, MIT, © 2025 K-Dense Inc.) uyarlanıp yeniden yazıldı.
