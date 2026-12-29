# Açık veri seti arama ve seçme

Amaç, araştırma sorusunu yanıtlayabilecek, yasal ve etik olarak kullanılabilecek hazır veriyi bulmak. Az sayıda, denetlenmiş veri seti sun.

## 1. Ara

Önce soruyu yaz: hangi değişkenler, hangi grup, hangi ülke, hangi yıllar, kesitsel mi boylamsal mı. Sonra 2-4 İngilizce sorgu:

```
python "<skill>/scripts/veri_ara.py" ara --anahtar "teacher burnout" 'teacher AND ("job satisfaction" OR stress)' --cikti kanit/veri.md
```

- `--ulke Turkey` Türkiye verisini, `--yil 10` son yılları süzer. Türkiye için az sonuç çıkarsa ülkesiz de ara; Türkçe başlıklı kayıtlar için Türkçe terimle ayrıca dene.
- Dışarıya yalnızca terimler gider: yayımlanmamış başlık, bulgu veya kişi adı yazma.
- `ARANAMADI` yazan kaynakta "veri yok" deme. Sıfır sonuç da kanıt değildir; terimi genişletip yinele.
- Betik Harvard Dataverse, ICPSR, GESIS ve OECD sitelerinde doğrudan arama yapmaz. DOI'li kayıtlarının bir bölümü DataCite üzerinden gelir. Gerekirse aşağıdaki sayfalara tarayıcıyla bak.
- Alandaki yayınların "Data availability" bölümleri en iyi ipucudur: `kaynaklar.json` içindeki yakın yayınlarda hangi verinin kullanıldığına bak.

## 2. Büyük araştırmalar

Kullanıma hazır, büyük örneklemli veriler çoğunlukla buradadır. Türkiye'nin ilgili yılda yer alıp almadığını, dosyanın erişim koşulunu ve değişkenleri her seferinde sayfasından denetle; ezberden yazma.

| Alan | Kaynak | Adres |
|---|---|---|
| Öğrenci başarısı, 15 yaş | OECD PISA | https://webfs.oecd.org/pisa2022/index.html |
| Öğretmen ve okul yöneticisi | OECD TALIS | https://webfs.oecd.org/talis/index.html |
| Matematik, fen, okuma başarısı | TIMSS, PIRLS | https://timssandpirls.bc.edu/databases-landing.html |
| Diğer IEA araştırmaları (ICCS, ICILS...) | IEA | https://www.iea.nl/data-tools/repository |
| Tutum ve değerler | Avrupa Sosyal Araştırması (ESS) | https://www.europeansocialsurvey.org/data-portal |
| Tutum ve değerler | Dünya Değerler Araştırması (WVS), ISSP | https://www.worldvaluessurvey.org/ , https://issp.org/ |
| Sağlık ve nüfus | DHS | https://dhsprogram.com/data/ |
| Avrupa resmî istatistik mikro verisi | Eurostat | https://ec.europa.eu/eurostat/web/microdata |
| Türkiye tabloları | TÜİK veri portalı | https://veriportali.tuik.gov.tr/ |
| Türkiye mikro verisi | TÜİK mikro veri | https://www.tuik.gov.tr/Kurumsal/Mikro_Veri |
| Yükseköğretim sayıları | YÖK istatistik | https://istatistik.yok.gov.tr/ |
| Türkiye araştırma verileri | TÜBİTAK Aperta | https://aperta.ulakbim.gov.tr/ |
| Alanın veri arşivini bulmak | re3data, Google Dataset Search | https://www.re3data.org/ , https://datasetsearch.research.google.com/ |

