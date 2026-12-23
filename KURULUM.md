# Carvis V12: kurulum ve kullanım

## 1. Önce yedek

Home Assistant yapılandırmasının, mevcut `custom_components/tcl_sweeva` klasörünün ve varsa Carvis JavaScript dosyasının yedeğini alın. Güncelleme için entegrasyonun ayar kaydını, cihazı veya geçmişini silmeyin. Bu sürüm aynı `tcl_sweeva` domain ve varlık anahtarlarını kullanır.

## 2. Tam dosya kurulumu / önceki V9–V12 güncellemesi

ZIP arşivini açın. Home Assistant konfigürasyon klasöründe şu dizin yapısını oluşturun/üzerine kopyalayın:

```text
/config/
├── custom_components/
│   └── tcl_sweeva/
│       ├── __init__.py
│       ├── manifest.json
│       ├── api.py
│       ├── coordinator.py
│       ├── map_data.py
│       ├── vacuum.py
│       ├── models.py
│       ├── ...
│       ├── brand/
│       └── translations/
└── www/
    └── carvis-test-card.js
```

Arşivdeki bütün `custom_components/tcl_sweeva/` klasörünü kullanın; yalnızca yukarıdaki örnek dosyaları kopyalamak yeterli değildir. `README`, `docs`, `tests`, `hacs.json` ve lisans dosyaları GitHub kaynak paketi içindir; HA çalışması için `/config` köküne konmaları gerekmez.

Home Assistant'ı yeniden başlatın. Yeni kurulumda Ayarlar → Cihazlar ve hizmetler → Entegrasyon ekle → **TCL Sweeva** → TCL Home hesabınızın e-postası ve parolası. Google/Apple ile kayıtlı hesap için TCL Home uygulaması üzerinden normal TCL parolası oluşturmanız gerekebilir. Hesabınızı yalnızca HA giriş formunda kullanın; GitHub'a yüklemeyin. Normal güncellemede mevcut yapılandırmayı koruyun.

Varsayılan sorgu aralığı 30 saniye, seçeneklerde minimum 15 saniyedir. Robot komutlarından sonra kısa ek sorgular yapılır. HA'nın durum gösterimi gerçek hareketin önüne geçebilir veya ağ gecikmesi yaşayabilir.

## 3. Carvis paneli

1. `www/carvis-test-card.js` dosyası `/config/www/` altında olmalıdır. İlk defa www klasörü oluşturduysanız HA'yı yeniden başlatın.
2. Ayarlar → Panolar (Dashboards) → üç nokta → Kaynaklar (Resources).
3. Kaynak adresi: `/local/carvis-test-card.js?v=12`. Tür: JavaScript module.
4. Eski Carvis kaynağının URL'sini değiştirin; birden fazla sürümü aynı anda yüklemeyin. Ctrl+F5 ile sert yenileyin.
5. Sweeva'nın standart cihaz ayrıntılarında kontrol satırına Carvis dişli düğmesi eklenmeye çalışılır. Açılan 6500 varlığı otomatik algılanır. HA arayüz sürümüne göre otomatik düğme görünmeyebilir. O durumda dashboard'a manuel kart ekleyin:

```yaml
type: custom:carvis-test-card
entity: vacuum.sweeva_ornek
```

`vacuum.sweeva_ornek` yalnızca örnektir; Geliştirici Araçları → Durumlar sayfasında kendi vacuum ID'nizi bularak değiştirin. Manuel kartın ayar paneli ve standart HA vacuum kontrol kartı birlikte kullanılabilir.

HA resmi dashboard kaynak belgeleri: <https://contributors.home-assistant.io/frontend/custom-ui/resources/>.

## 4. İlk çalıştırma ve dönüş kontrolü

- Carvis ayarlarında **V12 • Aktif harita ve şarj istasyonu → Haritayı sorgula**. Bu okuma robotu hareket ettirmez.
- Harita okunduysa aktif mapId, istasyon X/Y (varsa), yönün ham değeri, boyut, çözünürlük ve veri uzunluğunu görürsünüz.
- Tüm ev modunu kaydedin, Başlat'a basın. Robot istasyondan ayrıldığında **standart HA İstasyona dön** tuşunu kullanın.
- Komut harita kaynağı satırında **Aktif harita (TCL API)** ve son gönderilen mapId görünmelidir. Bu satır servis yayınını doğrular, fiziksel dönüşü otomatik onaylamaz.
- Gerçek robotun istasyona döndüğünü gözlemleyin. Robotun yönünü ve rota planını robot kendisi belirler.

