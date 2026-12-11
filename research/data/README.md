# Veri hazırlama ve kaynak kayıtları

Bu aşama ana tezden bağımsızdır. [Snapshot denetimi](snapshot-v1-audit.json) mevcut aylık JSON üzerinden yapılmıştır; [protokol](../protocol-v1.md) model değerlendirme taslağıdır.

## Kaynaklar ve birimler
- **WDC-SILSO, Royal Observatory of Belgium, Brussels**: [aylık toplam leke sayısı v2.0](https://www.sidc.be/SILSO/infosnmtot), `SN_m_tot_V2.0.csv`. SN boyutsuz, -1 eksik; 1 kesin / 0 geçici. Kaynak ve [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) koşulları korunur; burada aylık seriden 1996–2025 aralığı seçilir. Ticari kullanıma uygunluk ayrıca incelenmelidir.
- **NASA SPDF OMNI2**: [saatlik format ve eksik değer kodları](https://omniweb.gsfc.nasa.gov/html/ow_data.html), [DOI:10.48322/1shr-ht18](https://doi.org/10.48322/1shr-ht18). Yıllık ASCII kaynakları (1996–2025). F10.7 sfu (1 sfu = 10^-22 W m^-2 Hz^-1), GSM Bz nT, hız km/s, yoğunluk cm^-3, Dst nT, Kp boyutsuz, ap nT. Dst'nin son yılları geçici olabilir.
- **Kalibre GOES**: Tunahan'ın orijinal `flare_final_1996.parquet` çıktısı, kalibrasyon katsayıları ve indirme manifesti özel arşivde bulunmaktadır. [Aşama 16 denetimi](../phase16-original-goes-audit.md) iki katalogda 77.789 olayın sınıf ve tepe zamanlarının, 360 aylık katalog toplamlarının ve 312 aylık eski özetle kesişimin eşleştiğini gösterir. 1996–1999 için katalogda 717 M+X (46 X) tespiti vardır; sürekli gözlem kapsamı ve tarihsel yayın zamanı doğrulanmadığından mevcut eğitim adayı tablodaki 48 ay hâlâ null bırakılır. Katalogdaki sıfır tespit, ölçüm kapsamının tam olduğu anlamına gelmez. Orijinal ve yeniden üretilen kataloglar ayrı tutulur; standart Parquet okuyucusuyla çapraz kontrol ve olay gruplama denetimi açıktır.
- **NASA DONKI/LASCO/ICME/SEP**: olay bazlı ayrı veri seti (10, 14–16), kısa vadeli modeller için sonraki aşamalarda; model girdisi olarak kullanılacak olayların yayın/erişim zamanı da gerekli.

## Çalıştırma
```sh
python -m pip install -r requirements-lab.txt
python -m unittest discover -s tests -p 'test_research_data.py'
python scripts/build_research_dataset.py --out research-output
```
İnternet erişimi gerekir. Kaynak dosyaları `research-output/raw` içine alınır ve tekrar kullanılır; yeni kaynak sürümü için yeni çıktı dizini seçin. Kaynak URL, byte, SHA-256 ve edinme zamanı manifestte tutulur. Ham dosyalar ana depoya yazılmaz. GitHub Actions ilk çalıştırmada aday aylık tablo ve kaynak manifesti üretir, ham arşivi 30 gün saklar. Ham arşiv uzun vadeli arşive alınmalıdır.

## Çıktı sözlüğü
- `month`: UTC takvim ayı, 1996-01…2025-12.
- `sn`, `sn_definitive`: SILSO güncel indirilen sürüm; `legacy_sn` önceki JSON. Eski/yeni farkı raporlanır.
- `mx_legacy`, `x_legacy`: eski kalibre aylık özet, 2000–2025; önceki aylar null. Ham katalog kapsaması henüz doğrulanmadı.
- `f107_mean_sfu`, `speed_mean_kms`, `density_mean_cm3`, `bz_south_fraction`, `vbs_mean`, `kp_mean`, `ap_mean_nt`: geçmiş ayın ölçüm özetleri; %90 kapsama altındaysa null. F10.7 için önce günlük ortalama alınır ve günlük kapsama kullanılır. VBs = V*max(-Bz,0), iki değişkenin birlikte geçerli olduğu saatler. Her özetin yanında kapsama oranı vardır.
- `storm50_days`, `storm100_days`: bir gün içinde eşik gözlenmişse olay günü; eşik görülmemiş ve 24 saatin tamamı gözlenmişse olay yok; aksi halde bilinmiyor. Aylık kesin sayı, tüm günler sınıflandırılmışsa yazılır; aksi halde null. `*_lower` ve `*_upper` bilinmeyen günleri hesaba katan sınırlar. Olay sayısı bağımsız fırtına sayısı değil, fırtınalı takvim günüdür.
- `legacy_storm50_days`, `legacy_storm100_days`: karşılaştırma için orijinal aylık değerler.

**Aday veri**: retrospektif; operasyonel yayın gecikmeleri henüz modellenmedi. Hiçbir merkezlenmiş düzgünleştirilmiş seri özellik olarak eklenmez. Eğitim/normalizasyon/imputasyon bu aşamada yapılmaz.

## Gözlem kapsamı — Aşama 17
[GOES XRS-B dakika denetimi](../phase17-xrs-exposure-pilot.md) 2009'da 12 ortak günde 24 ham dosya üzerinde yürütüldü. 17.280 benzersiz dakikanın 17.179'unda en az bir geçerli XRS-B gözlemi var; 101 dakika eksik. Kapsam günlük dosya listesi yerine kalite bayrakları, akı geçerlilik aralığı, örnek sayısı ve UTC zaman ızgarasıyla ölçüldü. Örneklem 1996–1999'u kapsamıyor. NOAA bilimsel veri sürüm tarihleri 2025 olduğundan geçmişteki operasyonel veri erişimi ayrı doğrulanmalıdır. Mevcut eğitim adayında 48 ay null kalır.
