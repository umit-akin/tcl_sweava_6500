# Protokol ve yapılan çalışmalar

Bu belge geliştiricinin kendi Sweeva 6500 cihazında uyumluluk için yürüttüğü incelemelerin özgün teknik özetidir. TCL'nin resmi API dokümanı değildir. APK'nin decompile edilmiş kaynak dosyaları bu depoda bulunmaz.

## 1. Önceki problem ve teşhis

İlk entegrasyonda robot cihaz bilgilerini, pil ve temizleme durumunu raporluyordu. Görev başlatma/durdurma mantığındaki eski shadow alanları 6500 davranışıyla her zaman uyuşmuyordu; dönüş komutu da doğru işlemiyordu. İlk gelişmeler, cihazın shadow raporlamasının incelenmesi ve gerçek servis komutunun ayırt edilmesiyle elde edildi.

- Shadow `reported`: cihazın yayımladığı gerçek durum.
- Shadow `desired`: istek alanları; komutun kabul edilmesi gerçek hareketi kanıtlamaz.
- 6500'nin hareket servisleri AWS IoT üzerinden ayrı invoke topic'inde çağrılır.
- Geliştirme sürecinde test JSON'u, shadow kayıtları, manuel servis çağrısı ve fiziksel robot gözlemi birlikte kullanılmıştır.

Dönüşte ilk önemli başarı, sabit mapId ile chargeSwitch servisinin hareket başlatmasıydı. Ancak gerçek kullanıcı haritasının kimliği farklı olduğundan robot dolambaçlı arama davranışı gösterebiliyordu. V12'de gerçek haritanın sorgulanması sonrasında normal dönüş doğru çalıştı. Bu gözlem farklı modellerde her rota için en kısa yol garantisi değildir.

## 2. İletişim mimarisi

TCL hesabıyla oturum açılır; mevcut entegrasyon, bölgesel TCL endpoint bilgilerini ve geçici oturum/AWS erişim bilgilerini alır. REST çağrılarında var olan imzalı istek yöntemi kullanılır. Kurulumda hesaptaki robotlar listelenir ve her robot için ayrı coordinator oluşturulur. Geçici kimlik bilgileri çalışma sırasında tutulur; bu depoda örnek hesap veya token yoktur.

Normal polling AWS shadow üzerinden robot durumunu okur. Temizlik geçmişi ve hata sözlüğü REST üzerinden alınır. Yeni görev ve dönüş anında ek olarak mevcut harita sorgulanır; devam/pause/stop için her defasında ek GET yapılmaz.

## 3. Aktif harita okuması

```http
GET /v3/thing/current-map/get?device_id=<DEVICE_ID>
```

Yol, TCL mobil istemcisindeki harita servis tanımından belirlendi. Var olan oturum ve `device_url` bölgesel uç noktasıyla kullanılır.
TCL REST yanıtının `data` içindeki `mapData` nesnesi (alternatif olarak `sweepMap` veya doğrudan map nesnesi) okunur.

| Alan | Açıklama |
|---|---|
| mapId | Mobil istemcinin servis çağrılarında kullandığı aktif harita kimliği |
| mapID | Ayrı alan; mapId yerine kullanılmaz |
| chargeHandlePos | Şarj istasyonu ham X/Y |
| chargeHandlePhi | Ham yön değeri; birimi/dönüşümü henüz belirlenmedi |
| width, height, resolution | Harita boyutu ve çözünürlük |
| x_min, y_min | Harita koordinat başlangıcı |
| map, lz4_len, base64_len | Harita ve sıkıştırma/uzunluk alanları; gösterim için ayrıca çözümleme gerekir |
| area, autoAreaValue | Oda/alan kayıtları; V12 yalnızca kayıt sayısını özetler |
| createTime, updateTime | Oluşturma/güncelleme ham değerleri |

Aktif harita uygunluğu mobil istemcideki koşulla uyumlu şekilde kontrol edilir: `map` alanı string ve en az 16 karakter, `mapId` 0..2147483647 arası tam sayı olmalıdır. Ham harita, seri numarası ve alan geometrisi HA state attribute'larına yazılmaz.

