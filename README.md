# TCL Sweeva 6500 — Carvis / Home Assistant

**V13 · 0.13.0** | [English](README.en.md) | [Ayrıntılı kurulum](KURULUM.md) | [Değişiklik günlüğü](CHANGELOG.md)

TCL Sweeva 6500 robot süpürgenizi TCL Home bulut hesabınız üzerinden Home Assistant'a bağlayan bağımsız özel entegrasyon. [iwanstudio/ha-tcl-sweeva](https://github.com/iwanstudio/ha-tcl-sweeva) projesinin Sweeva 6500 uyarlamasıdır.

## Kurulum

[![HACS ile yükle](https://img.shields.io/badge/HACS-TCL%20Sweeva%206500-41BDF5?style=for-the-badge&logo=homeassistant)](https://my.home-assistant.io/redirect/hacs_repository/?owner=umit-akin&repository=tcl_sweava_6500&category=integration)

[![Setup TCL Sweeva 6500](https://img.shields.io/badge/Setup-TCL%20Sweeva%206500-15968a?style=for-the-badge&logo=homeassistant)](https://my.home-assistant.io/redirect/config_flow_start/?domain=tcl_sweeva)

**HACS:** HACS kuruluysa ilk düğmeyle depoyu açın, özel entegrasyon olarak ekleyin ve indirin. Home Assistant'ı yeniden başlatın. Ardından **Setup TCL Sweeva 6500** ile entegrasyonu ekleyin. Alternatif olarak HACS → Özel depolar → `https://github.com/umit-akin/tcl_sweava_6500`, kategori Integration.

**Manuel:** [TCL_Sweeva_6500_V13_Tam_Paket.zip](https://github.com/umit-akin/tcl_sweava_6500/raw/refs/heads/main/downloads/TCL_Sweeva_6500_V13_Tam_Paket.zip) arşivini açın ve içindeki `custom_components/tcl_sweeva/` klasörünün tamamını HA'nın `/config/custom_components/tcl_sweeva/` yoluna kopyalayın. Yeniden başlatıp setup düğmesini kullanın veya Ayarlar → Cihazlar ve hizmetler → Entegrasyon ekle → **TCL Sweeva 6500**. TCL Home hesap bilgilerinizi yerel HA giriş formuna girin.

**Önceki sürümden güncelleme:** Yedek alın. Domain aynı kaldığı için hesap kaydını ve varlıkları silmeyin. Eski `/local/carvis-test-card.js` kaynaklarını ve varsa YAML'deki eski Carvis modül kaydını kaldırın. V13, arayüzü entegrasyonun içinden otomatik kaydeder; ayrı `www` kopyası gerekmez. Aynı domain'i kullanan iki farklı HACS deposundan güncelleme yapmayın. Yeniden başlatın ve tarayıcıyı sert yenileyin.

HA 2025.1 veya sonrası hedeflenir. [Ayrıntılı kurulum ve sorun giderme](KURULUM.md).

## Özellikler

| İşlev | Durum |
|---|---|
| Başlat, duraklat, devam, durdur, istasyona dön | Standart HA vacuum kontrolleri |
| Dinamik aktif harita ID | Başlatma ve dönüşte TCL bulutundan okunur |
| Temizlik modu | Tüm ev, oda, bölge, nokta; doğrulanmış hedefler gerekli |
| Emiş | Sessiz, standart, güçlü, turbo |
| Harita | Salt okunur renkli kat haritası, istasyon işareti, raster oda ID'leri |
| Pil, şarj, hata, uyarı, geçmiş ve sayaçlar | Temel entegrasyon sensörleri |
| Robotu bul, düğme ışığı, sarf malzemeleri | Desteklenen cihazlarda |
| Carvis menüsü | Harita simgesi, gruplandırılmış sağ açılır menü, tek açık bölüm |
| Geliştirici araçları | Harita analizi, istasyon testi, komut, Shadow, MQTT, keşif |

### Yeni Carvis menüsü

Robotun normal ayrıntı ekranındaki konum simgesi **Harita** işlevine dönüştürülür. Tıklandığında altta harita bölümü açılır/kapanır. **Haritayı yenile** yalnızca okuma yapar.

Dişli düğmesi sağa hizalı açılır menü sunar. Seçilen bölüm altta açılır, diğerleri gizlenir; menü de kapanır.

- **Kullanım:** Temizlik modu, Robotu bul.
- **Harita ve istasyon:** Aktif harita bilgisi, harita biçimi analizi, istasyona dönüş testi.
- **Geliştirici araçları:** Komut testi, Shadow dinleme, MQTT dinleme, sunucu keşfi.

Normal Home Assistant başlatma, durdurma, dönüş ve emiş düğmeleri korunur. Cihaz ayrıntı ekranı HA sürümlerine göre değişebilir. Alternatif olarak dashboard'da `custom:carvis-map-card` veya `custom:carvis-test-card` kartını kullanabilirsiniz (bkz. kurulum). Özel Carvis paneli Türkçedir; entegrasyonun yerleşik varlık ve ayar çevirileri TR/EN/PL.

## Neler yaptık?

- V9–V10: Mobil uygulamanın servis davranışını inceleyerek AWS IoT `chargeSwitch` komutunu standart istasyona dönüş düğmesine bağladık.
- V11: Temizliği başlatmak için uygun görev servisini kullandık; temizleme modunu, duraklatma/devam ve stop işlemlerini ayırdık.
- V12: Sabit harita ID yerine gerçek aktif `mapId` değerini kullandık. Geliştiricinin cihazında standart dönüş işlevi fiziksel olarak doğrulandı. Rota hesabını entegrasyon değil robot yapar; en kısa yol garanti edilmez.
- V13-A: Harita veri biçimini salt okunur teşhisle inceledik.
- V13-B: Base64 + ham LZ4 verisini kat haritasına dönüştürdük, koordinat dönüşümüyle istasyonu işaretledik; HA Image varlığı üzerinden özel PNG sunduk. Kullanıcı gerçek haritasının görüntülendiğini doğruladı.
- V13-C: Harita ve geliştirici menülerini grupladık; normal kontrolleri koruduk.
- 0.13.0 tam paket: Entegrasyonun görünen adı, otomatik JavaScript kaydı, HACS metadata, tek klasör kurulumu ve belgeler.

## Mimari

```mermaid
flowchart LR
  UI["HA vacuum / Carvis menüsü"] --> CO["Coordinator"]
  CO --> REST["TCL REST: cihazlar, aktif harita, geçmiş"]
  CO --> IOT["AWS IoT: servis / shadow"]
  IOT <--> R["Robot"]
  REST --> DEC["Base64 + LZ4 → PNG"]
  DEC --> IMG["HA Image varlığı"]
  IMG --> UI
  CO --> UI
```

[Protokol ve geliştirme ayrıntıları](docs/PROTOKOL.md) · [Testler ve gizlilik](docs/TEST_VE_GIZLILIK.md) · [Harita yol haritası](docs/HARITA_YOL_HARITASI.md)

## Sınırlar ve doğrulama

- Tek bir Sweeva 6500 üzerinde geliştirilmiştir; diğer cihaz/firmware/bölge davranışları garanti edilmez. TCL/AWS hizmetleri ve internet gerekir. EMQ (`cloudType=1`) hizmet dönüşümü uygulanmamıştır.
- Aktif harita okunamazsa eski uyumluluk davranışı (reported mapId veya son çare 1) korunur. Yanlış ID'yi doğru kabul etmeyin. Hedefli temizlikte gerçek ID/koordinat zorunludur, plan yeniden başlatmada tüm eve döner.
- Harita salt okunur, elle yenilenir, PNG bellekte saklanır. Canlı robot konumu, rota izi, oda adı/poligon eşlemesi, haritadan oda seçimi, yasak bölge düzenleme ve favori başlatma henüz yoktur.
- Önceki V12 dönüş ve V13-B görsel harita gerçek cihazda kullanıcı tarafından doğrulandı. V13-C menüsü ve otomatik HACS/manuel paketleme yerel çevrimdışı testlerden geçti; tam V13 paketinin canlı HA kurulumu ve gerçek tarayıcıda yeni menü ayrıca doğrulanmalıdır.

## Lisans

MIT lisanslı temel proje: **iwanstudio/ha-tcl-sweeva**. TCL giriş akışı için **nemesa/ha-tcl-home-unofficial-integration** atfı korunmuştur. 6500 uyarlaması ve cihaz testi: **@umit-akin**. [LICENSE](LICENSE) · [NOTICE](NOTICE).

TCL'nin resmi ürünü değildir. Bu paket üreticinin APK'sını, decompile kaynaklarını, animasyonlarını, ev haritasını, hesap bilgilerini veya gerçek cihaz oturum kayıtlarını içermez.
