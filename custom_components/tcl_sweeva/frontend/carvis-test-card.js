// V13-B: original, read-only active-map viewer. HA handles image authorization.
class CarvisMapCard extends HTMLElement {
  setConfig(config) {
    if (typeof config.entity !== 'string' || !config.entity.startsWith('vacuum.')) throw Error('Bir vacuum entity gerekli');
    this.config=config;
    this._imageSrc=null;
    this._roomSignature=null;
    if(!this.shadowRoot) this.attachShadow({mode:'open'});
    this.shadowRoot.innerHTML=`
      <style>
        :host{display:block;min-width:0}
        ha-card{display:block;overflow:hidden;color:var(--primary-text-color);padding:16px;box-sizing:border-box}
        ha-card.embedded{padding:2px 0 8px;background:none;border:0;box-shadow:none}
        ha-card.embedded img{max-height:380px}
        .top,.meta{display:flex;justify-content:space-between;gap:12px;align-items:center;flex-wrap:wrap}
        h3{font-family:inherit;line-height:1.3;font-size:17px;font-weight:600;margin:0}
        button{appearance:none;border:0;border-radius:9px;padding:10px 14px;background:var(--primary-color,#168a84);color:var(--text-primary-color,#fff);font:inherit;font-weight:600;cursor:pointer}
        button:disabled{opacity:.5;cursor:default}
        .map{display:grid;place-items:center;min-height:170px;margin:13px 0 10px;border:1px solid var(--divider-color);border-radius:12px;background:var(--secondary-background-color);overflow:hidden}
        img{width:100%;max-height:460px;object-fit:contain;image-rendering:pixelated;display:block}
        .placeholder{padding:24px;text-align:center;color:var(--secondary-text-color);font-size:13px;line-height:1.5}
        [hidden]{display:none!important}
        .meta{font-size:12px;color:var(--secondary-text-color);line-height:1.6}
        .rooms{display:flex;gap:5px 10px;flex-wrap:wrap;margin-top:10px}
        .room{display:flex;gap:5px;align-items:center;font-size:12px}
        .swatch{width:11px;height:11px;display:inline-block;border:1px solid #7f8a9060;border-radius:3px}
        #status{font-size:13px;margin:9px 0 0;min-height:1em;line-height:1.4;color:var(--secondary-text-color);overflow-wrap:anywhere}
      </style>
      <ha-card class="${config.embedded?'embedded':''}">
        <div class="top"><h3>Carvis haritası</h3><button id="refresh" type="button">Haritayı yenile</button></div>
        <div id="status" role="status">Harita henüz okunmadı.</div>
        <div class="map"><img id="picture" alt="Carvis aktif kat haritası ve tespit edilen şarj istasyonu" hidden><div id="placeholder" class="placeholder">Haritayı yenile düğmesiyle mevcut haritayı oku.</div></div>
        <div class="meta"><span id="dimensions"></span><span id="updated"></span></div>
        <div id="rooms" class="rooms"></div>
        <div id="dock" class="meta"></div>
      </ha-card>`;
    this.q=id=>this.shadowRoot.getElementById(id);
    this.q('refresh').onclick=()=>this.refresh();
    this.q('picture').onload=()=>{if(!this._imageSrc)return;this.q('picture').hidden=false;this.q('placeholder').hidden=true;};
    this.q('picture').onerror=()=>{if(!this._imageSrc)return;this.q('picture').hidden=true;this.q('placeholder').hidden=false;this.q('placeholder').textContent='Harita görseli alınamadı. Image varlığını kontrol edin ve yeniden deneyin.';};
    this.update();
  }
  set hass(value){this._hass=value;this.update();}
  getCardSize(){return 5;}
  async refresh(){
    if(this._busy||!this._hass)return;
    this._busy=true;this._serviceError=null;this.update();
    try{
      await this._hass.callService('vacuum','send_command',{entity_id:this.config.entity,command:'carvis_map_render'});
    }catch(e){this._serviceError='Harita isteği başarısız: '+(e.message||String(e));}
    finally{this._busy=false;this.update();}
  }
  update(){
    if(!this.q||!this._hass)return;
    const q=this.q,s=this._hass.states[this.config.entity],visual=s?.attributes?.carvis_map_visual;
    const id=this.config.image_entity||s?.attributes?.carvis_map_image_entity;
    const image=typeof id==='string'&&id.startsWith('image.')?this._hass.states[id]:null;
    const ready=visual?.status==='ok';
    const reading=this._busy||visual?.status==='reading';
    q('refresh').disabled=reading||!visual;
    q('status').textContent=this._serviceError||(reading?'Harita okunuyor…':ready?'Aktif harita · salt okunur':visual?.status==='unavailable'?'Harita okunamadı: '+(visual.error||'Bilinmeyen hata'):visual?'Henüz harita okunmadı.':'V13-B Python güncellemesi gerekli.');
    const picture=image?.attributes?.entity_picture;
    // Only consume the built-in, same-origin ImageEntity proxy, never a raw map or third-party URL.
    const src=ready&&typeof picture==='string'&&picture.startsWith('/api/image_proxy/')&&image.state!=='unknown'&&image.state!=='unavailable'
      ? picture+(picture.includes('?')?'&':'?')+'v='+encodeURIComponent(image.state) : null;
    if(src!==this._imageSrc){
      this._imageSrc=src;
      q('picture').hidden=true;q('placeholder').hidden=false;
      if(src){q('placeholder').textContent='Harita görüntüleniyor…';q('picture').src=src;}
      else{q('picture').removeAttribute('src');}
    }
    if(!src)q('placeholder').textContent=reading?'TCL aktif haritası okunuyor…':ready?'Harita çözüldü; image varlığı henüz hazır değil.':'Haritayı yenile düğmesiyle mevcut haritayı oku.';
    q('dimensions').textContent=ready?visual.width+' × '+visual.height+' piksel'+(visual.resolution?' · '+Math.round(visual.resolution*100)+' cm/piksel':''):'';
    q('updated').textContent=ready&&visual.checked_at?'Okuma: '+new Date(visual.checked_at*1000).toLocaleTimeString():'';
    q('dock').textContent=ready?(visual.dock==='drawn'?'● Yeşil işaret: şarj istasyonu':visual.dock==='invalid_position'?'İstasyon koordinatı harita ile uyuşmadı.':'İstasyon konumu doğrulanmadı.')+' · Canlı robot konumu bu sürümde yok.':'';
    const rooms=ready&&Array.isArray(visual.rooms)?visual.rooms:[];
    const sig=JSON.stringify(rooms);
    if(sig!==this._roomSignature){
      this._roomSignature=sig;q('rooms').replaceChildren();
      for(const item of rooms){
        if(!Number.isInteger(item?.id)||item.id<1||item.id>64||!/^#[0-9a-f]{6}$/i.test(item.color))continue;
        const el=document.createElement('span');el.className='room';
        const swatch=document.createElement('i');swatch.className='swatch';swatch.style.backgroundColor=item.color;
        el.append(swatch,document.createTextNode('ID '+item.id));q('rooms').append(el);
      }
    }
  }
}
if(!customElements.get('carvis-map-card'))customElements.define('carvis-map-card',CarvisMapCard);

// V13-C: menu groups shared between the standalone card and device popup.
const CARVIS_GROUPS=[
  {title:'Kullanım',items:[
    {key:'clean',label:'Temizlik modu',icon:'mdi:broom'},
    {key:'find',label:'Robotu bul',icon:'mdi:volume-high'}
  ]},
  {title:'Harita ve istasyon',items:[
    {key:'mapInfo',label:'Aktif harita bilgisi',icon:'mdi:map-outline'},
    {key:'probe',label:'Harita biçimi analizi',icon:'mdi:layers-search-outline'},
    {key:'charge',label:'İstasyona dönüş testi',icon:'mdi:home-lightning-bolt-outline'}
  ]},
  {title:'Geliştirici araçları',items:[
    {key:'command',label:'Komut testi',icon:'mdi:console'},
    {key:'shadow',label:'Shadow dinleme',icon:'mdi:chart-timeline-variant'},
    {key:'mqtt',label:'MQTT dinleme',icon:'mdi:lan-connect'},
    {key:'discovery',label:'Sunucu keşfi',icon:'mdi:server-network'}
  ]}
];
const CARVIS_SECTIONS=new Map([['map','Harita'],...CARVIS_GROUPS.flatMap(g=>g.items.map(i=>[i.key,i.label]))]);

function carvisPopupPosition(anchor,w,h,vw,vh){
  const gap=10,margin=8;
  const right=anchor.right+gap;
  const side=right+w<=vw-margin;
  const x=side?right:Math.max(margin,Math.min(anchor.right-w,vw-w-margin));
  const below=anchor.bottom+gap;
  const above=anchor.top-h-gap;
  const target=side?anchor.top:below+h<=vh-margin?below:above>=margin?above:below;
  return {left:Math.max(margin,Math.min(x,vw-w-margin)),top:Math.max(margin,Math.min(target,vh-h-margin))};
}

function openCarvisMenu(anchor,active,onSelect,onClose){
  const host=document.createElement('div');
  host.setAttribute('data-carvis-menu','');
  host.setAttribute('aria-label','Carvis menüsü');
  host.style.cssText='position:fixed;inset:auto;margin:0;padding:0;border:0;background:transparent;overflow:visible;z-index:10000;box-sizing:border-box;';
  const root=host.attachShadow({mode:'open'});
  root.innerHTML=`<style>
    :host{font-family:inherit;color:var(--primary-text-color,#263746)}
    .menu{box-sizing:border-box;background:var(--card-background-color,var(--primary-background-color,#fff));border:1px solid var(--divider-color,#d9e1e7);border-radius:15px;padding:7px;box-shadow:0 10px 30px #0003;overflow:auto;max-height:inherit}
    .group+.group{border-top:1px solid var(--divider-color,#d9e1e7);margin-top:5px;padding-top:5px}
    .label{padding:6px 10px 4px;font-size:11px;font-weight:600;color:var(--secondary-text-color,#647482)}
    button{appearance:none;box-sizing:border-box;display:flex;align-items:center;gap:11px;width:100%;min-height:38px;border:0;border-radius:8px;background:transparent;color:var(--primary-text-color,#263746);padding:8px 10px;text-align:left;font:inherit;font-size:13px;cursor:pointer}
    button:hover,button:focus-visible{background:var(--secondary-background-color,#edf2f7);outline:none}
    button[aria-current=true]{color:var(--primary-color,#178d85);background:var(--secondary-background-color,#edf2f7);font-weight:600}
    ha-icon{--mdc-icon-size:19px;color:var(--secondary-text-color,#647482);flex-shrink:0}
    button[aria-current=true] ha-icon{color:inherit}
    .text{flex:1}
    .arrow{color:var(--secondary-text-color,#647482);font-size:16px}
  </style><div class="menu" role="menu" aria-label="Carvis seçenekleri"></div>`;
  const menu=root.querySelector('.menu');
  const buttons=[];
  let closed=false,usePopover=typeof host.showPopover==='function';
  const previousExpanded=anchor.getAttribute('aria-expanded');
  function close(restoreFocus=false){
    if(closed)return;closed=true;
    document.removeEventListener('pointerdown',outside,true);
    document.removeEventListener('keydown',keyboard,true);
    document.removeEventListener('scroll',position,true);
    window.removeEventListener('resize',position);
    if(usePopover){try{host.hidePopover();}catch{}}
    host.remove();anchor.setAttribute('aria-expanded',previousExpanded||'false');
    if(restoreFocus&&anchor.isConnected)anchor.focus({preventScroll:true});
    onClose?.();
  }
  function outside(event){const path=event.composedPath();if(!path.includes(host)&&!path.includes(anchor))close();}
  function keyboard(event){
    if(event.key==='Escape'){event.preventDefault();event.stopPropagation();close(true);return;}
    if(!event.composedPath().includes(host))return;
    const activeButton=root.activeElement,index=buttons.indexOf(activeButton);
    let next;
    if(event.key==='ArrowDown')next=(index+1)%buttons.length;
    else if(event.key==='ArrowUp')next=(index-1+buttons.length)%buttons.length;
    else if(event.key==='Home')next=0;else if(event.key==='End')next=buttons.length-1;
    else if(event.key==='Tab'){close();return;}else return;
    event.preventDefault();buttons[next]?.focus({preventScroll:true});
  }
  function position(){
    if(!anchor.isConnected){close();return;}
    const vw=window.innerWidth,vh=window.innerHeight,r=anchor.getBoundingClientRect();
    const width=Math.min(258,Math.max(120,vw-16));
    host.style.width=width+'px';host.style.maxHeight=Math.max(100,vh-16)+'px';
    const height=Math.min(menu.getBoundingClientRect().height,vh-16);
    const p=carvisPopupPosition(r,width,height,vw,vh);
    host.style.left=p.left+'px';host.style.top=p.top+'px';
  }
  for(const group of CARVIS_GROUPS){
    const g=document.createElement('div');g.className='group';g.setAttribute('role','group');g.setAttribute('aria-label',group.title);
    const label=document.createElement('div');label.className='label';label.textContent=group.title;g.append(label);
    for(const item of group.items){
      const b=document.createElement('button');b.type='button';b.setAttribute('role','menuitem');b.setAttribute('data-section',item.key);
      if(item.key===active)b.setAttribute('aria-current','true');
      const icon=document.createElement('ha-icon');icon.setAttribute('icon',item.icon);
      const text=document.createElement('span');text.className='text';text.textContent=item.label;
      const arrow=document.createElement('span');arrow.className='arrow';arrow.textContent='›';arrow.setAttribute('aria-hidden','true');
      b.append(icon,text,arrow);b.onclick=()=>{close(true);onSelect(item.key);};g.append(b);buttons.push(b);
    }
    menu.append(g);
  }
  if(usePopover)host.setAttribute('popover','manual');
  const container=anchor.getRootNode();(container?.append&&container!==document?container:document.body).append(host);
  if(usePopover){try{host.showPopover();}catch{usePopover=false;host.removeAttribute('popover');}}
  anchor.setAttribute('aria-expanded','true');position();
  document.addEventListener('pointerdown',outside,true);
  document.addEventListener('keydown',keyboard,true);
  document.addEventListener('scroll',position,true);
  window.addEventListener('resize',position);
  (buttons.find(b=>b.getAttribute('aria-current')==='true')||buttons[0])?.focus({preventScroll:true});
  return ()=>close(true);
}

class CarvisTestCard extends HTMLElement {
  setConfig(c) { if (!c.entity) throw Error('entity gerekli'); this.config=c; if (!this.shadowRoot) this.attachShadow({mode:'open'}); this.render(); }
  set hass(h) { this._hass=h; this.update(); }
  getCardSize(){return 2;}
  render(){this.shadowRoot.innerHTML=`<style>
  :host{display:block;min-width:0} :host([hidden]){display:none!important}
  ha-card{padding:16px;box-sizing:border-box;min-width:0}
  ha-card.embedded{padding:0;background:none;border:0;box-shadow:none}
  .section-bar{display:flex;align-items:center;justify-content:space-between;gap:8px;margin:0 0 13px;padding:0 0 10px;border-bottom:1px solid var(--divider-color)}
  .section-bar h3{font-size:16px;font-weight:600;margin:0}
  .section-bar button{display:grid;place-items:center;width:30px;height:30px;padding:3px;border:0;border-radius:8px}
  .fold{margin-top:12px;color:var(--secondary-text-color);font-size:13px}
  summary{cursor:pointer;padding:7px 0}
  #nav button,.primary{display:inline-flex;align-items:center;gap:5px}
  #nav button[aria-expanded=true]{color:var(--primary-color);border-color:var(--primary-color)}
  button ha-icon{--mdc-icon-size:18px}
  button:disabled{opacity:.5;cursor:default}
  button:hover:not(:disabled){filter:brightness(.97)}
  [role=status]:empty{display:none}
  [data-carvis-section]{min-width:0}
  pre{max-height:170px;overflow:auto;background:var(--secondary-background-color);border-radius:8px;padding:9px;font-size:12px;line-height:1.45}
  [hidden]{display:none !important} #cleanMode,#cleanTimes{font:inherit;color:var(--primary-text-color);background:var(--secondary-background-color);border:1px solid var(--divider-color);border-radius:8px;padding:9px} button,input,textarea{font:inherit;color:var(--primary-text-color);background:var(--secondary-background-color);border:1px solid var(--divider-color);border-radius:8px;padding:9px} button{cursor:pointer} .head,.line{display:flex;align-items:center;gap:8px;flex-wrap:wrap} .head strong{flex:1} .line input[type=text]{flex:1;min-width:80px;width:100px} .line input[type=number]{width:65px} pre{white-space:pre-wrap;overflow-wrap:anywhere} textarea{box-sizing:border-box;width:100%;min-height:90px} #panel{margin-top:14px} .line{margin:6px 0} small{color:var(--secondary-text-color)} </style><ha-card class="${this.config.embedded?'embedded':''}"><div id="nav" class="head"><strong>Carvis</strong><span id="state"></span><button id="mapToggle" type="button" aria-expanded="false"><ha-icon icon="mdi:map-marker"></ha-icon> Harita</button><button id="gear" type="button" aria-label="Carvis menüsü" aria-haspopup="menu" aria-expanded="false"><ha-icon icon="mdi:cog"></ha-icon> Menü</button></div><section id="panel" hidden><div id="sectionBar" class="section-bar"><h3 id="sectionTitle"></h3><button id="closeSection" type="button" aria-label="Bölümü kapat" title="Bölümü kapat"><ha-icon icon="mdi:close"></ha-icon></button></div><section data-carvis-section="map" hidden><carvis-map-card id="visualMap"></carvis-map-card></section><section data-carvis-section="probe" hidden><div class="line"><button id="mapProbe">Harita verisini analiz et</button><span id="probeStatus" role="status"></span></div><pre id="probeInfo"></pre><small>Robot hareket etmez. Base64/LZ4 biçim adayları ve byte istatistikleri gösterilir; gerçek ev planı veya ham veriler kaydedilmez.</small></section><section data-carvis-section="mapInfo" hidden><div class="line"><button id="mapRead">Haritayı sorgula</button><span id="mapStatus" role="status"></span></div><pre id="mapInfo"></pre><small>Harita bilgisi yalnızca okunur. Normal Başlat ve İstasyona dön komutları önce gerçek aktif mapId değerini sorgular. Şarj istasyonu koordinatları bilgi amaçlıdır; robota gönderilmez.</small></section><section data-carvis-section="clean" hidden><div class="line"><label for="cleanMode">Mod</label><select id="cleanMode"><option value="auto">Tüm ev</option><option value="room">Oda</option><option value="zone">Bölge</option><option value="point">Noktasal</option></select></div><div class="line"><label for="cleanMap">Harita ID</label><input id="cleanMap" type="number" min="0" max="2147483647" step="1" placeholder="Otomatik"></div><div id="cleanRegion" hidden><div class="line"><label for="cleanIds">ID listesi</label><input id="cleanIds" type="text" placeholder="Örn. 101, 102"></div><div class="line"><label for="cleanTimes">Temizlik sayısı</label><select id="cleanTimes"><option value="1">1 kez</option><option value="2">2 kez</option></select></div></div><div id="cleanPoint" hidden><div class="line"><label for="cleanX">X</label><input id="cleanX" type="number" step="1" placeholder="X"><label for="cleanY">Y</label><input id="cleanY" type="number" step="1" placeholder="Y"></div></div><div class="head"><button id="cleanSave">Modu kaydet</button><button id="cleanStart">Temizliği başlat</button></div><p id="cleanResult" role="status"></p><small>Modu kaydetmek robotu çalıştırmaz. Oda/bölge ID'leri ve nokta koordinatları gerçek haritadan alınmalıdır. Normal Başlat düğmesi kaydedilen ayarları kullanır.</small></section><section data-carvis-section="command" hidden><small>Yalnızca işaretli alanlar gönderilir. Her seferinde tek kombinasyon deneyin.</small><div id="rows"></div><button id="add">+ Parametre</button><p>JSON (elle de düzenlenebilir)</p><textarea id="json"></textarea><div class="head"><button id="send">Komutu gönder</button><button id="pause">Duraklat</button><button id="refresh">Durumu yenile</button></div><p id="result" role="status"></p><small>Sunucuya gönderim fiziksel hareket onayı değildir.</small><p>Entegrasyonun okuduğu son durum:</p><pre id="reported"></pre><details class="fold"><summary>Bu oturumdaki denemeler</summary><pre id="history"></pre></details></section><section data-carvis-section="charge" hidden><p id="chargeInfo"></p><label for="chargeMap">Harita ID (mapId)</label><div class="line"><input id="chargeMap" type="number" min="0" max="2147483647" step="1" placeholder="Otomatik"><button id="chargeSend">İstasyona dön (test)</button></div><p id="chargeResult" role="status"></p><small>Boş bırakılırsa aktif harita sorgulanır, yoksa reported.mapId kullanılır; ikisi de bulunamazsa test komutu gönderilmez. Elle girilen ID yalnızca karşılaştırma testi içindir. cloudType=1 için bu test çalışmaz.</small></section><section data-carvis-section="shadow" hidden><small>Shadow protokolü · en fazla 120 saniye</small><div class="head"><select id="interval"><option value="2">2 saniye</option><option value="1">1 saniye</option></select><button id="listenStart">Dinlemeyi başlat</button><button id="listenStop">Dinlemeyi durdur</button></div><div class="head"><button id="markPhone">Telefon komutu işareti</button><button id="markHA">HA komutu işareti</button><button id="markMove">Fiziksel hareket işareti</button></div><p id="listenStatus"></p><pre id="listenLast"></pre><small>Tam kayıt: /config/carvis_shadow_trace.jsonl (File editor). Yeni dinleme eski kaydı değiştirir.</small><p id="shadowAction" role="status"></p></section><section data-carvis-section="mqtt" hidden><button id="mqttStart">MQTT dinle</button> <button id="mqttStop">MQTT durdur</button><p id="mqttStatus"></p><small>/config/carvis_mqtt_trace.jsonl</small><p id="mqttAction" role="status"></p></section><section data-carvis-section="discovery" hidden><button id="discover">Sunucuları keşfet</button><pre id="discovery"></pre><small>/config/carvis_discovery.json</small><p id="discoverAction" role="status"></p></section><section data-carvis-section="find" hidden><button id="findRobot" class="primary" type="button"><ha-icon icon="mdi:volume-high"></ha-icon> Robotu bul</button><p id="findStatus" role="status"></p><small>Robotun bulma sesini çalıştırır. Harita düğmesi artık yalnızca haritayı açar.</small></section></section></ha-card>`;
  const q=id=>this.shadowRoot.getElementById(id); this.q=q; this.history=[]; this.activeSection=null;
  q("nav").hidden=!!this.config.embedded;
  q("visualMap").setConfig({entity:this.config.entity,embedded:true});
  q('mapToggle').onclick=()=>{this._closeMenu?.();this.showSection(this.activeSection==='map'?null:'map');if(this.activeSection==='map'&&this._hass?.states[this.config.entity]?.attributes?.carvis_map_visual?.status==='not_read')q('visualMap').refresh();};
  q('closeSection').onclick=()=>this.showSection(null);
  q('gear').onclick=()=>{if(this._closeMenu){this._closeMenu();return;}this._closeMenu=openCarvisMenu(q('gear'),this.activeSection,key=>this.showSection(key),()=>{this._closeMenu=null;});};
  q('findRobot').onclick=async()=>{q('findRobot').disabled=true;try{await this.action('vacuum','locate',{entity_id:this.config.entity},'findStatus');}finally{q('findRobot').disabled=false;}};
  this._planSignature=null;
  const showCleanFields=()=>{const mode=q('cleanMode').value;q('cleanRegion').hidden=!['room','zone'].includes(mode);q('cleanPoint').hidden=mode!=='point';};
  this.showCleanFields=showCleanFields;
  q('cleanMode').onchange=()=>{q('cleanIds').value='';q('cleanTimes').value='1';q('cleanX').value='';q('cleanY').value='';q('cleanMap').value='';showCleanFields();q('cleanResult').textContent='Seçimi kaydet veya Temizliği başlat düğmesine bas.';};
  showCleanFields();
  q('cleanSave').onclick=()=>this.saveCleanPlan(false);
  q('cleanStart').onclick=()=>this.saveCleanPlan(true);
  q('mapRead').onclick=()=>this.readCurrentMap();
  q('mapProbe').onclick=()=>this.readMapProbe();
  q('chargeSend').onclick=()=>this.sendChargeTest();
  q('discover').onclick=()=>this.action('vacuum','send_command',{entity_id:this.config.entity,command:'carvis_discover'},'discoverAction');
  q('mqttStart').onclick=()=>this.action('vacuum','send_command',{entity_id:this.config.entity,command:'carvis_mqtt_start'},'mqttAction');q('mqttStop').onclick=()=>this.action('vacuum','send_command',{entity_id:this.config.entity,command:'carvis_mqtt_stop'},'mqttAction');
  q('listenStart').onclick=()=>this.action('vacuum','send_command',{entity_id:this.config.entity,command:'carvis_listen_start',params:{interval:Number(q('interval').value)}},'shadowAction');q('listenStop').onclick=()=>this.action('vacuum','send_command',{entity_id:this.config.entity,command:'carvis_listen_stop'},'shadowAction');
  for(const [id,label] of [['markPhone','Telefon komutu'],['markHA','HA komutu'],['markMove','Fiziksel hareket']]) q(id).onclick=()=>this.action('vacuum','send_command',{entity_id:this.config.entity,command:'carvis_mark',params:{label}},'shadowAction');
  const add=(key='',value=0,checked=false)=>{const row=document.createElement('div');row.className='line';row.innerHTML='<input type="checkbox" aria-label="Dahil et"><input type="text" aria-label="Parametre"><input type="number" aria-label="Değer"><button>×</button>';const [cb,k,v,b]=row.children;cb.checked=checked;k.value=key;v.value=value;row.oninput=()=>this.sync();b.onclick=()=>{row.remove();this.sync()};q('rows').append(row);this.sync()};
  [['cleanMode',7,true],['currentStatus',1,true],['pauseSwitch',0,true],['fanMode',1,false],['cleaningMode',0,false],['suctionStrength',1,false]].forEach(x=>add(...x));q('add').onclick=()=>add();q('send').onclick=()=>this.send();q('pause').onclick=()=>this.action('vacuum','pause',{entity_id:this.config.entity});q('refresh').onclick=()=>this.action('homeassistant','update_entity',{entity_id:this.config.entity});this.update();}
  showSection(key){
    if(key!==null&&!CARVIS_SECTIONS.has(key))return;
    this.activeSection=key;
    this.q('panel').hidden=key===null;
    this.q('sectionBar').hidden=key===null||key==='map';
    this.q('sectionTitle').textContent=CARVIS_SECTIONS.get(key)||'';
    this.q('mapToggle').setAttribute('aria-expanded',String(key==='map'));
    for(const part of this.shadowRoot.querySelectorAll('[data-carvis-section]'))part.hidden=part.dataset.carvisSection!==key;
    this.config.onSectionChange?.(key);
    this.update();
  }
  disconnectedCallback(){this._closeMenu?.();}
  sync(){const obj=Object.create(null);for(const r of this.q('rows').children){const [c,k,v]=r.children;if(c.checked&&k.value.trim()&&v.value!=='')obj[k.value.trim()]=Number(v.value)}this.q('json').value=JSON.stringify(obj,null,2)}
  async action(domain,service,data,feedback='result'){try{await this._hass.callService(domain,service,data);this.q(feedback).textContent=feedback==='result'?'Servis tamamlandı; fiziksel hareketi kontrol edin.':'Servis tamamlandı.';return true}catch(e){this.q(feedback).textContent='Hata: '+(e.message||String(e));return false}}
  async saveCleanPlan(start){
    const q=this.q, mode=q('cleanMode').value, params={mode};
    const validInt=(n,min,max)=>Number.isInteger(n)&&n>=min&&n<=max;
    const rawMap=q('cleanMap').value.trim();
    if(rawMap!==''){
      params.mapId=Number(rawMap);
      if(!validInt(params.mapId,0,2147483647)){q('cleanResult').textContent='Geçerli harita ID gerekli.';return;}
    }
    if(['room','zone'].includes(mode)){
      const raw=q('cleanIds').value.trim();
      params.regionIds=raw?raw.split(',').map(v=>v.trim()).map(v=>v===''?NaN:Number(v)):[];
      if(params.regionIds.some(v=>!validInt(v,0,2147483647))||new Set(params.regionIds).size!==params.regionIds.length||params.regionIds.length>100||start&&!params.regionIds.length){q('cleanResult').textContent='Doğrulanmış, farklı oda/bölge ID değerlerini virgülle ayırarak gir.';return;}
      params.cleanTimes=Number(q('cleanTimes').value);
    }
    if(mode==='point'){
      const x=q('cleanX').value.trim(), y=q('cleanY').value.trim();
      if(x!==''||y!==''){
        const point=[x===''?NaN:Number(x),y===''?NaN:Number(y)];
        if(point.some(v=>!validInt(v,-2147483648,2147483647))){q('cleanResult').textContent='Geçerli X/Y harita koordinatları gerekli.';return;}
        params.point=point;
      }else if(start){q('cleanResult').textContent='Doğrulanmış nokta koordinatlarını gir.';return;}
    }
    if(start&&!confirm('Seçili temizlik modu ile robot çalıştırılsın mı?'))return;
    q('cleanSave').disabled=q('cleanStart').disabled=true;
    try{
      const ok=await this.action('vacuum','send_command',{entity_id:this.config.entity,command:'carvis_clean_config',params});
      if(!ok){q('cleanResult').textContent=q('result').textContent;return;}
      if(!start){q('cleanResult').textContent='Mod kaydedildi; robot hareket ettirilmedi.';return;}
      const sent=await this.action('vacuum','start',{entity_id:this.config.entity});
      q('cleanResult').textContent=sent?'Başlatma komutu gönderildi; fiziksel hareketi kontrol edin.':q('result').textContent;
    }finally{q('cleanSave').disabled=q('cleanStart').disabled=false;}
  }
  async readMapProbe(){
    const q=this.q;
    q('mapProbe').disabled=true;
    q('probeStatus').textContent='Analiz ediliyor…';
    try{
      await this._hass.callService('vacuum','send_command',{entity_id:this.config.entity,command:'carvis_map_probe'});
      this.update();
    }catch(e){q('probeStatus').textContent='Hata: '+(e.message||String(e));}
    finally{q('mapProbe').disabled=false;}
  }
  async readCurrentMap(){
    const q=this.q;
    q('mapRead').disabled=true;
    q('mapStatus').textContent='Sorgulanıyor…';
    try{
      await this._hass.callService('vacuum','send_command',{entity_id:this.config.entity,command:'carvis_map_read'});
      this.update();
    }catch(e){q('mapStatus').textContent='Hata: '+(e.message||String(e));}
    finally{q('mapRead').disabled=false;}
  }
  async sendChargeTest(){
    const q=this.q, raw=q('chargeMap').value.trim(), manual=raw!=='';
    const reported=this._hass?.states[this.config.entity]?.attributes?.carvis_test_reported||{};
    const mapId=manual?Number(raw):null;
    if(manual&&(!Number.isInteger(mapId)||mapId<0||mapId>2147483647)){q('chargeResult').textContent='Geçerli ve bilinen bir mapId gerekli. Tahmini değer kullanmayın.';return;}
    if(reported.cloudType===1){q('chargeResult').textContent='EMQ cihazı: bu AWS testi uygun değil.';return;}
    const target=manual?'Harita ID '+mapId:'Otomatik harita ID';
    if(!confirm(target+' ile chargeSwitch=1 komutu gönderilsin mi? Robot hareket edebilir.'))return;
    q('chargeSend').disabled=true;
    try{
      const ok=await this.action('vacuum','send_command',{entity_id:this.config.entity,command:'carvis_charge_test',params:manual?{mapId}:{}});
      q('chargeResult').textContent=ok?'Gönderim tamamlandı. Robotun gerçekten istasyona yöneldiğini kontrol edin.':q('result').textContent;
      this.history.unshift(new Date().toLocaleTimeString()+' '+(ok?'Gönderildi':'Hata')+' chargeSwitch '+target);
      q('history').textContent=this.history.slice(0,30).join('\n');
    }finally{q('chargeSend').disabled=false;}
  }
  async send(){let p;try{p=JSON.parse(this.q('json').value);if(!p||Array.isArray(p)||typeof p!=='object'||!Object.keys(p).length)throw Error('JSON nesnesi gerekli')}catch(e){this.q('result').textContent=e.message;return}if(Object.keys(p).some(k=>!['cleanMode','currentStatus','pauseSwitch','fanMode','cleaningMode','suctionStrength'].includes(k)||!Number.isInteger(p[k]))){this.q('result').textContent='Yalnızca bilinen sayısal komut alanları kullanılabilir.';return;}if(!confirm('Carvis cihazına bu komut gönderilsin mi?'))return;this.q('send').disabled=true;try{const ok=await this.action('vacuum','send_command',{entity_id:this.config.entity,command:'carvis_test',params:p});this.history.unshift(new Date().toLocaleTimeString()+' '+(ok?'Gönderildi':'Hata')+' '+JSON.stringify(p));this.q('history').textContent=this.history.slice(0,30).join('\n')}finally{this.q('send').disabled=false}}
  update(){if(!this.q||!this._hass)return;const s=this._hass.states[this.config.entity];const r=s?.attributes?.carvis_test_reported||{};const m=s?.attributes?.carvis_map;const qMap=this.q;const probe=s?.attributes?.carvis_map_probe; if(this.activeSection==='map')qMap('visualMap').hass=this._hass;
    qMap('probeStatus').textContent=probe?.status==='ok'?'Analiz tamamlandı':probe?.status==='unavailable'?'Analiz yapılamadı':probe?.status==='reading'?'Analiz ediliyor…':probe?'Henüz analiz edilmedi':'V13 Python güncellemesi gerekli';
    qMap('probeInfo').textContent=probe?JSON.stringify(probe,null,2):'V13 biçim bilgisi mevcut değil.';
    const sourceLabels={current_map:'Aktif harita (TCL API)',reported:'Cihazın bildirdiği harita',manual:'Manuel temizlik haritası',v11_fallback:'V11 yedek değer (1)',manual_test:'Manuel istasyon testi',current_map_test:'Aktif harita testi',reported_test:'Bildirilen harita testi'};
    qMap('mapStatus').textContent=m?.status==='ok'?'Harita okundu':m?.status==='unavailable'?'Harita okunamadı':m?'Henüz sorgulanmadı':'V12 Python güncellemesi gerekli';
    if(m){
      const lines=['Aktif mapId: '+(m.mapId??'—'),'Bildirilen mapId: '+(m.reported_mapId??'—'),'İstasyon X/Y: '+(Array.isArray(m.chargeHandlePos)?m.chargeHandlePos.join(', '):'—'),'İstasyon yönü (ham): '+(m.chargeHandlePhi??'—'),'Harita boyutu: '+(m.width!=null&&m.height!=null?m.width+' × '+m.height:'—'),'Çözünürlük: '+(m.resolution??'—'),'Harita veri uzunluğu: '+(m.map_length??'—'),'Oda/bölge kayıt sayısı: '+(m.area_count??'—')+' / '+(m.autoAreaValue_count??'—')];
      if(m.checked_at!=null)lines.push('Son sorgu: '+new Date(m.checked_at*1000).toLocaleTimeString());
      if(m.mapID!=null)lines.push('Ayrı mapID alanı: '+m.mapID);
      if(m.last_command){const c=m.last_command;lines.push('Son başlangıç/dönüş: '+c.service+' | mapId='+c.mapId,'Komut harita kaynağı: '+(sourceLabels[c.source]||c.source));}
      if(m.error)lines.push('Sorgu hatası: '+m.error);
      qMap('mapInfo').textContent=lines.join('\n');
    }else{qMap('mapInfo').textContent='V12 harita bilgisi henüz mevcut değil.';}
    const plan=s?.attributes?.carvis_clean_plan;if(plan){const signature=JSON.stringify(plan);if(signature!==this._planSignature){this._planSignature=signature;const q=this.q;q('cleanMode').value=plan.mode||'auto';q('cleanMap').value=plan.mapId??'';q('cleanIds').value=(plan.regionIds||[]).join(', ');q('cleanTimes').value=String(plan.cleanTimes||1);q('cleanX').value=plan.point?.[0]??'';q('cleanY').value=plan.point?.[1]??'';this.showCleanFields();}}this.q('chargeInfo').textContent='Bulut türü: '+(r.cloudType??'bilinmiyor')+' | Harita ID: '+(r.mapId??'bulunamadı');this.q('discovery').textContent=JSON.stringify(s?.attributes?.carvis_discovery||{},null,2);this.q('mqttStatus').textContent='Python: '+(s?.attributes?.carvis_backend_version||'eski sürüm')+' | MQTT: '+(s?.attributes?.carvis_mqtt_status||'durum yok');const l=s?.attributes?.carvis_listener;this.q('listenStatus').textContent=l?l.status+' / '+l.count+' kayıt':'Dinleme entegrasyonu bulunamadı';this.q('listenLast').textContent=JSON.stringify(l?.last||{},null,2);this.q('state').textContent=s?.state||'Varlık bulunamadı';this.q('reported').textContent=JSON.stringify(s?.attributes?.carvis_test_reported||{},null,2)}
}
if (!customElements.get('carvis-test-card')) customElements.define('carvis-test-card',CarvisTestCard);



// V13-C: attach to the identified Carvis control row only. Never invoke native Locate on map open.
(() => {
 if(window.__carvisV7GearInstalled)return;
 window.__carvisV7GearInstalled=true;
 let current,currentId,gear,mapButton,panel,menuClose,originalLocate,originalDisplay;
 function* walk(root){for(const e of root.querySelectorAll('*')){yield e;if(e.shadowRoot)yield* walk(e.shadowRoot);}}
 function restoreLocate(){
   if(originalLocate){
     if(originalDisplay.value)originalLocate.style.setProperty('display',originalDisplay.value,originalDisplay.priority);
     else originalLocate.style.removeProperty('display');
   }
   originalLocate=originalDisplay=null;
 }
 function clear(){
   menuClose?.();menuClose=null;restoreLocate();
   gear?.remove();mapButton?.remove();panel?.remove();current=currentId=gear=mapButton=panel=null;
 }
 function paint(button,active){
   if(!button)return;
   button.style.color=active?'var(--primary-color)':'var(--primary-text-color)';
   button.style.background='var(--secondary-background-color)';
   button.style.border=active?'1px solid var(--primary-color)':'1px solid transparent';
 }
 function createButton(ref,icon,label,kind){
   const b=document.createElement('button');b.type='button';b.title=label;
   b.setAttribute('aria-label',label);b.setAttribute('aria-expanded','false');b.setAttribute('data-carvis-control',kind);
   const rect=ref?.getBoundingClientRect()||{width:40,height:40};
   b.style.cssText=`display:inline-flex;align-items:center;justify-content:center;flex:none;width:${rect.width||40}px;height:${rect.height||40}px;border:1px solid transparent;border-radius:12px;background:var(--secondary-background-color);color:var(--primary-text-color);cursor:pointer;padding:0;box-sizing:border-box`;
   const symbol=document.createElement('ha-icon');symbol.setAttribute('icon',icon);symbol.style.setProperty('--mdc-icon-size','20px');b.append(symbol);
   return b;
 }
 function scan(){
  const hass=document.querySelector('home-assistant')?.hass;
  if(!hass?.states){clear();return;}
  const urlId=new URLSearchParams(location.search).get('more-info-entity-id');
  const visible=[...walk(document)].filter(e=>e.localName==='more-info-vacuum'&&e.getClientRects().length);
  const supported=id=>typeof id==='string'&&id.startsWith('vacuum.')&&['12','13'].includes(hass.states[id]?.attributes?.carvis_backend_version);
  let vacuum,id;
  for(const element of visible){
    const ids=[element.stateObj?.entity_id,element._stateObj?.entity_id,element.entityId,element._entityId].filter(v=>typeof v==='string'&&v.startsWith('vacuum.'));
    const candidate=ids.length?ids[0]:(visible.length===1?urlId:null);
    if(supported(candidate)){vacuum=element;id=candidate;break;}
  }
  if(!vacuum){clear();return;}
  const canMap=!!hass.states[id]?.attributes?.carvis_map_visual;
  if(current===vacuum&&currentId===id&&gear?.isConnected&&(!canMap||mapButton?.isConnected)&&!!mapButton===canMap&&(!originalLocate||originalLocate.isConnected)){
    if(originalLocate&&originalLocate.style.getPropertyValue('display')!=='none')originalLocate.style.setProperty('display','none','important');
    if(panel?.isConnected)panel.hass=hass;
    return;
  }
  clear();
  const root=vacuum.shadowRoot||vacuum,nodes=[...walk(root)];
  const buttons=nodes.filter(e=>['ha-icon-button','ha-button','mwc-icon-button','button','ha-control-button'].includes(e.localName)&&!e.hasAttribute('data-carvis-control')&&e.getClientRects().length);
  const locate=buttons.find(e=>/locate|map-marker|robotu bul|cihazı bul|konum/i.test([e.getAttribute('label'),e.getAttribute('title'),e.getAttribute('aria-label'),e.getAttribute('icon'),e.icon,e.label,e.innerHTML].join(' ')));
  const row=locate?.parentElement||buttons.map(b=>b.parentElement).find(r=>r&&buttons.filter(b=>b.parentElement===r).length>=4);
  if(!row)return;
  for(const old of nodes.filter(e=>e.matches('button[aria-label="Komut testi"],button[data-carvis-control]')))old.remove();
  current=vacuum;currentId=id;
  const ref=locate||buttons.find(b=>b.parentElement===row);
  gear=createButton(ref,'mdi:cog','Carvis geliştirici menüsü','menu');
  if(canMap){
    mapButton=createButton(ref,'mdi:map-marker','Haritayı aç/kapat','map');
    // Replace only the identified native Locate control; never bind a second click on it.
    if(locate&&locate.parentElement===row){
      originalLocate=locate;
      originalDisplay={value:locate.style.getPropertyValue('display'),priority:locate.style.getPropertyPriority('display')};
      row.insertBefore(mapButton,locate);
      locate.style.setProperty('display','none','important');
    }else row.append(mapButton);
  }
  gear.setAttribute('aria-haspopup','menu');row.append(gear);
  function sectionChanged(key){
    if(panel)panel.hidden=key===null;
    if(mapButton)mapButton.setAttribute('aria-expanded',String(key==='map'));
    paint(mapButton,key==='map');paint(gear,!!key&&key!=='map');
  }
  function ensurePanel(){
    if(!panel){
      panel=document.createElement('carvis-test-card');
      panel.setConfig({entity:id,embedded:true,onSectionChange:sectionChanged});
      panel.hidden=true;panel.style.cssText='display:block;width:100%;max-width:720px;min-width:0;margin:14px auto 0;box-sizing:border-box';
    }
    if(!panel.isConnected)root.append(panel);
    panel.hass=document.querySelector('home-assistant')?.hass||hass;
    return panel;
  }
  function showSection(key){
    const p=ensurePanel();
    p.showSection(key);
    // An explicit map-open click can perform one initial read, never locate or motion.
    if(key==='map'&&p._hass?.states[id]?.attributes?.carvis_map_visual?.status==='not_read'){
      p.q('visualMap').refresh();
    }
  }
  if(mapButton)mapButton.onclick=()=>{menuClose?.();showSection(panel?.activeSection==='map'?null:'map');};
  gear.onclick=()=>{
    if(menuClose){menuClose();return;}
    menuClose=openCarvisMenu(gear,panel?.activeSection,key=>showSection(key),()=>{menuClose=null;});
  };
 }
 setInterval(()=>{try{scan();}catch(e){console.warn('Carvis V13-C',e);}},1000);
 console.info('Carvis V13-C grouped controls loaded');
})();
