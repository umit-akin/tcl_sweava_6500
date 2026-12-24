# Değişiklikler

## 0.14.0 — Vektör harita, rota ve oda adları (24 Aralık 2026, canlı deneme bekliyor)

Görseller ve dosya dosya sebepler: [docs/SURUM_0.14.0.md](docs/SURUM_0.14.0.md)

- Harita vektör olarak çizilir, her boyutta net görünür ve boş kenarlar kırpılır. Robotun ölçüm çözünürlüğü (genellikle 5 cm/piksel) değişmez. Image varlığı PNG olarak kalır.
- Rota: harita yanıtındaki `posArray` okunur. Robot temizlerken veya dönerken harita yaklaşık 10 saniyede bir okunur, hatada aralık 300 saniyeye kadar uzar; robot durunca veya çevrimdışı kalınca son bir okuma yapılır (en çok üç deneme) ve sorgu biter. Yanıt değişmiyorsa aralık 60 saniyeye çıkar. Okuma, başlat ve istasyona dön komutlarını bekletmez. **Rotayı oynat** son rotayı canlandırır.
- Rota yalnızca noktaların en az %90'ı harita sınırları içindeyse çizilir. Tanınmayan biçimde çizilmez, kart bunu yazar.
- Özgün robot, istasyon, ana fırça, yan fırça ve filtre çizimleri; robot durumu, pil ve sarf malzemesi yüzdeleri.
- Harita geometrisi ve rota `tcl_sweeva/map/subscribe` WebSocket aboneliğiyle gönderilir; varlık durumuna ve geçmişe yazılmaz, yalnızca bellekte tutulur. Varlık okuma izni gerekir. Güncellemelerde yalnızca değişen plan ve yeni rota noktaları gönderilir.
- Harita biçimi analizi `path_record` ile rota biçimini gösterir, konum göstermez.
- `posArray` biçimi ve temizlik sırasında ne sıklıkla güncellendiği gerçek cihazda henüz doğrulanmadı.

- Harita kartında **Oda adlarını düzenle**: haritadaki her oda numarasına ad verilir; ad haritanın üzerinde ve renk listesinde görünür. Adsız odalarda numara gösterilir.
- Ad, odanın yaklaşık konumu ve alanıyla saklanır. Robot odaları yeniden numaralandırır, böler veya birleştirirse eski ad haritada gösterilmez, onaya sunulur.
- Adlar harita kimliğine göre HA'nın kendi deposunda saklanır, TCL'ye veya robota gönderilmez. Entegrasyon kaydı silinince silinir.
- `carvis_room_names` komutu: ekrandaki haritayı ve oda numaralarını doğrular; aynı adı iki odaya vermez.
- Harita biçimi analizi artık `area` ve `autoAreaValue` kayıtlarının alan adlarını, türlerini, `id` değerlerini ve haritadaki oda numaralarını gösterir. Oda adı metni ve koordinat göstermez.
- **Haritayı yenile**, arka plandaki okuma sürerken artık yok sayılmaz, sırasını bekler.
- TCL oturumu reddettiğinde uygulanan 300 saniyelik bekleme, `retry_after` desteği olmayan HA 2025.12 öncesi sürümlerde de çalışır.
- Harita özeti (oda adları ve etiket konumları) HA geçmiş kaydından çıkarıldı.
- Çevrimdışı testlerden ve sentetik haritayla tarayıcı denemesinden geçti; canlı HA ve gerçek robot haritasında doğrulanmalıdır. Adlar henüz temizlik hedefi olarak kullanılmaz.

## 0.13.0 — Carvis V13 (24 Aralık 2026)

- V13-A: Salt okunur harita biçimi analizi; Base64/LZ4 adayları, boyut ve byte istatistikleri.
- V13-B: Doğrulanmış Base64 ve ham LZ4 blok çözümü, uzunluk/ölçü kontrolleri, Y ekseni dönüşümü, bağımsız renk paleti ve istasyon konum işareti. Gerçek haritanın göründüğü geliştirici tarafından doğrulandı.
- PNG görüntüsü HA Image varlığı üzerinden, bellekte ve elle yenilemeyle sunulur; ham harita state veya /www dosyasına yazılmaz.
- V13-C: Harita simgesi harita bölümünü açar/kapatır; sağ dişli gruplu açılır menü sunar, seçilen bölüm dışında diğerleri gizlenir. Robotu bul işlevi Kullanım grubuna taşındı; standart hareket kontrolleri korunur.
- Tek klasör paketlemesi: frontend modülleri entegrasyon içine alındı, otomatik statik URL/JS kaydı, eski www kaynakları kaldırılmalı.
- Manifest ve setup adı TCL Sweeva 6500, domain değişmedi; image adı TR/EN/PL. HACS ve My HA setup bağlantıları, Türkçe/İngilizce README, manuel paket ve güncelleme açıklamaları.
- Yeni menü ve otomatik kayıt çevrimdışı test edildi; canlı HA kurulum ve tarayıcı doğrulaması hâlâ gereklidir. Canlı robot konumu/yol izi veya haritadan hedef seçimi yoktur.

