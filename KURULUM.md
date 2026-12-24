# TCL Sweeva 6500 0.14.0 — kurulum ve kullanım

## 1. Yedek ve hazırlık

Home Assistant yapılandırmasını ve eski entegrasyon klasörünü yedekleyin. HA 2025.1 veya sonrası hedeflenir. TCL Home hesabınızda robotun bağlı ve çevrimiçi olması gerekir.

V9–V13 sürümlerinden geçiyorsanız hesap kaydını, cihazları ve varlıkları kaldırmayın. Domain hâlâ `tcl_sweeva`. Eski Carvis JavaScript kaynaklarını önce kaldırın:
- Ayarlar → Panolar → Kaynaklar'da `/local/carvis-test-card.js` ve eski versiyon sorgu parametreli kayıtları silin.
- Varsa `configuration.yaml` içindeki yalnızca eski Carvis `frontend.extra_module_url` kaydını kaldırın. Diğer kaynaklara dokunmayın.
- Eski `/config/www/carvis-test-card.js` dosyası artık gerekmez; yedekte kalabilir ancak tarayıcıya yüklenmemelidir.

## 2. HACS ile kurulum (önerilen)

1. HACS zaten kuruluysa [TCL Sweeva 6500 — HACS](https://my.home-assistant.io/redirect/hacs_repository/?owner=umit-akin&repository=tcl_sweava_6500&category=integration) bağlantısını açın.
2. Alternatif: HACS → üç nokta → Özel depolar, URL `https://github.com/umit-akin/tcl_sweava_6500`, kategori **Integration**. Ekleyin ve indirin.
3. Home Assistant'ı yeniden başlatın. Yeni kurulumda [**Setup TCL Sweeva 6500**](https://my.home-assistant.io/redirect/config_flow_start/?domain=tcl_sweeva) bağlantısını kullanın.
4. HACS'ı kullanırken aynı domain'i kullanan upstream depodan paralel güncelleme yapmayın.

HACS kurulumu 0.14.0 sürümünde canlı cihaz üzerinde ayrıca doğrulanmamıştır. Sorun olursa aşağıdaki manuel paket kullanılabilir.

## 3. Manuel kurulum

[TCL_Sweeva_6500_0.14.0_Tam_Paket.zip](https://github.com/umit-akin/tcl_sweava_6500/raw/refs/heads/main/downloads/TCL_Sweeva_6500_0.14.0_Tam_Paket.zip) arşivini açıp tüm entegrasyon klasörünü HA'nın config dizinine kopyalayın.

```text
/config/
└── custom_components/
    └── tcl_sweeva/
        ├── __init__.py
        ├── manifest.json
        ├── api.py
        ├── coordinator.py
        ├── vacuum.py
        ├── image.py
        ├── map_data.py
        ├── map_probe.py
        ├── map_image.py
        ├── map_scene.py
        ├── room_names.py
        ├── websocket.py
        ├── frontend_assets.py
        ├── frontend/
        │   ├── carvis-loader.js
        │   └── carvis-test-card.js
        ├── translations/
        ├── brand/
        └── diğer bütün bileşen dosyaları
```

Yalnızca örnek dosyaları değil, klasörün tamamını kopyalayın. Ek `www` kopyası gerekmez; paketteki `www` dizini eski kurulumlar ve kaynak geliştirme için aynadır. `README`, `docs`, `tests`, lisans ve `hacs.json` dosyaları HA config köküne kopyalanmaz.

HA'yı yeniden başlatın. Yeni kurulum: Ayarlar → Cihazlar ve hizmetler → Entegrasyon ekle → **TCL Sweeva 6500**. TCL Home e-posta/parolanızı girin. Google/Apple ile kayıtlı hesap için normal TCL parolası oluşturmanız gerekebilir. Hesabınızı yalnızca HA formuna girin. Güncellemede mevcut giriş kaydı kullanılır.

## 4. Harita ve Carvis menüsü

Tarayıcıda sert yenileme yapın (Ctrl+F5 veya uygulamanın webview önbelleğini yenileyin). Vacuum varlığını açın.
- Konum/harita simgesi: altta harita açılır. **Haritayı yenile**, robotu hareket ettirmeden mevcut kat haritasını alır. Robot temizlerken harita ve rota kendiliğinden güncellenir.
- **Oda adlarını düzenle**: oda numaralarına ad verir. Oda düzeni değişirse eski ad onayınıza sunulur; doğruysa yeniden kaydedin.
- **Rotayı oynat**: temizlik bitince son rotayı canlandırır.
- Sağ dişli: gruplandırılmış menü. Öğe seçince yalnızca ilgili bölüm altta açılır. Kapatma düğmesi ile gizleyin.
- Robotu bul: Kullanım → Robotu bul. Harita düğmesi ses çalmaz.
- Temizlik modu: Kullanım → Temizlik modu. Normal Başlat seçilen planı kullanır.
- Harita ve istasyon: aktif harita özeti, biçim analizi, dönüş testi.
- Geliştirici araçları: komut, Shadow, MQTT, sunucu keşfi; normal kullanımda gerekmez.

Arayüz HA'nın kendi iç DOM yapısına bağlıdır. Görünmezse dashboard'da manuel kart ekleyin:

```yaml
type: custom:carvis-test-card
entity: vacuum.sweeva_ornek
```

Sadece harita için:

```yaml
type: custom:carvis-map-card
entity: vacuum.sweeva_ornek
```

Örnek ID'yi kendi HA vacuum varlığınızla değiştirin. Otomatik yükleme başarısızsa eski kaynakları kaldırıp Ayarlar → Panolar → Kaynaklar altında `/tcl_sweeva/static/carvis-test-card.js?v=0.14.0` adresini **JavaScript modülü** olarak ekleyin. Birden fazla farklı modül URL'siyle aynı paketi yüklemeyin. HA Image varlığı da doğrudan standart resim kartında kullanılabilir; görseli ilk kez almak için haritayı yenileyin.

## 5. Dönüş ve temizleme kontrolü

İlk testte robotun çevresini gözlemleyin. Harita ve istasyon → Aktif harita bilgisi → **Haritayı sorgula**. Aktif ID ve istasyon özeti görünür. Tüm ev modunu kaydedip Başlat'a basın; robot hareket ettiğinde normal **İstasyona dön** tuşuna basın. Komut kaynağı Aktif harita (TCL API) olmalıdır. Robot kendi rota hesabını yapar.

| Mod | Gereken |
|---|---|
| Tüm ev | Ek hedef yok |
| Oda | Gerçek oda ID listesi, 1 veya 2 tur |
| Bölge | Gerçek tanımlı bölge ID listesi, 1 veya 2 tur |
| Noktasal | Gerçek aktif harita ham X/Y, bilinen emiş |

Modu kaydetmek hareket başlatmaz. Plan seçildikten sonra normal Başlat veya panelde Temizliği başlat kullanılabilir. Harita ID alanını otomatik bırakın. Gerçek haritayla çelişen elle girilen ID reddedilir; aktif ID yoksa eski uyumluluk fallback'i doğru olmayabilir. Oda renkleri/raster ID'leri, temizleme servis hedefiyle doğrulama yapılmadan eş kabul edilmemelidir. Oda/bölge ID'lerini ve ham nokta koordinatlarını tahmin etmeyin. Yeni HA oturumunda plan tüm ev varsayımına döner.

## 6. Otomasyon örnekleri

Örnek varlığı kendi cihazınıza uyarlayın.

```yaml
action: vacuum.return_to_base
target:
  entity_id: vacuum.sweeva_ornek
```

Tüm ev planını seçip başlatma:

```yaml
- action: vacuum.send_command
  target:
    entity_id: vacuum.sweeva_ornek
  data:
    command: carvis_clean_config
    params:
      mode: auto
- action: vacuum.start
  target:
    entity_id: vacuum.sweeva_ornek
```

Salt okunur harita görseli:

```yaml
action: vacuum.send_command
target:
  entity_id: vacuum.sweeva_ornek
data:
  command: carvis_map_render
```

`carvis_map_read` sadece özet, `carvis_map_probe` biçim istatistiği okur. Hedefleri doğrulanmamış hareket otomasyonları oluşturmayın.

## 7. Sorun giderme

| Belirti | Yapılacak |
|---|---|
| Entegrasyon görünmüyor | Doğru klasör, manifest ve yeniden başlatma kontrolü |
| Eski menü / iki menü | Eski /local kaynaklarını kaldırın, tarayıcıyı yenileyin |
| Yeni simgeler yok | Manuel kartı, statik kaynak fallback'ini ve HA logunu kontrol edin |
| Görsel alınamadı | Haritayı yenile, Image varlığı, hesabın ve robotun çevrimiçi oluşu |
| 401/403 | Oturum/endpoint erişimi; sık tekrar yerine hesabı kontrol edin |
| Dönüş dolambaçlı | Aktif ID ve son komut kaynağı, aynı koşullarda TCL Home karşılaştırması |
| V11 fallback 1 | Aktif harita okumasını düzeltin, ID tahmini yapmayın |
| cloudType=1 | EMQ servis dönüşümü uygulanmadı |
| Oda/nokta başlamıyor | Gerçek hedef, geçerli harita, fanMode ve plan kontrolü |

Hata raporlarında hesap, cihaz kimliği, harita/koordinat, oturum anahtarları ve ham logları sansürleyin. Geri dönmek için HA yedeğinizi ve eski entegrasyon klasörünü kullanın.

Resmi bağlantılar: [HACS özel depolar](https://www.hacs.xyz/docs/faq/custom_repositories/), [My Home Assistant](https://my.home-assistant.io/), [HA dashboard kaynakları](https://developers.home-assistant.io/docs/frontend/custom-ui/registering-resources/).
