# Sonraki hedef: Home Assistant içinde canlı harita

V12'nin başarıyla tamamlanan kısmı aktif harita kimliği ve şarj istasyonu özetini okumaktır. Aşağıdaki maddeler henüz gerçekleştirilmiş özellikler değil, V13 ve sonraki sürümler için araştırma planıdır.

| Aşama | Çıktı | Doğrulama |
|---|---|---|
| 1. Harita yanıtı | Kişisel bilgi çıkarılmış küçük test fixture'ı, format alanları | Mevcut harita kimliği ve veri uzunluğu eşleşmeli |
| 2. Harita kod çözme | Base64/LZ4 kullanan akış varsa kesin sırayı ve veri yapısını tespit et; piksel haritası üret | Boyutlar, maksimum çıktı sınırı ve hatalı girdiler doğrulanmalı |
| 3. Koordinat sistemi | x_min, y_min, resolution, chargeHandlePos ve chargeHandlePhi ilişkisi | Resmi mobil uygulamadaki istasyon konumuyla karşılaştır |
| 4. Oda ve alan verisi | Doğru ID, poligon, ad ve renk eşlemesi | Gerçek haritaya ait alanlar ayrı ayrı doğrulanmalı |
| 5. Canlı robot / rota | Konum ve path verisinin kaynağı; update zamanı | Tazelik ve geçersiz/eski konum gösterimi |
| 6. HA harita kartı | SVG veya canvas tabanlı özgün harita, zoom, istasyon, robot, oda ve yol izi | Mobil/masaüstü, çok cihaz, harita değişiklikleri |
| 7. Etkileşim | Görsel oda seçimi ve noktaya/alan hedefi; gerçek ID/koordinat ile mevcut V12 servislerini kullan | Kullanıcı onaylı fiziksel test, yanlış harita ID engeli |

## Tasarım kararları
- Gerçek uygulama görselleri veya animasyonları kopyalanmamalı; özgün harita kartı hazırlanmalı.
- Robotun rotası HA tarafından hesaplanmamalı; navigasyon cihazın görevi. Harita kartı gözlem ve doğru hedef seçimi için kullanılacak.
- Harita görüntüsü yalnızca yetkili HA kullanıcısına sunulmalı; ev planı herkese açık `www` dizinine kaydedilmemeli.
- Ham Base64/LZ4 verisi ve sık değişen rota bilgisi recorder'da sürekli tutulmamalı. Boyut sınırları, parse doğrulama ve cache stratejisi eklenmeli.
- API sorgusu kontrol komutlarını gereksiz geciktirmemeli; harita değişince cache geçersiz sayılmalı.
- `mapId` ve `mapID` farklı alanlardır. Koordinat yönü/ölçeği kanıtlanana kadar X/Y ham değer kabul edilmelidir.
- Görsel haritadan tetiklenen hareket her zaman doğrulanmış aktif mapId ile gönderilmeli.

## V12 kabul kriteri

Canlı harita çalışması öncesi çalışan V12 sürümü yedeklenmeli, yeni dal oluşturulmalı ve istasyona dönüş, duraklatma, temizliği başlatma kontrolleri regression test olarak korunmalıdır.
