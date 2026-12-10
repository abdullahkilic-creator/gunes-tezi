# Güneş–Dünya etkileşimi: veri genişletme (v0.1)

## Amaç
Mevcut 12 ay toplam şiddetli fırtınalı gün modelinin 100−WAPE değeri yaklaşık %31; son 12 ay tekrarı yaklaşık %40 (11C). Bu farkın veri yetersizliğinden kaynaklandığı henüz kanıtlanmadı. Veri genişletme ve keşif analizi tamamlanmadan yeni model seçilmez.

## Kaynak envanteri
| Kaynak | İçerik | Kullanım | Durum |
|---|---|---|---|
| [NASA OMNI2](https://omniweb.gsfc.nasa.gov/ow.html), [format](https://omniweb.gsfc.nasa.gov/html/ow_data.html) | Saatlik IMF B, By/Bz GSM, hız, yoğunluk, proton sıcaklığı, basınç, elektrik alanı, Dst, Kp, ap, F10.7 | 1963–2025; aylık/ günlük aday, kapsama ve fırtına etiketi denetimi | Bu aşamada otomatik indirme |
| [WDC-SILSO](https://www.sidc.be/SILSO/datafiles) | Aylık leke sayısı v2.0 | Güneş döngüsü; 1963–2025 | Bu aşamada otomatik indirme |
| [SOHO/LASCO CDAW v2](https://cdaw.gsfc.nasa.gov/CME_list/) | 1996+ CME hızı, açısal genişlik, halo, veri boşlukları | Günler ölçeğinde olay riski, uzun vadede geçmiş oranlar | Sonraki veri paketi; orijinal 10 defteri incelenecek |
| [NASA DONKI](https://ccmc.gsfc.nasa.gov/tools/DONKI/) / [CCMC API](https://ccmc.gsfc.nasa.gov/tools/API/) | CME 3B hız, yön, yarı açı, olay ve analiz zamanları | 2010+; geçmişte mevcut analizleri ayır | Sonraki veri paketi; yayın zamanı, katalog güncellemeleri, kullanım politikası kontrolü |
| [CCMC Earth CME Scoreboard](https://ccmc.gsfc.nasa.gov/tools/API/) | Arşivlenmiş CME varış tahminleri | Karşılaştırma ve varış zamanı | Sonraki veri paketi |
| [NOAA DSCOVR](https://www.ncei.noaa.gov/products/deep-space-climate-observatory-dscovr) / ACE | Dünya önündeki L1 plazma ve manyetik alan | Dakikalar ölçeğinde uyarı, ölçüm ve yayın zamanları | Sonraki veri paketi |
| [NASA High Resolution OMNI](https://omniweb.gsfc.nasa.gov/html/omni_min_data.html) | 1/5 dk zaman kaydırılmış IMF ve plazma | Yakın-Dünya fiziği ve retrospektif saatlik model | Sonraki veri paketi; gerçek zamanlı L1 tahminiyle eşdeğer değil |
| [Kyoto Dst](https://wdc.kugi.kyoto-u.ac.jp/dstae/index.html) | 1957+ saatlik Dst | Bağımsız erişim yoluyla hedef kontrolü; OMNI Dst de Kyoto kaynaklı | Sonraki çapraz kontrol |
| [NOAA koronal delikler/HSS](https://www.spaceweather.gov/phenomena/solar-wind) | Koronal delik kaynaklı hızlı akımlar, Güneş dönüşü | Tekrarlayan aktivite; gerçek olay kataloğu ayrıca edinilecek | Araştırılacak |

## Fiziksel veri sözlüğü ve sınırlar
OMNI2 saatlik ortalamalar Dünya yakınındaki şok cephesine kaydırılmıştır; L1 ölçümünün ham erişim zamanı değildir. Saat t etiketi [t,t+1 saat) ortalamasıdır. Gün ve ay özetleri ancak ilgili dönem tamamlandıktan sonra kullanılabilir. Retrospektif kesinleştirilmiş veri gerçek zamanlı yayımlanma gecikmesini temsil etmez.

- B (nT), By/Bz GSM (nT), V (km/s), proton yoğunluğu (cm⁻³), sıcaklığı (K), dinamik basınç (nPa), Ey (mV/m), F10.7 (sfu), Kp, ap (nT), Dst (nT).
- VBs = V × max(−Bz,0) × 10⁻³ (mV/m); iki değişkenin aynı saatte geçerli olması şart.
- Hız ≥500 km/s ve Bz ≤−5 nT saat oranları keşif amaçlı eşiklerdir, HSS/CME olay etiketi değildir.
- Özetler en az %90 geçerli saat gerektirir (F10.7 günlük değer). Eksik ölçüm hiçbir zaman sıfıra çevrilmez. Fırtınalı gün: Dst≤−100 nT (ayrıca −50 eşiği); kesin değilse alt/üst sınır saklanır.
- 1963–2025: 756 takvim ayı, 1963 yılı IMF kısmi; satır takvimi ölçüm kapsaması anlamına gelmez. Tarihsel boşluklar değişken bazında raporlanır. Kyoto Dst'nin 2021 ve sonrası OMNI2 değerleri geçici olabilir.
- Uzun vadeli tahmin: yalnızca geçmiş fiziksel özetler, geçmiş fırtına günleri ve döngü verileri. 1–3 günlük olay riski: tahmin anına kadar yayımlanmış CME/HSS verisi. Saatlik risk: uygun gecikmeli L1 verisi. Bunlar farklı hedeflerdir; başarı oranları karıştırılmaz.
- Fırtına günleri olay sayısı değildir. Birden çok gün süren aynı fırtına birden çok gün üretir.

## Çıktı
`research/data/sun-earth/candidate/monthly.csv` ve `manifest.json` (aday, onaylı değil). Günlük ve saatlik seçilmiş sütunlar, ham kaynaklar ve SHA-256 kayıtları Actions artifact içindedir. Artifact 30 gün sonra silinir; kalıcı veri arşivi ayrıca kurulmalıdır. Önceki 1996–2025 aday ve 2000–2025 JSON ile Dst/SN eşleşmesi kontrol edilir; farklar varsa raporlanır, otomatik olarak değiştirilmez. Kalibre patlama 1996–1999 boşluğu bu iş akışıyla kapanmaz.

Kaynaklar: NASA SPDF OMNIWeb (King/Papitashvili); WDC-SILSO, Royal Observatory of Belgium, Brussels (CC BY-NC 4.0); WDC Kyoto. Ek kaynaklar kullanıldığında ilgili atıf ve kullanım koşulları korunacaktır.
