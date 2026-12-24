# 0.14.0 — ne değişti, neden değişti

![Robot örnek haritada rotasını izliyor](gorseller/rota.svg)

> Bu sayfadaki bütün görseller **uydurma bir örnek harita ve örnek değerlerle** üretildi; gerçek bir evin planı değildir. Kart görselleri entegrasyonun kendi kartından alındı, animasyon aynı çizimlerden üretildi.
>
> **Durum:** Çevrimdışı testlerden ve tarayıcı denemesinden geçti. Canlı Home Assistant'ta ve gerçek robotta henüz denenmedi. Robotun rota verisinin (`posArray`) biçimi bir varsayımdır; uymazsa rota çizilmez.

## Bir bakışta

| Yenilik | Neden gerekliydi? |
|---|---|
| Vektör harita | PNG büyütülünce piksel piksel görünüyordu. |
| Robotun rotası ve **Rotayı oynat** | Robotun nerede olduğu ve nereyi temizlediği görünmüyordu. |
| Oda adları | Haritada yalnızca numara ve renk vardı. |
| Robot, istasyon, fırça ve filtre çizimleri | Durum, pil ve parça ömrü tek bakışta okunmuyordu. |
| Komutları bekletmeyen okuma | Rota izlenirken veya harita yenilenirken "Başlat" ve "İstasyona dön" beklememeli. |

## 1. Harita artık her boyutta net

![0.13.0 PNG haritası ile 0.14.0 vektör haritasının karşılaştırması](gorseller/karsilastirma.png)

*Her iki görüntü de aynı ölçekte yakınlaştırılmıştır.*

Robotun gönderdiği piksel haritadaki bölgelerin sınırları izlenip SVG çizgilerine çevriliyor. Boş kenarlar kırpılıyor, ince çapraz duvarlar kopmadan çiziliyor.

Robotun ölçüm hassasiyeti değişmedi (genellikle 5 cm/piksel). Net olan çizimdir; harita yeni ayrıntı kazanmaz. PNG görüntüsü Image varlığında ve yedek olarak duruyor.

## 2. Rota ve canlı konum

<img src="gorseller/kart.png" width="420" alt="Temizlik sırasında harita kartı: rota, robot, pil ve parça ömrü">

```mermaid
sequenceDiagram
  participant R as Robot
  participant T as TCL bulutu
  participant H as Entegrasyon
  participant K as Harita kartı
  R->>T: Harita ve rota
  loop Robot hareket ederken, yaklaşık 10 sn'de bir
    H->>T: Haritayı oku (salt okunur)
    T-->>H: Harita ve posArray
    H-->>K: Yalnızca yeni noktalar ve değişen plan
    K->>K: Robotu yeni noktaya doğru ilerlet
  end
  H->>T: Robot durunca son okuma
  H-->>K: Rota tamam, "Rotayı oynat" açılır
```

- **Neden 10 saniye?** Rota akıcı görünsün, TCL'ye gereksiz istek gitmesin diye. Art arda altı yanıt değişmezse aralık 60 saniyeye, hatada en çok 300 saniyeye çıkar. Robot durunca veya çevrimdışı olunca son bir okumadan (en çok üç deneme) sonra sorgu biter.
- **Neden WebSocket?** Harita ve rota her okumada Home Assistant geçmişine yazılmasın diye. Veri yalnızca bellekte tutulur ve varlığı okuma izni olanlara gider.
- Entegrasyon rotayı yalnızca gösterir. Robotun yolunu robot belirler.

## 3. Oda adları

<img src="gorseller/adlar.png" width="420" alt="Oda adlarını düzenleme formu ve onay bekleyen eski ad">

**Oda adlarını düzenle** ile her odaya ad verilir. Adlar yalnızca Home Assistant'ta saklanır; TCL'ye veya robota gönderilmez.

Ad, odanın yaklaşık yeri ve alanıyla birlikte saklanır. **Nedeni:** Robot odaları yeniden numaralandırırsa "Salon" adı mutfakta görünmemeli. Oda uyuşmazsa eski ad gösterilmez, görseldeki 4 numaralı oda gibi onaya sunulur.

Adlar henüz temizlik hedefi değildir: haritadaki numaraların temizlik komutundaki numaralarla aynı olduğu doğrulanmadı.