## 5. Temizlik modları

| Mod | Gereken ayar |
|---|---|
| Tüm ev | Ek hedef gerekmez |
| Oda | Gerçek oda ID listesi, 1 veya 2 temizlik turu |
| Bölge | Gerçek önceden tanımlı bölge ID listesi, 1 veya 2 tur |
| Noktasal | Aktif haritada doğrulanmış X ve Y; emiş değerinin bilinmesi gerekir |

Modu kaydetmek yalnızca yerel planı değiştirir. Normal Başlat kaydedilmiş plana göre servis komutu gönderir. İsterseniz paneldeki **Temizliği başlat** ile kaydetme ve başlatmayı birlikte yapabilirsiniz. HA select varlığından da mod seçilebilir; ID/koordinat ayarlarını panelde yapın. Harita ID alanı normal koşullarda boş (otomatik) kalmalıdır. Açıkça seçilmiş ID gerçek aktif haritayla uyuşmuyorsa plan reddedilir.

Oda/bölge ID'leri otomatik çıkarılmıyor. TCL Home'da gerçek hedefi seçip `chooseRegion` alanını (bağlama göre oda veya bölge) kontrol edin; doğrulamadan kullanmayın. `choosePoint` değerleri ham koordinatlardır; metre/piksel dönüşümü bu sürümde yapılmaz.

## 6. Otomasyon örnekleri

Örnek varlık adını kendi cihazınıza uyarlayın. HA eylemlerinden istasyona gönderme:

```yaml
action: vacuum.return_to_base
target:
  entity_id: vacuum.sweeva_ornek
```

Tüm ev planını seçip başlatma (seçenek seçilince robot hareket etmez):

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

Salt okunur harita sorgulama:

```yaml
action: vacuum.send_command
target:
  entity_id: vacuum.sweeva_ornek
data:
  command: carvis_map_read
```

Bu örnekler HA geliştirici araçlarının eylemler ve otomasyon düzenleyicileri için tasarlanmıştır. Doğrulanmamış oda, bölge ya da nokta kimlikleri için otomatik hareket tanımlamayın.

## 7. HACS (isteğe bağlı)

Bu depo entegrasyon için `hacs.json` ve geçerli manifest yapısı içerir. V12 kodu yayınlanan dala alındığında HACS özel depolarına `https://github.com/umit-akin/tcl_sweava_6500` adresini **Integration** kategorisiyle ekleyebilirsiniz. Eski upstream entegrasyonla aynı domain olduğu için geçiş öncesi yedek alın; iki farklı deponun güncellemelerini karıştırmayın. HACS paketleme canlı kurulumu ayrıca doğrulanmadı. PR henüz main'e birleşmediyse manuel V12 kurulumunu tercih edin. JS dosyasını ayrıca adım 3'e göre kaydedin.

## 8. Sorun giderme

| Belirti | Kontrol |
|---|---|
| TCL Sweeva entegrasyonu yok | Dosya iç içe yanlış dizinde mi? `manifest.json` ve `__init__.py` aynı klasörde mi? HA yeniden başlatıldı mı? |
| Dişli görünmüyor | JS kaynağını ve sert yenilemeyi kontrol edin; manuel kartı kullanın. |
| Python: eski sürüm | V12 bileşen dosyalarının hepsini kopyalayıp HA'yı başlatın. |
| Harita okunamadı | Hesap/cihaz çevrimiçi durumunu ve hata mesajını kontrol edin. 401/403 farklı uç nokta erişim kısıtı olabilir. |
| Komut kaynak alanı V11 yedek değer (1) | Doğru harita doğrulanamadı. Gelişigüzel mapId girmeyin. Aktif harita okumasını düzeltin. |
| EMQ/cloudType=1 | AWS servis paketi bu türde uygulanmıyor. |
| Şarj dönüşü farklı rota izliyor | Son gönderilen mapId ve harita kaynağını kontrol edin, aynı koşullarda TCL Home ile karşılaştırın. |
| Oda veya nokta başlamıyor | Aktif haritadan alınan hedef değerlerini, fanMode ve planı kontrol edin. |
| Giriş reddedildi | TCL Home hesap parolasını kontrol edin; sık yeniden giriş denemesi yapmayın. |

Hata raporlarında kişisel hesap, cihaz kimliği, harita konumu, AWS tokenları, log dosyaları ve oturum başlıklarını sansürleyin. Önceki çalışan yedekle geri dönüş yapabilirsiniz.