## 0.12.0 — Carvis V12 (23 Aralık 2026)

### V12 — Aktif harita ve dönüş
- TCL mevcut harita API'si: `GET /v3/thing/current-map/get?device_id=...`.
- `mapId` ve ayrı `mapID` alanlarını ayırt etme; görünür harita için APK'nın en az 16 karakter veri koşulunu uygulama.
- Yeni Başlat ve İstasyona dön öncesinde aktif harita sorgusu; mevcut çalışan servis paketi korunarak dinamik mapId.
- Salt okunur `carvis_map_read` komutu; istasyon X/Y, yön, çözünürlük, boyut, kayıt sayıları, son sorgu ve komut kaynağı.
- GET reddi/eksik harita halinde önceki sürüme uyumlu geri dönüş; isteğe bağlı okumanın başarısız olması normal durum sorgusunu durdurmaz.
- Aktif haritayla çelişen manuel temizlik kimliğini reddetme.
- Harita okuması devam ederken daha yeni bir durdurma/duraklatma/dönüş komutu gelirse bekleyen hareketin tekrar kontrol edilmesi.
- Geliştiricinin gerçek Sweeva 6500'ünde farklı aktif harita kimliği başarıyla bulundu ve dönüşün doğru çalıştığı bildirildi.

### V11 — Temizlik modu ve temel kontroller
- Yeni görev `houseClean`, `regionClean`, `pointClean` servisleriyle başlatılır.
- Tüm ev, oda, bölge, nokta planı seçimi panelde ve HA select varlığında.
- Duraklat/devam/sonlandır için `cleanSwitch` değerleri 0/1/2. Noktasal devamda nokta servisinin yeniden çağrılması.
- Dönüşte duraklatma `chargeSwitch=0`; cihazın açık currentStatus değerleri stale pauseSwitch'e göre öncelikli.
- Dört emiş seviyesi, son temizlik modu eşlemeleri ve ek shadow alanları.
- Gerçek robotta genel kontrol davranışının çalıştığı bildirildi; her hedef türü için ayrı fiziksel test sonucu kayıtlı değildir.

### V10 — Varsayılan şarj düğmesi
- V9'da çalışan dönüş paketini HA `vacuum.return_to_base` eylemine bağlama.
- Normal istasyon simgesinin test paneline ihtiyaç duymadan çalışması.

### V9 — APK AWS servis testi
- `chargeSwitch=1` servis çağrısı, mapId alanı, Android mesaj kimliği ve AWS servis topic'i.
- İlk manuel harita ID testiyle robotun istasyona dönüşü fiziksel olarak görüldü; bu aşamada harita kimliği sabit 1 olarak kullanıldı.

### Önceki teşhis çalışmaları
- Shadow alanları, `reported` ve `desired` ayrımı, 120 saniyelik değişim kaydı.
- AWS MQTT salt okunur probe ve TCL uç nokta envanteri.
- Uygulama servis/mode sabitleri ile mesaj kimliği biçiminin karşılaştırılması.
- Test panelinin standart vacuum ayrıntılarındaki dişli düğmesine bağlanması.

### GitHub tam paket düzenlemesi
- 0.12.0 manifesti, kurulum başlangıç dosyası, lisans/NOTICE, HACS metadata ve upstream MIT lisanslı entegrasyon kaynakları birleştirildi; V11/V12 güncel modülleri üstlerine uygulandı.
- Üç dil çevirisi yeni mode/fan seçenekleriyle eşlendi; Türkçe eklendi.
- JS'nin geliştiriciye özel sabit entity ID'si kaldırıldı. Açık V12 cihazından belirlenir; otomatik algılama olmazsa manuel kart kullanılır.
- Normal HA "Robotu bul" metodu mevcut Locate düğmesinin `findRobot=1` yoluna bağlandı; fiziksel test yeniden gereklidir.
- Raw shadow ve cihaz ID debug mesajları kaldırıldı; geliştirici test komutunun backend parametreleri mevcut JS sayısal allowlist'i ile sınırlandı. Ham teşhis kayıtları isteğe bağlı olarak hâlâ yerel dosyada oluşturulabilir.
- Kaynak pakete üretici APK kodu, APK animasyonları, gerçek cihaz ID, harita örneği veya oturum verisi konulmadı.
- Kurulum, protokol, test ve harita gelecek planı için belgeler eklendi.
- Tam arşiv derleme, sözdizimi, metadata ve çevrimdışı sahte servis testlerinden geçirildi. Paketleme sonrası canlı HA kurulumu ve yeni genel JS algılayıcısı gerçek tarayıcıda yeniden test edilmelidir.