Gerçek harita kimliği başarılı sorgudan seçilir. Manuel temizleme hedefi başka haritayı belirtiyorsa hareket reddedilir. Okuma başarısızsa yalnızca V11 uyumluluğu için bildirilen mapId veya 1 son çare olarak kullanılabilir; manuel temizlik kimliği varsa ve okuma başarısızsa o kullanılır. Bu fallback evrensel değildir ve kullanıcıya gösterilir. Öncelikli çözüm GET sorgusunun çalışmasıdır.

## 4. AWS IoT servis paketleri

Şablon topic:

```text
sys/<PRODUCT_KEY>/<DEVICE_ID>/thing/service/invoke
```

Örnek (tamamen temsili mapId ve timestamp, gerçek cihaz bilgisi değildir):

```json
{
  "msgId": "android_12345_1700000000000",
  "version": "1",
  "timestamp": 1700000000000,
  "payload": {
    "serviceId": "chargeSwitch",
    "inputParams": {
      "msgId": "android_1700000000000",
      "mapId": 42,
      "value": 1
    }
  }
}
```

Zaman damgası milisaniye cinsinden ve dış mesaj ID biçimi Android istemcisinin incelenen biçimiyle uyumludur. İç mesaj ID biçimi gerçek cihazda çalıştığı doğrulanan uygulamadır. Gönderim QoS=1, retain=false'dır. Yanıt servis düzeyinde başarılı olması robotun fiziksel hareket ettiğini garanti etmez. Bu şablon sadece kullanıcının yetkili hesabındaki kendi cihazı için kullanılır.

| İşlem | serviceId | Ek alanlar |
|---|---|---|
| İstasyona dön | chargeSwitch | value=1 |
| Dönüşü duraklat | chargeSwitch | value=0 |
| Tüm ev | houseClean | cleanMode=0 |
| Oda | regionClean | cleanMode=2, regionArray, cleanTimes |
| Bölge | regionClean | cleanMode=1, regionArray, cleanTimes |
| Nokta | pointClean | cleanMode=3, point, fanMode, mopping, moppingMode |
| Temizliği duraklat | cleanSwitch | value=0 |
| Devam | cleanSwitch | value=1 (nokta modunda pointClean tekrar) |
| Görevi sonlandır | cleanSwitch | value=2 |

Her servis inputParams içindeki mapId ile birlikte kullanılır. İstasyon X/Y komuta eklenmez; orijinal istemcide de dönüş komutu konum içermiyordu. Robot kendi navigasyonuyla rota oluşturur.

Emiş gücü `fanMode` (0 sessiz, 1 standart, 2 güçlü, 3 turbo) ve ayrı mevcut shadow yöntemleriyle düğme ışığı/bulma komutu yönetilir. Bunlar hareket servislerinden ayrı işlevlerdir.

## 5. Durum yorumlama

| currentStatus | HA karşılığı |
|---|---|
| 0, 5, 9, 10 | idle |
| 1 | cleaning |
| 2 | paused |
| 3 | docked / şarj |
| 4 | error |
| 6 | returning |
| 7 | paused (dönüş duraklatıldı) |
| 8 | docked (önceki model davranışı korundu) |
| 11 | docked (istasyonda otomatik boşaltım) |

Aktif hata kodu önceliklidir. currentStatus varsa eski veya gecikmiş pauseSwitch bilgisiyle durumun yanlış değiştirilmesi engellenir. Firmware farkları mümkündür.

## 6. Teşhis araçları

`carvis_map_read`: yalnızca aktif harita okur. `carvis_clean_config`: yerel plan seçer, hareket ettirmez. `carvis_charge_test`: manuel veya bilinen mapId ile hareket başlatır; normal istasyon düğmesinin yerini almak zorunda değildir.

Geliştirici panelindeki ham sayısal shadow testi, 120 saniyelik Shadow dinleme, MQTT probe ve uç nokta envanteri yalnızca teşhis içindir. Raw test komutları normal kullanım için önerilmez. MQTT probe, eski EU AWS tanı denemesinden kalmıştır; başka bölge ve izinlerde çalışmayabilir. Çıkan dosyalar yerel HA yapılandırma klasöründe kalır.
