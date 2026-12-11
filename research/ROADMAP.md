# Güneş aktivitesi araştırma ve geliştirme yol haritası

Geliştirme kopyası: Abdullah Kılıç. Orijinal çalışma: [Tunahan İnci](https://github.com/tunahandv/gunes-tezi). Ana tez sonuçları yeni deneyler gözden geçirilmeden değiştirilmez.

| Aşama | Durum | Tamamlanma ölçütü |
|---|---|---|
| 0. Bilimsel ve teknik denetim | İlk kaynak kodu incelemesi tamamlandı | Ana site/defter/JSON karşılaştırması; tarayıcı görsel QA ayrı açık |
| 1. Veri altyapısı | Devam ediyor | 1996–2025 SILSO/OMNI2 kaynakları, SHA-256 manifesti, eksik ölçüm denetimi, kalibre GOES verisinin sağlanması ve aylık karşılaştırma |
| 2. Deney protokolü | v1.0 önerisi hazır; yazar incelemesi ve uygulama testi açık | Hedef/ufuk/başlangıç/dönem, referans, metrik ve sızıntı kontrolleri sabitlenir |
| 3. Patlama tahmini | Pilot 17 doğrulandı, yeni protokol bekleniyor | Doğrulamada karşılaştırma, sapma/evre analizi, kalibre veriyle tekrar üretim |
| 4. Fırtına tahmini | Bekliyor | Uzun vadeli sayım ve ayrı kısa vadeli olay olasılığı; referans karşılaştırması |
| 5. Belirsizlik | Bekliyor | Ufuk/evre bazlı kapsama, aralık genişliği, interval score |
| 6. Risk modeli | Bekliyor | Hindcast, Brier skill, kalibrasyon, iç içe olay tutarlılığı |
| 7. Kısa vadeli uzay havası | Bekliyor | Yayın zamanı bilinen veriler, bağımsız geçmiş test ve resmi referans |
| 8. Açıklanabilirlik | Bekliyor | Ablation, fiziksel değişkenlerin etkisi, yorum sınırları |
| 9. Web ve veri gezgini | Bekliyor | Kaynak/zaman/ufuk bilgisi, responsive ve erişilebilirlik testleri, canlı veri güncellik uyarısı |
| 10. Akademik dokümantasyon | Bekliyor | Yöntem, kaynakça, deney kimlikleri, kod/veri sürümleri, sınırlılıklar |

## Denetimde saptanan başlangıç problemleri
- 11C: 12 aylık M+X toplamı 100 − WAPE ~%48 (referans ~%45): yaklaşık 3 puan daha iyi; Dst≤−100 günü ~%31 (referans ~%40): referanstan yaklaşık 9 puan daha kötü. Bunlar WAPE değil, 100 − WAPE değerleridir; aynı başlangıçlarda tekrar doğrulanmalıdır.
- 17 pilotu: Ridge %57,83, aynı JSON üzerinde persistence %44,79; 62 örtüşen tahmin başlangıcı. 11C ile tam veri eşleştirilmedi.
- 11B/11C: %80 nominal tahmin bandının 24 aylık kapsaması sırasıyla %50 ve %11.
- 2027 M+X: iki ayrı model 121 (11B nokta beklentisi) ve 162 (12 Monte Carlo medyanı); 2028 dönemleri de eşit değil.
- Monte Carlo sınıfları iç içe olmasına rağmen ayrı çekiliyor; nadir olaylar için hindcast ve kalibrasyon gerekli.
- Yöntem ve README'de bazı eski durum açıklamaları bulunuyor. S2 anlamlılık sonuçları ve S3 güç yasası analizi daha açık sunulmalı.
- Ana HTML gömülü JSON kullanıyor; laboratuvar ayrı JSON okuyor. Veri hazırlama çıktıları otomatik olarak ana bilimsel sonuçlara yazılmaz.

## Aşama 1 geçiş kapısı
[Veri envanteri ve hazırlama](data/README.md) tamamlanmadan geliştirilmiş modelin başarısı ilan edilmez. GitHub Actions aday veri üretir; sonuçlar gözden geçirilene kadar eğitimde kullanılmaz. Kalibre GOES dosyası eksikse 1996–1999 patlamaları boş bırakılır.

## 2026-12-11 düzeltme kaydı
- Arşiv envanterindeki 37 ZIP'in tamamı özel Drive arşivinde ad/kimlik ve toplam boyut bakımından eşleşti (679757936 bayt); McIntosh ZIP 6 parçadır. SHA-256 karşılaştırması ve parçaların birleştirilerek doğrulanması henüz tamamlanmadı. Özel dosya bağlantıları burada yayımlanmaz.
- Orijinal flare_final_1996.parquet, flare_final.parquet, kalibrasyon CSV'si ve indirme kaydı özel arşivde bulundu. Kullanım izni, içerik denetimi ve 312 aylık örtüşme doğrulaması açık; 48 eksik ay değiştirilmedi.
- OMNI v2 çıkarıcı mevcut; iş akışı artık v2'ye yönlendirilmiştir. Yeni çalıştırma doğrulaması beklenir.
- Kutup alanı otomatik iş akışı mevcut main ağacında yok; veri sıfırla doldurulmaz.
- requirements-lab.txt doğrudan bağımlılıkları zaten sabitliyor; yeni CI veri testlerini çalıştırır. CI sonucu ve tam geçişli bağımlılık kilidi henüz açık.
