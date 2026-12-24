# Testler, yayın sınırları ve gizlilik

## Yerel çevrimdışı kontroller

Depo kök dizininde:

```bash
python tests/test_carvis_offline.py
python tests/test_map_probe.py
python tests/test_map_image.py
python tests/test_map_scene.py
python tests/test_room_names.py
python tests/test_frontend_assets.py
python -m compileall -q custom_components
node --check www/carvis-test-card.js
node --check custom_components/tcl_sweeva/frontend/carvis-loader.js
node tests/test_map_frontend.js
node tests/test_frontend.js
python tests/check_release.py
```

Python çevrimdışı test gerçek fonksiyonları AST aracılığıyla ayırarak sahte cloud, coordinator ve AWS publish çağrılarıyla çalıştırır. Home Assistant, gerçek hesap, ağ veya robot gerektirmez. Bunlar tam HA runtime testi değildir. JS simülasyonu temel varlık seçimini, gruplu menüyü, tek açık bölüm ve harita gösterme mantığını doğrular; gerçek HA shadow DOM uyumluluğunu kanıtlamaz. `test_map_frontend.js` kartın aboneliğini, parça parça gelen rotayı, robotun ilerlemesini ve rota oynatmayı da sınar.

Test kapsamı: V11 temizlik, duraklat/devam/stop/şarj servisleri, doğru topic, paket alanları, QoS, aktif harita API yolu, mapId vs mapID, X/Y özeti, yanlış harita ve eksik hedef reddi, API 401/403 davranışı, eski sürüme fallback, manuel karşılaştırma, sorgu sürerken stop ile iptal, temel locate ve ham test parametreleri.

Gerçek cihazda V12 aktif harita sorgusu ve normal şarj dönüşü geliştirici tarafından doğrulanmıştır. V13-B gerçek haritasının görüntülendiği de kullanıcı tarafından doğrulanmıştır. V13 çevrimdışı testleri ayrıca Base64/LZ4, PNG, koordinat dönüşümü, image URL kontrolü, frontend statik kayıt ve menü mantığını kapsar. Tam GitHub paketinin canlı HA kurulumu, HACS, V13-C menüsü, her hedef modu ve farklı firmware sürümleri ayrı ayrı doğrulanmalıdır.

## Fiziksel test matrisi

1. Kurulum: mevcut giriş kaydıyla HA açılır, cihaz çevrimiçi ve pil değeri görünür.
2. Salt okuma: Carvis haritayı sorgular; robot hareket etmez, gerçek mapId çıkar.
3. Başlat: tüm ev seçilince tek basışla temizlik başlar.
4. Pause/Devam: hareket durur ve kaldığı görev sürer.
5. Stop: görev sonlanır; sonraki Başlat yeni görev başlatır.
6. Dönüş: başka odadan standart dönüş tuşuna bas; aktif mapId kullanıldığı ve robotun istasyona vardığı gözlemlenir.
7. Fan: her seviye robotla eşleşir. Robotu bul ve ışık ayrı test edilir.
8. Oda/bölge/nokta: sadece doğrulanmış hedefler, gözetimli ortam.
9. Harita okuması reddi: hata görünür, normal polling çalışmayı sürdürür.
10. Yeni robot adı/çok cihaz: Carvis paneli yalnızca açık 6500 cihazını hedefler.

Gönderimin fiziksel etkisini gözlemleyin. Hareket beklenmedikse robotu durdurun, yanlış harita veya hedefle seri deneme yapmayın.

## Verilerin korunması

- TCL Home e-posta/parolası HA yapılandırma girişinde saklanır. GitHub'a veya dashboard JavaScript'ine koymayın.
- Oturum anahtarları, geçici AWS anahtarları ve varsa imzalı MQTT URL'lerini paylaşmayın. Debug loglarında ham shadow/cihaz kimliği yayıncı pakette kaldırıldı.
- Oda adları, odanın yaklaşık merkezi ve alanıyla birlikte HA'nın `.storage` klasöründe saklanır; böylece ad, numarası değişen odada gösterilmez. Adlar, etiket konumları ve oda merkezleri vacuum varlığının özelliklerinde görünür, HA geçmiş kaydına yazılmaz.
- HA state ve history içinde cihaz adı, temizlik sayaçları, istasyonun ham koordinatları ve harita kimliği bulunabilir.
- Debug paneli isteğe bağlı olarak `/config/carvis_shadow_trace.jsonl`, `/config/carvis_mqtt_trace.jsonl` ve `/config/carvis_discovery.json` dosyalarını oluşturabilir. Bunlar cihaz/ev bilgileri içerebilir. GitHub'a veya halka açık `www` dizinine koymayın.
- Bir teşhis dosyası göndermeniz gerekiyorsa cihaz kimliği, hesap, mapId, koordinat, token, seri numarası, zaman bilgileri ve kişisel konumları anonimleştirin. Geliştiriciye sadece gerekli hatanın kısa sansürlü kısmını gönderin.
- Paket içinde gerçek TCL APK, decompile çıktısı, TCL uygulama animasyonları, ev haritası ve kişisel ekran görüntüleri yoktur. MIT lisanslı temel entegrasyonun LICENSE ve NOTICE dosyaları korunur.

## Bilinen sınırlar

Bağlantı kesilirse bulut kontrolü çalışmaz. AWS izinleri firmware/bölgeye göre farklılık gösterebilir. `cloudType=1` EMQ kontrolü uygulanmadı. Aktif harita bulunamazsa önceki V11 uyumluluk fallback'i 1 olabilir; bu başka cihazlar için doğru kabul edilemez. Rota robotun bildirdiği noktalardan çizilir; biçimi ve temizlikte ne sıklıkla yenilendiği gerçek cihazda doğrulanmadı. Haritadan hedef seçimi yoktur. PNG, vektör harita ve rota yalnızca bellekte tutulur; PNG HA Image proxy ile, geometri ve rota yetki denetimli WebSocket aboneliğiyle sunulur. Oda adları ve etiket konumlarını içeren harita özeti (`carvis_map_visual`) HA geçmiş kaydına yazılmaz; harita kimliği, sınırları ve istasyon koordinatını içeren `carvis_map` ile biçim analizi (`carvis_map_probe`) yazılabilir.
