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
| chargeHandlePhi | Ham yön değeri; istemcide yön açısı -phi/1000 + π/2 radyan |
| width, height, resolution | Harita boyutu ve çözünürlük |
| x_min, y_min | Harita koordinat başlangıcı |
| map, lz4_len, base64_len | Harita ve sıkıştırma/uzunluk alanları; V13-B bunları çözümler |
| area, autoAreaValue | Oda/alan kayıtları; V13 raster renkleri görüntüler; bu geometriler henüz hedef eşlemesine dönüştürülmedi |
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

## 7. V13 harita çizimi

Kullanıcının kendi cihazından elde ettiği uygulama davranışı ve alan tanımları incelenerek özgün Python kod çözücüsü oluşturuldu. Akış:

1. Orijinal map string uzunluğu base64_len ile kontrol edilir. Boşluklar + olarak düzeltilir; standart Base64 çözülür.
2. Sıkıştırılmış veri uzunluğu lz4_len ile eşleşmelidir. Ham LZ4 blok (frame değil) çıktısı tam width × height byte olmalıdır. Sınırlar aşılırsa ve veri bozuksa reddedilir.
3. Raster Y ekseni bir kez çevrilir. 1–64 oda ID'leri kendi renk paletimizle, diğer değerler duvar/zemin/bilinmeyen olarak gösterilir. Bu görsel ID'leri komut hedefleri olarak henüz eşlenmedi.
4. İstasyonun ham X/Y değerleri milimetre ölçeğinden piksele çevrilir: x = (X / 1000 - x_min) / resolution; y = height - (Y / 1000 - y_min) / resolution. Harita sınırı içindeyse özgün işaret çizilir.
5. PNG bellekte oluşturulur; HA Image varlığı ve kendi image proxy URL'si üzerinden gösterilir. Ham raster veya PNG kamuya açık bir www dizininde saklanmaz. Kullanıcı yenilemesi yeni API okuması yapar; image isteği önbelleği kullanır.

carvis_room_names: ekrandaki haritanın oda numaralarına yerel ad verir (`mapId`, `names`), buluta veya robota istek göndermez. Raster numaralarının regionClean hedef ID'leriyle aynı olduğu doğrulanmadı.

carvis_map_render: görüntüyü yenile; carvis_map_probe: biçim/sayısal istatistik. İkisi de salt okunurdur. Rota, aynı yanıttaki `posArray` alanından `[x, y]` milimetre çiftleri olarak okunur ve istasyonla aynı dönüşümle yerleştirilir. Bu biçim bir varsayımdır; uymazsa rota çizilmez. `pathId` değişince yeni rota başlar. Son nokta robotun bildirilen konumu sayılır.

Robot çevrimiçi ve hareketliyken harita yaklaşık 10 saniyede bir okunur; altı değişmeyen yanıttan sonra aralık 60 saniyeye, hatalarda en çok 300 saniyeye çıkar. Kat planı bu sırada en sık 60 saniyede bir yeniden çizilir. Robot durunca son bir okuma yapılır, başarısızsa toplam üç kez denenir. TCL parolayı reddederse rota okuması bir saat durur; 10 dakikadan (uzun yoklama aralığında aralığın üç katından) eski robot durumu hareketli sayılmaz. Karta ilk iletide bütün sahne, sonra yalnızca değişen plan ve yeni rota noktaları (`path.from` sırasından başlayarak) gider.

## 8. V13-C arayüz ve tam paket

Frontend modülleri custom_components/tcl_sweeva/frontend içindedir. Entegrasyon iki statik dosyayı HA HTTP üzerinden kaydeder ve frontend'in extra JS URL kaydına sürümlü yükleyici ekler. Yükleyici HA arayüzü hazır olunca özel kartları getirir. Çoklu hesap veya reload'da aynı kayıt tekrar yapılmaz. Arayüz hatasının robot kontrollerini devre dışı bırakmaması hedeflenir. JS, açık vacuum entity'sine göre harita simgesi/dişli ve gruplu menüyü yönetir; HA'nın iç DOM değişikliklerinde manuel kart alternatifi vardır.
