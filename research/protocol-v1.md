# Ortak tahmin protokolü — v0.1 taslak

Bu protokol **öneridir**, yeni modeller değerlendirilmeden önce sabitlenmelidir.

- Ay sonu tahmin başlangıcı; hedef sonraki 1, 3, 6, 12 ayın M+X sayısı veya Dst≤−100 nT gün sayısı. Son 12 ay toplamının tekrarı 12 aylık referans, diğer ufuklarda son H ay toplamı. Ayrıca geçmiş eğitim dönemi klimatolojisi ve uygun döngü-faz referansı.
- Dönem sınırları: eğitim hedefi son ayı ≤ 2008-11; doğrulama başlangıçları 2008-11 sonrası, hedef sonu ≤ 2019-11; son eğitim hedefleri ≤ 2019-11; tarihsel değerlendirme başlangıçları 2019-11 sonrası, hedef sonu ≤ 2025-12. Sınır aylarının kullanımı 17 defterindeki dahil etme kurallarıyla aynı: başlangıç sınır ayı dahil, hedef başlangıçtan bir ay sonra. Hedeflerin sınırı aşmadığı kodla doğrulanır. Eksik hedef ayı içeren toplam değerlendirilmez.
- Özellikler yalnızca tahmin başlangıcı itibarıyla erişilebilir olmalıdır. Retrospektif kalibre/nihai veri, operasyonel tahminle eşdeğer değildir. Merkezlenmiş 13 aylık SN başlangıç anında kullanılamaz; 6 ay gecikme ve gerçek yayın gecikmesi dikkate alınmalıdır. OMNI2'nin Dünya yakınındaki Bz ölçümü gelecekteki aylar için girdi değildir.
- Sızıntı kontrolü: scaler, eksik değer doldurma, özellik seçimi ve hiperparametreler sadece eğitim/doğrulama verilerinde fit edilir. Kalibrasyon ve test ayrıdır. Tahmin ufku kadar taşan eğitim etiketleri dışarıda.
- Seçim: doğrulama MAE; test: MAE, RMSE, WAPE, 100−WAPE (sınıflandırma doğruluğu değil), MAE skill, ortalama işaretli hata, sıfır/hedef toplamı bilgisi. Tüm modeller aynı geçerli başlangıçlarda kıyaslanır. WAPE paydası sıfırsa tanımsız raporlanır.
- Belirsizlik: hedef %80 kapsama; kapsama ve ortalama aralık genişliği birlikte, interval score ve blok bootstrap. Örtüşen pencereler bağımsız kabul edilmez.
- Olay olasılığı: ayrı hedef ve ufuk, Brier score/skill, reliability diagram, PR-AUC, precision/recall ve örnek sayısı. Eşik yalnız doğrulamada seçilir.
- Döngü 25 önceki deneylerde görüldü: sonraki deneyler keşifsel tarihsel değerlendirmedir. Kör test veya yeni operasyonel performans iddiası için ileriye dönük sabit tahmin arşivi ve bağımsız veri gerekir.
- Her deney: veri hash, commit, özellikler, kod sürümü, seçilen model, kullanılan dönem/başlangıçlar, metrikler ve sınırlılıklar. Başarısız deneyler de kaydedilir.
