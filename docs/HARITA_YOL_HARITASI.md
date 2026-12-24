# Harita geliştirme yol haritası

V12: aktif harita kimliği ve istasyon özeti gerçek cihazda doğrulandı.
V13-A/B/C: biçim analizi, salt okunur görsel ve gruplandırılmış harita/menü arayüzü.

| Aşama | Durum |
|---|---|
| Aktif mapId ve istasyon konumu | V12 tamamlandı; kullanıcı fiziksel dönüşü doğruladı |
| Base64 + ham LZ4, width × height raster | V13-B tamamlandı; sentetik test ve gerçek harita görüntüsü |
| Milimetre → piksel dönüşümü, istasyon işareti | V13-B uygulanmış; farklı haritalarda karşılaştırma yapılmalı |
| HA Image ve özel harita kartı | V13-B mevcut; 0.14.0'da vektör çizim. Robot hareket ederken otomatik, diğer zamanlarda elle yenilenir |
| Gruplu menü ve harita simgesi | V13-C mevcut, çevrimdışı mantık testleri; canlı HA tarayıcı testi bekliyor |
| Kullanıcının verdiği oda adları | 0.14.0'da eklendi; canlı HA testi bekliyor |
| TCL oda adları, gerçek servis ID ve poligon eşlemesi | Sonraki çalışma; önce gerçek cihazda `area_records` analizi gerekli |
| Canlı robot konumu ve hareket izi | 0.14.0'da eklendi; `posArray` biçimi ve veri tazeliği gerçek cihazda doğrulanmalı |
| Harita üzerinde oda seçimi / hedefli temizlik | Önce ID'leri ve koordinatları doğrula |
| Yasak bölgeler, harita yönetimi | Araştırma; yazma komutları ayrı doğrulama gerektirir |

Şu anki harita salt okunurdur. Robotun navigasyon ve engel algılama algoritması değişmez; HA en kısa yolu hesaplamaz. Evin gerçek haritasını, konumunu, seri numarasını veya ham ağ verisini halka açık repoya koymayın. Testler için sentetik küçük geometriler kullanılmalıdır.