**TÜİK mikro verisi** (sayfasına 2026-12-29'da bakıldı): başvuru https://ty.tuik.gov.tr üzerinden yapılır. B grubu veriler taahhütname imzalanınca verilir; A grubu yalnızca TÜİK Veri Araştırma Merkezlerinde çalışılır ve çıktılar denetlenir. Üniversite araştırmacıları için genelde ücretlidir. Güncel ücreti ve ücretsiz verilen durumları sayfadan oku, kullanıcıya tarihiyle söyle. Başvuruyu kullanıcı yapar.

## 3. Denetle

En umut veren 3-6 kaydı aç: `python "<skill>/scripts/veri_ara.py" ayrinti 10.xxxx/yyyy --cikti kanit/veri_ayrinti.md`, ardından sayfasını, kod kitabını veya benioku dosyasını oku. Her biri için yaz; bulamadığına "belirtilmemiş" de, tahmin etme:

1. **Soruya uygunluk:** bağımlı, bağımsız ve kontrol değişkenleri veride var mı? Kod kitabında gördüğün değişken adını yaz. Yalnızca başlığa bakıp "uygun" deme.
2. **Kim, ne zaman, nerede:** örneklem büyüklüğü ve seçim yolu, ülke, yıl, ölçüm sayısı. Örneklem gereken sayıya yetiyor mu (`<makale>/veri/orneklem.md`)?
3. **Ölçüm:** hangi ölçek, madde düzeyinde mi yoksa toplam puan mı, Türkçe uyarlaması var mı.
4. **Erişim ve lisans:** gerçekten indirilebiliyor mu, kayıt veya onay gerekiyor mu, lisans akademik kullanıma ve türetilmiş veri paylaşımına izin veriyor mu (ND ve "Scientific Use" kısıtlarına dikkat). Lisans yoksa izin var sayma, hazırlayana sorulmasını öner. Açık lisans, dosyanın eksiksiz olduğu anlamına gelmez.
5. **Ağırlık ve küme:** PISA, TIMSS, TALIS, ESS gibi verilerde örneklem ağırlığı, kümelenme ve varsa olası değerler (plausible values) analize girmelidir; yok sayılırsa sonuç yanlış olur.
6. **Kalite:** kayıt bir makaleye bağlı mı, benioku ve kod kitabı var mı, sürümü ve hazırlayanı belli mi. Zenodo, Mendeley Data ve figshare kayıtları hakemlikten geçmez: makalesiz, açıklamasız, yapay görünen veriyi önerme. Simülasyon verisini gerçek veri gibi sunma.
7. **Kullanılmışlık:** bu veriyle aynı soru yanıtlanmış mı? Veri setinin adını konuyla birlikte `tara.py yakin` ile ara. Çok kullanılan verilerde özgünlük en büyük risktir.

## 4. Kurallar

- Bu aşamada veri dosyasını indirme. Kullanıcı seçerse dosya adını, kaynağını ve boyutunu söyleyip onay al. Kayıt, sözleşme ve başvuruyu kullanıcı yapar.
- Soru ve analiz planı, veriye bakıp anlamlı ilişki aranmadan önce yazılır. Mümkünse ikincil veri için ön kayıt öner.
- Açık veri, etik kurul gerekmediği anlamına kendiliğinden gelmez. Kişilere ait veriyse `<skill>/../etik/veri/kurul.md` ile bak; kurumun kararını kullanıcı alır. Kişileri yeniden tanımlamaya çalışma, veri kümelerini bu amaçla birleştirme.
- Veri seti makalede kaynakçaya girer: hazırlayan, yıl, ad, sürüm, depo, DOI. DataCite DOI'leri Crossref'te bulunmaz; `kaynak_dogrula.py` bulamazsa uydurma sayma, `veri_ara.py ayrinti` ile doğrula.

## 5. Sun

En fazla 5 veri seti, uygunluk sırasıyla:

| Veri seti (DOI veya adres) | Kim, yıl, ülke, n | Soruyla ilgili değişkenler | Erişim ve lisans | Eksiği veya riski |
|---|---|---|---|---|

Altına yaz: hangi veri neden ilk sırada, hangi bilgi kod kitabından okundu ve hangisi yalnızca kayıttan geliyor, hangi kaynaklar ve terimler tarandı, ne aranamadı. Uygun veri yoksa bunu söyle; eksik değişkeni ve kendi verisini toplamanın gerekip gerekmediğini belirt.
