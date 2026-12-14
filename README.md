# TCL 6500 - Home Assistant arayuzu

TCL 6500 robot supurgesi icin Home Assistant'in yerel Lovelace kartlariyla hazirlanmis baslangic dashboard'u.

## TCL Home hesabini baglama

Dashboard tek basina TCL hesabina baglanmaz. Cihaz ve hesap icin TCL Sweeva Home Assistant entegrasyonu gerekir:

1. Home Assistant'ta **HACS > Integrations > Custom repositories** bolumunu acin.
2. `https://github.com/iwanstudio/ha-tcl-sweeva` adresini **Integration** kategorisiyle ekleyip **TCL Sweeva** entegrasyonunu kurun.
3. Home Assistant'i yeniden baslatin.
4. **Ayarlar > Cihazlar ve servisler > Entegrasyon ekle > TCL Sweeva** yolunu izleyip TCL Home e-posta adresi ve parolanizi Home Assistant formuna girin. Bilgilerinizi bu sohbete yazmayin. Google/Apple ile acilan hesaplarda entegrasyon README'sine gore once TCL parolasi olusturmak gerekebilir.
5. Supurge cihaz olarak gorundugunde olusan vacuum varlik kimligini kontrol edin. Kimlik `vacuum.tcl_sweava_6500` degilse dashboard YAML'indaki tum `vacuum.tcl_sweava_6500` degerlerini gercek kimlikle degistirin.

Bu, TCL tarafindan desteklenmeyen ucuncu taraf ve bulut tabanli bir entegrasyondur; internet baglantisi gerektirir. Entegrasyon README'si yalnizca Sweeva 2000 modelinde test edildigini, diger modellerin dogrulanmadigini belirtiyor. TCL 6500 ile calismasi garanti degildir. Kurmadan once kaynak kodu ve gizlilik riskini degerlendirin.

## Kurulum

1. `dashboards/tcl-6500.yaml` dosyasini Home Assistant yapilandirma klasorundeki `dashboards/` klasorune kopyalayin.
2. `www/tcl-6500/` klasorundeki SVG dosyalarini Home Assistant yapilandirma klasorundeki `www/tcl-6500/` klasorune kopyalayin. Klasor yoksa olusturun. Bu dosyalar robotun durum animasyonlaridir.
3. `configuration.yaml` dosyaniza asagidaki dashboard tanimini ekleyin:

   ```yaml
   lovelace:
     dashboards:
       tcl-6500:
         mode: yaml
         title: TCL 6500
         icon: mdi:robot-vacuum
         show_in_sidebar: true
         filename: dashboards/tcl-6500.yaml
   ```

4. Dashboard, `vacuum.tcl_sweava_6500` varlik kimligini kullanir. Home Assistant'taki kimlik farkliysa YAML dosyasinda bu degeri gercek kimlikle degistirin. Varlik kimligini **Ayarlar > Cihazlar ve servisler > Varliklar** ekraninda bulabilirsiniz.
5. Home Assistant'i yeniden baslatin veya Lovelace dashboard'larini yeniden yukleyin. Sol menude **TCL 6500** dashboard'u gorunur.

Dashboard, Home Assistant'in yerlesik `tile`, `button`, `markdown` ve `picture-entity` kartlarini kullanir; HACS veya ozel kart kurulumu gerekmez. Robot gorseli temizlikte saga-sola hareket eder, istasyona donerken surekli doner, docked durumunda sabit kalip pil animasyonu gosterir. Bu animasyonlar SVG gorselleri icindedir; gercek pil yuzdesini temsil etmez. Baslat, duraklat ve sarj istasyonuna don islemleri supurge varliginin desteklemesine baglidir.
