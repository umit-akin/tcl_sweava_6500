# TCL Sweeva 6500 — Carvis / Home Assistant

**Carvis V12 (entegrasyon sürümü 0.12.0)** · [English](README.en.md) · [Kurulum](KURULUM.md) · [Değişiklikler](CHANGELOG.md)

TCL Sweeva 6500 robot süpürgeyi resmi TCL Home uygulamasının kullandığı bulut üzerinden Home Assistant'a bağlayan, bağımsız bir özel entegrasyon. Bu çalışma [iwanstudio/ha-tcl-sweeva](https://github.com/iwanstudio/ha-tcl-sweeva) projesinin 6500 modeline uyarlanmış sürümüdür.

## V12'de çözülmüş sorun

Önceki sürümde robot, Home Assistant'tan verilen istasyona dön komutunu kabul etmesine rağmen istasyonu aramak için farklı odaları dolaşabiliyordu. TCL Home uygulamasından çağrıldığında daha doğrudan dönüyordu.

İnceleme sonucunda şarj komutunun `chargeSwitch` adlı bir AWS IoT servis çağrısı olduğu ve aktif `mapId` gerektirdiği belirlendi. İlk testlerde kullanılan sabit harita kimliği gerçek aktif haritadan farklıydı. V12, komuttan önce TCL'nin mevcut harita API'sini okuyup doğru kimliği kullanıyor. Geliştirme sürecindeki Sweeva 6500 cihazında aktif harita okundu ve geliştirici, normal Home Assistant dönüş tuşunun artık doğru çalıştığını fiziksel testte doğruladı.

**Bu sürüm haritayı çizmez veya rota hesaplamaz.** Navigasyonu robotun kendi yazılımı yapar; entegrasyon doğru harita bağlamıyla komut verir.

## Özellikler

| Özellik | Durum |
|---|---|
| Normal Başlat, Duraklat, Devam, Durdur, İstasyona dön | 6500 kontrol akışı geliştirildi ve kullanıcı cihazında çalıştığı bildirildi |
| Aktif harita kimliği, istasyon X/Y, yön, çözünürlük, boyut | TCL API'den okuma gerçek cihazda doğrulandı |
| Tüm ev, oda, bölge, nokta temizlik seçimleri | Servis paketleri ve parametre doğrulaması çevrimdışı test edildi; hedef türleri için bağımsız fiziksel test kapsamı sınırlı |
| Sessiz / Standart / Güçlü / Turbo | Emiş kontrolü ve seçenekleri |
| Pil, şarj, hata/uyarı, temizlik geçmişi ve sayaçları | Temel entegrasyonun sensörleri |
| Sarf malzemesi süre tahmini, sıfırlama, robotu bul, düğme ışığı | Temel entegrasyon; her özellik bütün firmware'lerde garanti edilmez |
| Carvis test/ayar paneli | Harita sorgulama, temizlik modu ayarı, isteğe bağlı protokol teşhisi |
| Türkçe, İngilizce, Lehçe | V12 menü ve sensör seçenekleri için güncellenen çeviriler |
| Görsel harita, robotun canlı konumu, yol izi, haritadan oda seçimi | Sonraki geliştirme aşaması |

## Hızlı kurulum (manuel)

