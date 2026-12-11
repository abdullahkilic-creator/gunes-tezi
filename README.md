# Güneş Döngüleri 23–25: Güneş Patlamaları, Güneş Lekeleri ve Jeomanyetik Etkiler

**Lisans tezi · Tunahan İnci · 2026**

2000–2025 döneminde güneş aktivitesinin nasıl değiştiğini ve bu aktivitenin Dünya'daki jeomanyetik fırtınalara nasıl yansıdığını GOES X-ışını, SILSO güneş lekesi ve NASA OMNI2 verileriyle inceleyen zaman serisi analizi.

> **Geliştirme kopyası:** Bu depo, Tunahan İnci'nin [orijinal tez deposunun](https://github.com/tunahandv/gunes-tezi) fork'udur. Mevcut analizler ve yazar bilgisi korunur; bu kopyada yeni tahmin modelleri ve bağımsız doğrulama deneyleri geliştirilir.

- **Geliştirme sitesi:** https://abdullahkilic-creator.github.io/gunes-tezi/
- **Proje defteri** (kararlar, bulgular, yol haritası): https://abdullahkilic-creator.github.io/gunes-tezi/proje-defteri.html
- **Orijinal tez sitesi:** https://tunahandv.github.io/gunes-tezi/

## Araştırma soruları

| | Soru | Durum |
|---|---|---|
| S1 | Patlama sayısı ve şiddeti döngüden döngüye nasıl değişiyor? | Sonuç var |
| S2 | Leke sayısıyla patlamalar ve fırtınalar arasında gecikme var mı? | 08: anlamlılık testleri mevcut; nedensellik iddiası yok |
| S3 | Patlama büyüklükleri güç yasasına uyuyor mu? | 09–10: döngü bazında güç yasası ve duyarlılık analizleri mevcut |
| S4 | SARIMA, Prophet ve LSTM basit referans modelleri geçebiliyor mu? | Tarihsel deneyler mevcut; bazı hedeflerde referans geçilemiyor |
| S5 | Büyük patlamalardan sonra fırtına olasılığı ne kadar artıyor? | Sonuç var |

## Öne çıkan bulgular

1. **Veri homojenleştirme sonucu değiştiriyor.** NOAA operasyonel listesindeki 0,7 ölçek çarpanı ve uydular arası kalibrasyon farkları düzeltilmeseydi Döngü 25 / Döngü 24 oranı 2,39 olarak raporlanacaktı. Düzeltilmiş değer 1,40. GOES-16 / GOES-15 oranı (1,08) Hudson ve ark. (2023) ile uyumlu.
2. **Döngü 23 leke başına hem daha çok büyük patlama hem daha çok şiddetli fırtına üretti.** 1000 leke başına M+X: Döngü 23 → 325,6, Döngü 24 → 215,8, Döngü 25 → 302,7. D23/D24 = 1,51 (blok bootstrap %95 GA 1,20–2,07, p < 0,001). Uydu kalibrasyonundan bağımsız Dst verisinde şiddetli fırtına günü D23/D24 = 1,97 (p = 0,005). Döngü 24 ile 25 arasındaki fark (1,40) anlamlı değil (p = 0,09).
3. **Büyük patlama fırtına olasılığını artırıyor.** Patlamadan sonraki 12–96 saatte şiddetli fırtına (Dst ≤ −100 nT) olasılığı, rastgele zamanlara göre: M1–M5 1,42×, M5–X1 1,61×, ≥X1 2,67× (tümü p < 0,002). Lojistik regresyon: akı 10 kat artınca şiddetli fırtına odds'u 3,4 katına çıkıyor (z = 6,7). Patlamanın disk üzerindeki konumu anlamlı fark yaratmıyor.
4. **Fırtınanın büyüklüğünü patlamanın büyüklüğü belirlemiyor.** Analiz penceresindeki en güçlü fırtınadan (2003-11-20, Dst −422 nT) önceki 4 günün en büyük patlaması M7.9. Kayıtlı en büyük patlamanın (2003-11-04, batı kenarı) ardından Dst yalnızca −29 nT.

## Depo yapısı

