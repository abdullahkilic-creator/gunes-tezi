# Güneş–Dünya olay katalogları — edinme planı v1

Amaç: Güneş'teki bir olayı Dünya'daki sonuçla ilişkilendirebilmek; CME dışı hızlı akımlar, negatif örnekler ve operasyonel tahmin karşılaştırmaları da dahil. Bu aşamada hiçbir model eğitilmez.

## Paket A: doğrudan dosyalar
| Kaynak | Bağlantı | Kapsam (kaynak tanımı) | Kullanım |
|---|---|---|---|
| NASA/ESA SOHO LASCO CDAW v2 | [Katalog](https://cdaw.gsfc.nasa.gov/CME_list/), [metin](https://cdaw.gsfc.nasa.gov/CME_list/UNIVERSAL_ver2/text_ver/univ_all.txt) | 1996+ | CME ilk görünme, izdüşüm hızı, açısal genişlik; gözlenmeyen olaylar ve veri boşlukları var |
| Richardson & Cane ICME | [NASA SPDF](https://spdf.gsfc.nasa.gov/pub/pre_generated_plots/ace/level3/icmetable2.html), [DOI](https://doi.org/10.7910/DVN/C2MHTH) | 1996+ | Yerinde gözlenen Dünya yakınındaki ICME, varış ve Dst; olay sonrası etiket, girdisi değil |
| HELIO4CAST ICMECAT v2.3 | [Katalog](https://helioforecast.space/icmecat), [CSV](https://helioforecast.space/static/sync/icmecat/HELIO4CAST_ICMECAT_v23.csv) | 1990-12–2025-08, 1976 kayıt (tüm uzay araçları) | Çok noktadan ölçümler; sadece Wind gibi Dünya yakınındaki uygun konumlar hedef olarak kullanılır |
| HELIO4CAST SIRCAT v1.0 | [Katalog](https://helioforecast.space/sircat), [DOI](https://doi.org/10.6084/m9.figshare.12416906) | 2007-01–2018-07, 1018 kayıt (tüm uzay araçları) | Hızlı akımlar ve etkileşim bölgeleri; Wind alt kümesi, diğer gözlemler ayrı |
| GFZ Potsdam | [Kp/ap/SN/F10.7](https://kp.gfz.de/en/data), [DOI](https://doi.org/10.5880/Kp.0001) | 1932+ | Uzun dönem Kp hedefi, geomanyetik aktivite, kaynaklar arası kontrol; Kp ve Dst farklı fiziksel indislerdir |

## Paket B: tarihsel Güneş ve tahmin kayıtları — kaynak tespit edildi, henüz toplu indirilmedi
- NASA DONKI [API](https://api.nasa.gov/): CME/CMEAnalysis, WSAEnlilSimulations, FLR, SEP, GST. 2010–2025 aralığının kapsaması sorgulanmalı. `mostAccurateOnly=false`, zamanında yayımlanmış analiz seçimi, submissionTime/issueTime ve sonradan yapılan güncellemeler kontrol edilmeli. Gerekli olduğunda kullanıcı kendi NASA anahtarını GitHub Secret olarak saklar; anahtar asla depoya yazılmaz.
- NOAA [SRS günlük aktif bölge raporları](https://www.ngdc.noaa.gov/stp/space-weather/swpc-products/daily_reports/solar_region_summaries/): 1996+, konum, alan, manyetik sınıf, yayın zamanı. [NOAA NCEI arşiv açıklaması](https://www.ncei.noaa.gov/products/space-weather/partners/swpc-products-and-data).
- NOAA [3 günlük jeomanyetik tahmin](https://www.ngdc.noaa.gov/stp/space-weather/swpc-products/daily_reports/geomag_forecast/): Kasım 2022+, gerçek yayımlanmış tahmin karşılaştırması. [Daypre](https://www.ngdc.noaa.gov/stp/space-weather/swpc-products/daily_reports/daypre/) Aralık 2013+; dizin boşlukları nedeniyle tüm yıllar mevcut varsayılmaz.
- NOAA NCEI [WSA-Enlil arşivi](https://www.ncei.noaa.gov/products/space-weather/partners/swpc-products-and-data): 2011-11-21+, fiziksel 1–4 günlük güneş rüzgârı/CME tahminleri.
- [Kyoto Dst/AE HAPI](https://wdc.kugi.kyoto-u.ac.jp/dstae/index.html): Dst 1957+, AE 1957+ (boş dönemler var). Kyoto Dst'nin OMNI'de de kullanıldığı unutulmamalı, bağımsız fiziksel ölçüm gibi sayılmaz. Nihai Dst'nin ticari olmayan kullanım koşullarını gözet.
- [NASA yüksek çözünürlüklü OMNI](https://omniweb.gsfc.nasa.gov/html/omni_min_data.html): 1995+ 1/5 dk zaman kaydırılmış veri; yalnız ayrı kısa vadeli araştırma için. [NOAA DSCOVR](https://www.ncei.noaa.gov/products/deep-space-climate-observatory-dscovr) ve ACE ham L1 ölçümlerinin gerçek ölçüm/yayın zamanlarını ayrı topla.
- GOES kalibre 1996–1999 (orijinal 02–09), SDO/HMI aktif bölge manyetik özellikleri, koronal delik alanı ve 27 günlük tekrar örüntüleri: sonraki paket; veri kaynağı, örneklem ve yayın zamanı doğrulanmadan kullanılmaz.

## İndirme ve inceleme
`python scripts/collect_event_catalogs.py --out event-catalog-output`
Kaynaklar tek tek indirilir; HTML hata sayfası, beklenmeyen sütunlar, yanlış tarih kapsamı ve çok küçük dosya reddedilir. Her kaynak için HTTP erişim sonucu, SHA-256, boyut, edinme zamanı ve kaba içerik kontrolü kaydedilir. Hatalar manifestte açıkça görünür, boş kaynak başarı sayılmaz. Ham dosyalar GitHub Actions artifact'inde 30 gün tutulur; manifest GitHub'da saklanır. Kataloglar farklı araçlar ve tarihler içerebilir, toplamlar toplanamaz. Herhangi bir katalogdan yayın amaçlı sonuç çıkarılmadan önce atıf, lisans ve HELIO4CAST'ın olası ortak yazarlık için iletişim talebi gözden geçirilir. NASA CDAW'ın istediği ESA/NASA ve kurum atıfları korunur. GFZ Kp CC BY 4.0, DOI ve üretici atfı gerekir.

## Eşleştirme ilkesi
Olay ID'leri, zaman damgaları ve belirsiz ilişkiler saklanmalı; aynı CME'nin çok sayıda uzay aracı kaydı tek Dünya olayı olarak sayılmamalı. Gözlem yokluğu negatif etiket değildir. Gerçekleşen varış, sonradan ölçülen Bz, Dst minimumu ve olay sonrası katalog düzeltmeleri gelecek tahmininin girdisine konmaz. Model değerlendirmesi bağımsız negatif gün/pencerelerle ve zaman sıralı gruplarla yapılır. Veri edinme sonucu yalnızca aday envanterdir.
