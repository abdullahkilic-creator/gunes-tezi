# Güneş aktivitesi araştırma ve geliştirme yol haritası

Geliştirme kopyası: Abdullah Kılıç. Orijinal çalışma: [Tunahan İnci](https://github.com/tunahandv/gunes-tezi). Ana tez sonuçları yeni deneyler gözden geçirilmeden değiştirilmez.

| Aşama | Durum | Tamamlanma ölçütü |
|---|---|---|
| 0. Bilimsel ve teknik denetim | İlk kaynak kodu incelemesi tamamlandı | Ana site/defter/JSON karşılaştırması; tarayıcı görsel QA ayrı açık |
| 1. Veri altyapısı | Kısmen tamamlandı: 43/43 arşiv doğrulandı, GOES katalog karşılaştırması geçti | Standart Parquet okuyucu çapraz kontrolü, olay gruplama, gözlem kapsamı ve tarihsel veri sürümleri; aday veri onayı |
| 2. Deney protokolü | Taslak | Hedef/ufuk/başlangıç/dönem, referans, metrik ve sızıntı kontrolleri sabitlenir |
| 3. Patlama tahmini | Pilot 17 doğrulandı, yeni protokol bekleniyor | Doğrulamada karşılaştırma, sapma/evre analizi, kalibre veriyle tekrar üretim |
| 4. Fırtına tahmini | Bekliyor | Uzun vadeli sayım ve ayrı kısa vadeli olay olasılığı; referans karşılaştırması |
| 5. Belirsizlik | Bekliyor | Ufuk/evre bazlı kapsama, aralık genişliği, interval score |
| 6. Risk modeli | Bekliyor | Hindcast, Brier skill, kalibrasyon, iç içe olay tutarlılığı |
| 7. Kısa vadeli uzay havası | Bekliyor | Yayın zamanı bilinen veriler, bağımsız geçmiş test ve resmi referans |
| 8. Açıklanabilirlik | Bekliyor | Ablation, fiziksel değişkenlerin etkisi, yorum sınırları |
| 9. Web ve veri gezgini | Bekliyor | Kaynak/zaman/ufuk bilgisi, responsive ve erişilebilirlik testleri, canlı veri güncellik uyarısı |
| 10. Akademik dokümantasyon | Bekliyor | Yöntem, kaynakça, deney kimlikleri, kod/veri sürümleri, sınırlılıklar |

## Denetimde saptanan başlangıç problemleri
- 11C: 12 aylık M+X toplamı 100 − WAPE ~%48 (referans ~%45); Dst≤−100 günü ~%31 (referans ~%40).
- 17 pilotu: Ridge %57,83, aynı JSON üzerinde persistence %44,79; 62 örtüşen tahmin başlangıcı. 11C ile tam veri eşleştirilmedi.
- 11B/11C: %80 nominal tahmin bandının 24 aylık kapsaması sırasıyla %50 ve %11.
- 2027 M+X: iki ayrı model 121 (11B nokta beklentisi) ve 162 (12 Monte Carlo medyanı); 2028 dönemleri de eşit değil.
- Monte Carlo sınıfları iç içe olmasına rağmen ayrı çekiliyor; nadir olaylar için hindcast ve kalibrasyon gerekli.
- Yöntem ve README'de bazı eski durum açıklamaları bulunuyor. S2 anlamlılık sonuçları ve S3 güç yasası analizi daha açık sunulmalı.
- Ana HTML gömülü JSON kullanıyor; laboratuvar ayrı JSON okuyor. Veri hazırlama çıktıları otomatik olarak ana bilimsel sonuçlara yazılmaz.

## Aşama 1 geçiş kapısı
[Veri envanteri ve hazırlama](data/README.md) tamamlanmadan geliştirilmiş modelin başarısı ilan edilmez. GitHub Actions aday veri üretir; sonuçlar gözden geçirilene kadar eğitimde kullanılmaz. Orijinal kalibre GOES dosyası arşivlendi ve [Aşama 16](phase16-original-goes-audit.md) katalog karşılaştırması tamamlandı; mevcut eğitim adayındaki 1996–1999 ayları gözlem kapsamı ve bilimsel onay sağlanana kadar boş bırakılır. [Kritik araştırma kapıları](critical-research-gates.md) geçiş durumunu tanımlar.