```
notebooks/   Google Colab defterleri, çalıştırma sırasıyla
docs/        Tez sitesi (index.html) ve proje defteri; GitHub Pages buradan yayınlanır
data/        tez_verisi.json: sitedeki tüm grafik ve sayıların kaynağı (07 defterinin çıktısı)
```

| Defter | İçerik |
|---|---|
| `01_veri_cekme` | SILSO leke sayıları, 2000–2025 OMNI2 saatlik veri, HEK flare listesi |
| `02_flare_homojen_A` | HEK listesinin teşhisi, NCEI bilimsel kalite flare özetlerinin indirilmesi |
| `02_flare_homojen_B` | 12 GOES uydusunun birleştirilmesi, ölçek farkının ölçülmesi, doymuş patlamalar |
| `03_capraz_kalibrasyon` | Uydular arası kalibrasyon (ağırlıklı en küçük kareler + bootstrap) |
| `04_kopru_tarama` | 1 dakikalık veride eski–yeni uydu çakışmalarının taranması |
| `05_kopru_senaryolar` | 2009 köprüsü, M sınıfı duyarlılık analizi, Döngü 23 senaryoları |
| `06_dunyaya_etki` | Nihai liste (S4), üst üste bindirilmiş olay analizi, fırtına olasılığı, gecikme, vakalar |
| `07_web_verisi` | Site için `tez_verisi.json` dosyasının üretilmesi |
| `08_anlamlilik` | Blok bootstrap, faz rastgeleleştirilmiş yapay seriler, rastgele küme ve permütasyon testleri |
| `09_tam_dongu_ve_siddet` | Döngü 23'ün 1996–1999 ile tamamlanması, faz eşleşmeli karşılaştırma, patlama büyüklüğü–fırtına şiddeti, döngü bazında güç yasası; veri kalitesi kontrolleri |
| `10_guc_yasasi_ve_cme` | Güç yasası duyarlılığı (alt sınır, net/ham akı, uydu çiftleri); CME verisi (CDAW LASCO, Richardson–Cane ICME, DONKI) ile doğrulama, varış süresi, fırtına şiddetini açıklayan etkenler ve patlama–CME–fırtına zinciri |
| `11_tahmin_modelleri` | S4: leke sayısı ve M+X tahmini; referanslar (geçen ay, döngü ortalaması) karşısında ARIMA, Prophet, LSTM ve topluluk; Döngü 25 üzerinde kayan başlangıçlı test, Diebold–Mariano |
| `11b_en_iyi_tahmin` | En iyi tahmin: eğitim / doğrulama (Döngü 24) / test (Döngü 25) ayrımı; nedensel döngü evresi, gradyan artırma, ayarı doğrulamada seçilen LSTM, ağırlıkları doğrulamada bulunan topluluk, uyumlu %80 bant; 2026–2028 beklentisi |
| `11c_duzlestirilmis_tahmin` | Düzleştirilmiş leke sayısını hedefleyen modeller (11B tasarımı), doğruluk yüzdeleri, Döngü 25 tepesinin NOAA/NASA paneli ve NOAA 2023 güncellemesiyle karşılaştırılması, M+X ve fırtına günlerinde 12 aylık toplam doğruluğu |
| `12_on_yillik_gorunum` | 2027–2036 olasılıksal görünüm: 5000 Monte Carlo geleceği (11B tahmini + Döngü 25 sönüşü + Döngü 26 başlangıç ve genlik belirsizliği), döngüden döngüye verim farkı, yıllık beklenen M+X, X, şiddetli fırtına günü, proton olayı ve nadir olayların (≥X10, Dst ≤ −250, ≥1000 pfu) olasılıkları; zayıf / ortalama / güçlü Döngü 26 senaryoları |
| `13_dst_ve_yarikure` | Geçici Dst'nin bağımsız Kp ile denetimi; döngüler arası fırtına sonuçlarının Kp (G2, G3) ile tekrarı; patlamaların kuzey–güney yarıküre asimetrisi, SILSO yarıküre leke sayısıyla karşılaştırma ve fırtına olasılığına etkisi |
| `14_sep` | Güneş proton olayları (NOAA listesi, 1976–): döngülere göre 1000 leke başına oran (D21–D25), patlama sınıfı, CME ve kaynak boylamına göre SEP olasılığı, lojistik regresyon, proton akısını belirleyen etkenler |
| `15_sep_ve_konum` | NOAA proton olayı listesinin NCEI güncel kopyası (1976–2026) ile D25 dahil döngü karşılaştırması (OMNI2 proton akısı yalnızca tanı); eksik patlama konumlarını NOAA bölge numarası ve diferansiyel dönüşle tamamlama; D25 dahil döngü karşılaştırması, yarıküre asimetrisi ve batı/doğu–SEP |
| `16_donki_3b_cme` | NASA DONKI 3B CME çözümlemeleri (2010–2025): izdüşüm etkisi, 3B hızla varış süresi, Dünya'ya açısal uzaklık ve fırtına şiddeti, Dünya'ya yönelik CME'lerin sonuçları |