## 4. Değişen dosyalar ve sebepleri

### Entegrasyon (`custom_components/tcl_sweeva/`)

| Dosya | Ne değişti? | Neden? |
|---|---|---|
| `map_scene.py` **yeni** | Piksel haritayı SVG yollarına çevirir, rotayı okur ve birleştirir | Net çizim ve rota |
| `room_names.py` **yeni** | Oda adlarını doğrular, odanın yeri ve alanıyla eşleştirir | Ad yanlış odada görünmesin |
| `websocket.py` **yeni** | `tcl_sweeva/map/subscribe` aboneliği; yalnızca yenilikleri gönderir | Geçmiş kaydı şişmesin, veri az olsun |
| `coordinator.py` | Hareket sırasında rota takibi, oda adı deposu, okuma ve komut kilitlerinin ayrılması, oturum reddinde bekleme | Komutlar beklemesin, sorgu gereksiz sürmesin |
| `map_image.py` | Her oda için alan, merkez ve etiket noktası hesaplar | Etiket ve ad eşleştirme |
| `map_probe.py` | Teşhise `area_records`, `path_record`, `raster_room_ids` eklendi; ad ve konum göstermez | Gerçek cihazdaki veri biçimini güvenle öğrenmek |
| `vacuum.py` | `carvis_room_names` komutu, sarf malzemesi yüzdeleri, harita özetinin geçmişe yazılmaması | Oda adları ve gizlilik |
| `__init__.py` | WebSocket kaydı; entegrasyon silinince oda adlarını siler | Artık veri kalmasın |
| `manifest.json` | Sürüm 0.14.0, `websocket_api` bağımlılığı | Yeni abonelik |
| `frontend_assets.py`, `frontend/carvis-loader.js` | Sürüm numarası | Tarayıcı eski kartı önbellekten açmasın |
| `frontend/carvis-test-card.js` ve aynası `www/carvis-test-card.js` | Vektör harita, rota animasyonu, oda adı formu, çizimler | Görünen yeniliklerin tamamı |

### Testler, belgeler ve paket

| Dosya | Ne değişti? | Neden? |
|---|---|---|
| `tests/test_map_scene.py`, `tests/test_room_names.py` **yeni** | Çizim, rota, takip, abonelik ve oda adı testleri | Yeni kodun korunması |
| `tests/test_map_frontend.js`, `tests/test_map_image.py`, `tests/test_frontend_assets.py`, `tests/check_release.py` | Kart animasyonu, eşzamanlı yenileme, sürüm ve dosya denetimi | Hataların yayından önce yakalanması |
| `README.md`, `README.en.md`, `KURULUM.md`, `CHANGELOG.md`, `docs/` | 0.14.0 anlatımı, görseller, gizlilik ve protokol notları | Belgeler koda uysun |
| `downloads/TCL_Sweeva_6500_0.14.0_Tam_Paket.zip` **yeni** | Elle kurulum paketi | HACS kullanmayanlar için |

## 5. İlk denemede kontrol edin

1. Kurmadan önce Home Assistant yedeği alın.
2. **Haritayı yenile** haritayı getiriyor mu?
3. Temizlik sırasında robot haritada ilerliyor ve yolu çiziliyor mu?
4. Temizlik bitince **Rotayı oynat** açılıyor mu?

Rota çizilmezse temizlik sürerken **Harita biçimi analizi**ni çalıştırın; `path_record` satırı veri biçimini konum göstermeden bildirir. Analiz sürerken verilen "Başlat" ve "İstasyona dön" komutları kısa süre bekleyebilir.

## Bilinen sınırlar

- Merkezleri birbirine 1 metreden yakın, benzer büyüklükte iki küçük oda numara değiştirirse adları karışabilir.
- TCL parolayı reddederse rota okuması bir saat durur.
- Yanıtın 5 saniyeden uzun sürdüğü bağlantıda, entegrasyon yeniden yüklenince kart yenilenmeyebilir.

[Kurulum](../KURULUM.md) · [Değişiklik günlüğü](../CHANGELOG.md) · [Protokol](PROTOKOL.md) · [Testler ve gizlilik](TEST_VE_GIZLILIK.md)
