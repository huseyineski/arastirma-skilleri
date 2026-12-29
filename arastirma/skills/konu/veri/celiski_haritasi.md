# Çelişki haritası

Tek bir iddiayı destekleyen, çürüten ve sınırlayan yayınları ve eksik kanıtı bir şemada gösterir. Basit bir bilgi denetimi için gerekmez.

1. **Tek iddia yaz.** Yanlış çıkabilecek kadar açık olsun: grup, değişken, yön, bağlam. "Teknoloji eğitimi etkiler" olmaz; "Farkındalık programları ilkokul öğretmenlerinin tükenmişliğini en az 6 ay azaltır" olur. Birden çok iddia varsa ayrı harita.
2. **Karşı kanıtı ayrıca ara.** Yalnızca iddianın terimleriyle arama destekleyeni getirir. "no effect", "null", "failed to replicate", "moderator", "meta-analysis" gibi terimlerle de tara (`tara.py genel`), derlemelerin tartışma bölümüne bak. Sorguları `karsi_arama` alanına yaz.
3. **Yayınları yerleştir:**
   - `destekler`: aynı iddiayı, benzer kapsamda gösteriyor
   - `curutur`: aynı iddiayı benzer kapsamda sınamış, tersini veya etki olmadığını bulmuş
   - `sinirlar`: iddia yalnızca belirli grup, süre, ölçüm veya koşulda geçerli; ya da desen iddiayı taşımıyor
   Farklı yaş grubu, ülke veya ölçekte farklı sonuç çelişki değil sınırdır. Aynı konuda olmak destek değildir. "p > 0,05" tek başına çürütme değildir: örneklem küçükse `sinirlar`. Aynı veriden çıkan iki yayın tek kanıttır.
4. **Eksik kanıt:** bulunursa kararı değiştirecek somut bilgi. "Daha çok araştırma gerekir" yazılmaz.
5. **Karar:** kanıtın izin verdiği en geniş ifade. İddia tutmuyorsa daralt. Yüzdeyle güven yazma.
6. `harita.json` biçimi betiğin başındadır. Her kaynak `kaynaklar.json` içinde ve `DOGRULANDI` olmalı (`kaynak_id`); `alinti` kaynaktan kısa ve birebir, `yer` sayfa veya tablo. Çürütenlerin ve kararı taşıyanların tam metnini açmaya çalış; açılamazsa `"okunan": "ozet"`.
   `python "<konu>/scripts/harita.py" harita.json --dogrulama dogrulama.json --cikti kanit/harita`
7. PNG dosyasını açıp bak: taşan metin varsa `bulgu` alanını kısalt (en çok 25 sözcük). Kullanıcıya şunları söyle: karar, en güçlü karşı kanıt, en önemli eksik. Çizilmiş harita iddianın doğru olduğunu göstermez; yalnızca dayanakların izlenebilir olduğunu gösterir.