## Çalıştırma

Defterler Google Colab için yazıldı ve verileri Google Drive'da `gunes_tezi/` klasörüne kaydeder. Sırayla çalıştırılmalıdır (01 → 07). Ham veriler depoya eklenmedi; 01 ve 02A defterleri onları resmi kaynaklardan yeniden indirir ve her dosyanın adresini, indirme zamanını ve SHA-256 özetini `data/indirme_kaydi.json` dosyasına yazar.

Kullanılan başlıca kütüphaneler: `pandas`, `numpy`, `matplotlib`, `xarray`, `scipy`, `requests`, `sunpy[net]`.

## Veri kaynakları

- **SILSO**, Belçika Kraliyet Gözlemevi: güneş lekesi sayısı, sürüm 2.0 — https://www.sidc.be/SILSO/
- **NASA SPDF OMNI2**: saatlik Dst, Kp, güneş rüzgârı — https://spdf.gsfc.nasa.gov/
- **NOAA NCEI**: GOES XRS bilimsel kalite flare özetleri (GOES 8–19) — https://www.ncei.noaa.gov/products/goes-r-extreme-ultraviolet-xray-irradiance
- **HEK**: NOAA SWPC operasyonel flare olayları (karşılaştırma için)

## Kaynakça

- Hudson, H. S., Cliver, E. W., White, S. M., Machol, J. ve ark. (2023). *The greatest GOES soft X-ray flares: Saturation and recalibration over two Hale cycles.* arXiv:2310.11457.

## Sıradaki adımlar

1. ~~Danışmana sunum ve konu onayı~~ (onaylandı)
2. 08–10 sonuçlarının, örneklem büyüklüklerinin ve güç yasası duyarlılıklarının yeniden doğrulanması.
3. 11B/11C tahmin aralıklarının bağımsız zamansal kalibrasyonu; fırtına gününde referansın gerisinde kalan 11C sonucu açıkça raporlanır.
4. 12 risk modelinin aynı hedef ve dönemlerde tarihsel doğrulanması.
5. ICME ilişkilendirmesi, halo CME izdüşümü ve Dst/SYM-H duyarlılığı.

Bilimsel kabul koşulları: [kritik kapılar](research/critical-research-gates.md), [protokol](research/protocol-v1.md), [yol haritası](research/ROADMAP.md). Retrospektif deneyler operasyonel tahmin değildir; mevcut tahmin bantları kalibre edilmiş kabul edilmez.

## Model laboratuvarı (geliştirme)

- [Model Lab](https://abdullahkilic-creator.github.io/gunes-tezi/model-lab.html): deneylerin doğrulama ve tarihsel test sonuçları, kaynak sürümleri ve geçmişi.
- 17 numaralı defter, aylık M+X sayısının 12 aylık toplamı için pilot deneydir. Bu sonuçlar tezin orijinal sonuçlarından ayrıdır.
- Yerelde Python 3.13 ile `pip install -r requirements-lab.txt`, ardından `python scripts/run_experiments.py` çalıştırılabilir. Kaynak veri blob'u sabitlenmiştir; veri değişikliği yeni deney protokolü gerektirir.
- Her çalıştırma `docs/model-results/history.json` dosyasına ayrı bir kayıt ekler. Model seçimi doğrulama verisine göre yapılır; tarihsel test daha önce görüldüğü için kör test değildir. Yalnızca gözden geçirilmiş sonuçlar ana teze aktarılmalıdır.