[**Carvis_V12_Tam_Paket.zip**](https://github.com/umit-akin/tcl_sweava_6500/blob/tcl-6500/downloads/Carvis_V12_Tam_Paket.zip) — GitHub'da arşivi açıp Download raw file ile indirebilirsiniz.

1. Home Assistant yedeği alın. Eski TCL Sweeva entegrasyonu kuruluysa aynı domain kullanıldığı için var olanı güncelleyin; iki sürümü yan yana kurmayın.
2. Bu deponun V12 dosyalarını indirin ve `custom_components/tcl_sweeva/` klasörünün tamamını Home Assistant'ın `/config/custom_components/tcl_sweeva/` yoluna kopyalayın.
3. `www/carvis-test-card.js` dosyasını `/config/www/carvis-test-card.js` olarak kopyalayın.
4. Home Assistant'ı yeniden başlatın.
5. Ayarlar → Cihazlar ve hizmetler → Entegrasyon ekle → **TCL Sweeva**; TCL Home hesabınızla giriş yapın. Mevcut giriş kaydınız varsa yeniden eklemek gerekmez.
6. Ayarlar → Panolar → Kaynaklar menüsünde `/local/carvis-test-card.js?v=12` adresini **JavaScript modülü** türünde kaydedin. Tarayıcıyı sert yenileyin.
7. Robotun ayrıntılarında Carvis ayarlarını açıp **Haritayı sorgula** işlemini başlatın. Sonrasında güvenli bir konumdan normal dönüş tuşunu deneyin.

[Detaylı kurulum, HACS, yükseltme, YAML örnekleri ve sorun giderme](KURULUM.md)

HACS metadata dosyaları da mevcuttur. HACS üzerinden kurulumun kendisi bu pakette ayrıca canlı test edilmedi. V12 değişiklikleri ana dala henüz alınmadıysa doğrudan V12 dalından indirilen manuel paketi kullanın. JS ayar paneli entegrasyondan ayrı bir dashboard kaynağıdır ve elle kopyalanmalıdır.

## Mimari

```mermaid
flowchart LR
    UI["Home Assistant kontrolleri / Carvis paneli"] --> CO["Sweeva coordinator"]
    CO --> REST["TCL Cloud REST: aktif harita, cihazlar, geçmiş"]
    CO --> IOT["AWS IoT: servis çağrısı ve shadow"]
    REST --> CO
    IOT <--> R["TCL Sweeva 6500"]
    CO --> ST["Durum, sensörler ve harita özeti"]
    ST --> UI
```

- `api.py`: mevcut oturum zinciri, imzalı REST, AWS IoT publish.
- `coordinator.py`: sorgu/senkronizasyon, temizleme planı, gerçek harita seçimi.
- `vacuum.py`: standart Home Assistant vacuum eylemlerinin protokole dönüşümü.
- `map_data.py`: harita özeti; ham haritayı ve oda geometrisini HA durumunda tutmaz.
- `models.py`, `history.py`, sensör ve seçim platformları: durum ve geçmiş.
- `www/carvis-test-card.js`: isteğe bağlı Carvis paneli. Cihaz kimliğini sabit yazmak yerine açık 6500 detayından belirler; HA ön yüz yapısı değişirse bağımsız kart kullanılabilir.

Ayrıntılı [protokol ve geliştirme günlüğü](docs/PROTOKOL.md), [harita yol haritası](docs/HARITA_YOL_HARITASI.md), [testler ve gizlilik](docs/TEST_VE_GIZLILIK.md).

## Uyumluluk ve sınırlar

- Sweeva 6500 üzerinde tek bir kullanıcı cihazında geliştirilmiştir. Diğer model, firmware veya ülkelerde aynı protokol garanti edilmez.
- İnternet ve TCL/AWS hizmetlerine bağlıdır; yerel ağ üzerinden çevrimdışı kontrol değildir.
- AWS servis çağrısı kullanılır. `cloudType=1` (EMQ) için servis dönüşümü uygulanmamıştır.
- Aktif harita GET başarısızsa V12, kullanıcının önceki sürümündeki uyumluluk davranışını korur: bildirilen kimlik veya son çare 1. Bu değer başka cihazlarda güvenilir değildir. Panelde kaynak `V11 yedek değer (1)` ise hedefli temizliği/dönüşü gözlemleyin ve harita sorgusunu düzeltin.
- Oda/bölge ve nokta hedefleri gerçek aktif haritaya ait olmalıdır; ID ve koordinat tahmin etmeyin. Favori modların başlatılması bu sürümde yoktur.
- Temizlik planı HA yeniden başlatıldığında tüm ev varsayımına döner.
- Tüm dosyaların yeniden birleştirildiği bu dağıtımda fiziksel test gerektiren yeni paketleme düzenlemeleri vardır; çalışan V12 servis akışı korunmuştur. Ayrıntılar değişiklik günlüğündedir.

## Lisans ve katkılar

MIT lisanslı temel proje: **iwanstudio/ha-tcl-sweeva**. TCL Home hesap giriş akışı için **nemesa/ha-tcl-home-unofficial-integration** projesinin atfı korunmuştur. Sweeva 6500 uyarlaması ve cihaz üzerinde doğrulama: **@umit-akin**. Bkz. [LICENSE](LICENSE) ve [NOTICE](NOTICE).

TCL'nin resmi ürünü değildir; TCL ile bir bağlantı veya onay iddia edilmez. APK, tersine çözüm çıktıları, üretici uygulamasının animasyonları, kişisel harita verisi ve oturum kayıtları bu kaynak paketine dahil değildir.
