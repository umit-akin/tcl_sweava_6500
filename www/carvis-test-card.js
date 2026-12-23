class CarvisTestCard extends HTMLElement {
  setConfig(c) { if (!c.entity) throw Error('entity gerekli'); this.config=c; if (!this.shadowRoot) this.attachShadow({mode:'open'}); this.render(); }
  set hass(h) { this._hass=h; this.update(); }
  getCardSize(){return 2;}
  render(){this.shadowRoot.innerHTML=`<style>
  ha-card{padding:16px} [hidden]{display:none !important} #cleanMode,#cleanTimes{font:inherit;color:var(--primary-text-color);background:var(--secondary-background-color);border:1px solid var(--divider-color);border-radius:8px;padding:9px} button,input,textarea{font:inherit;color:var(--primary-text-color);background:var(--secondary-background-color);border:1px solid var(--divider-color);border-radius:8px;padding:9px} button{cursor:pointer} .head,.line{display:flex;align-items:center;gap:8px;flex-wrap:wrap} .head strong{flex:1} .line input[type=text]{flex:1;min-width:80px;width:100px} .line input[type=number]{width:65px} pre{white-space:pre-wrap;overflow-wrap:anywhere} textarea{box-sizing:border-box;width:100%;min-height:90px} #panel{margin-top:14px} .line{margin:6px 0} small{color:var(--secondary-text-color)} </style><ha-card><div class="head"><strong>Carvis</strong><span id="state"></span><button id="gear" aria-label="Komut ayarları">⚙ Ayarlar</button></div><section id="panel" hidden><p><strong>V12 • Aktif harita ve şarj istasyonu</strong></p><div class="line"><button id="mapRead">Haritayı sorgula</button><span id="mapStatus" role="status"></span></div><pre id="mapInfo"></pre><small>Harita bilgisi yalnızca okunur. Normal Başlat ve İstasyona dön komutları önce gerçek aktif mapId değerini sorgular. Şarj istasyonu koordinatları bilgi amaçlıdır; robota gönderilmez.</small><hr><p><strong>Temizlik modu</strong></p><div class="line"><label for="cleanMode">Mod</label><select id="cleanMode"><option value="auto">Tüm ev</option><option value="room">Oda</option><option value="zone">Bölge</option><option value="point">Noktasal</option></select></div><div class="line"><label for="cleanMap">Harita ID</label><input id="cleanMap" type="number" min="0" max="2147483647" step="1" placeholder="Otomatik"></div><div id="cleanRegion" hidden><div class="line"><label for="cleanIds">ID listesi</label><input id="cleanIds" type="text" placeholder="Örn. 101, 102"></div><div class="line"><label for="cleanTimes">Temizlik sayısı</label><select id="cleanTimes"><option value="1">1 kez</option><option value="2">2 kez</option></select></div></div><div id="cleanPoint" hidden><div class="line"><label for="cleanX">X</label><input id="cleanX" type="number" step="1" placeholder="X"><label for="cleanY">Y</label><input id="cleanY" type="number" step="1" placeholder="Y"></div></div><div class="head"><button id="cleanSave">Modu kaydet</button><button id="cleanStart">Temizliği başlat</button></div><p id="cleanResult" role="status"></p><small>Modu kaydetmek robotu çalıştırmaz. Oda/bölge ID'leri ve nokta koordinatları gerçek haritadan alınmalıdır. Normal Başlat düğmesi kaydedilen ayarları kullanır.</small><hr><p>Yalnızca işaretli alanlar gönderilir. Her seferinde tek kombinasyon deneyin.</p><div id="rows"></div><button id="add">+ Parametre</button><p>JSON (elle de düzenlenebilir)</p><textarea id="json"></textarea><div class="head"><button id="send">Komutu gönder</button><button id="pause">Duraklat</button><button id="refresh">Durumu yenile</button></div><p id="result" role="status"></p><small>Sunucuya gönderim fiziksel hareket onayı değildir.</small><p>Entegrasyonun okuduğu son durum:</p><pre id="reported"></pre><hr><p><strong>V9 • APK chargeSwitch testi (AWS)</strong></p><p id="chargeInfo"></p><label for="chargeMap">Harita ID (mapId)</label><div class="line"><input id="chargeMap" type="number" min="0" max="2147483647" step="1" placeholder="Otomatik"><button id="chargeSend">İstasyona dön (test)</button></div><p id="chargeResult" role="status"></p><small>Boş bırakılırsa aktif harita sorgulanır, yoksa reported.mapId kullanılır; ikisi de bulunamazsa test komutu gönderilmez. Elle girilen ID yalnızca karşılaştırma testi içindir. cloudType=1 için bu test çalışmaz.</small><hr><p><strong>V5 • Shadow protokol analizi (120 sn)</strong></p><div class="head"><select id="interval"><option value="2">2 saniye</option><option value="1">1 saniye</option></select><button id="listenStart">Dinlemeyi başlat</button><button id="listenStop">Dinlemeyi durdur</button></div><div class="head"><button id="markPhone">Telefon komutu işareti</button><button id="markHA">HA komutu işareti</button><button id="markMove">Fiziksel hareket işareti</button></div><p id="listenStatus"></p><pre id="listenLast"></pre><small>Tam kayıt: /config/carvis_shadow_trace.jsonl (File editor). Yeni dinleme eski kaydı değiştirir.</small><hr><p><strong>V8 • AWS MQTT izin testi</strong></p><button id="mqttStart">MQTT dinle</button> <button id="mqttStop">MQTT durdur</button><p id="mqttStatus"></p><small>/config/carvis_mqtt_trace.jsonl</small><hr><p><strong>V8 • TCL sunucu keşfi</strong></p><button id="discover">Sunucuları keşfet</button><pre id="discovery"></pre><small>/config/carvis_discovery.json</small><p>Bu oturumdaki denemeler:</p><pre id="history"></pre></section></ha-card>`;
  const q=id=>this.shadowRoot.getElementById(id); this.q=q; this.history=[];
  this._planSignature=null;
  const showCleanFields=()=>{const mode=q('cleanMode').value;q('cleanRegion').hidden=!['room','zone'].includes(mode);q('cleanPoint').hidden=mode!=='point';};
  this.showCleanFields=showCleanFields;
  q('cleanMode').onchange=()=>{q('cleanIds').value='';q('cleanTimes').value='1';q('cleanX').value='';q('cleanY').value='';q('cleanMap').value='';showCleanFields();q('cleanResult').textContent='Seçimi kaydet veya Temizliği başlat düğmesine bas.';};
  showCleanFields();
  q('cleanSave').onclick=()=>this.saveCleanPlan(false);
  q('cleanStart').onclick=()=>this.saveCleanPlan(true);
  q('mapRead').onclick=()=>this.readCurrentMap();
  q('chargeSend').onclick=()=>this.sendChargeTest();
  q('discover').onclick=()=>this.action('vacuum','send_command',{entity_id:this.config.entity,command:'carvis_discover'});
  q('mqttStart').onclick=()=>this.action('vacuum','send_command',{entity_id:this.config.entity,command:'carvis_mqtt_start'});q('mqttStop').onclick=()=>this.action('vacuum','send_command',{entity_id:this.config.entity,command:'carvis_mqtt_stop'});
  q('listenStart').onclick=()=>this.action('vacuum','send_command',{entity_id:this.config.entity,command:'carvis_listen_start',params:{interval:Number(q('interval').value)}});q('listenStop').onclick=()=>this.action('vacuum','send_command',{entity_id:this.config.entity,command:'carvis_listen_stop'});
  for(const [id,label] of [['markPhone','Telefon komutu'],['markHA','HA komutu'],['markMove','Fiziksel hareket']]) q(id).onclick=()=>this.action('vacuum','send_command',{entity_id:this.config.entity,command:'carvis_mark',params:{label}});
  q('gear').onclick=()=>q('panel').hidden=!q('panel').hidden;
  const add=(key='',value=0,checked=false)=>{const row=document.createElement('div');row.className='line';row.innerHTML='<input type="checkbox" aria-label="Dahil et"><input type="text" aria-label="Parametre"><input type="number" aria-label="Değer"><button>×</button>';const [cb,k,v,b]=row.children;cb.checked=checked;k.value=key;v.value=value;row.oninput=()=>this.sync();b.onclick=()=>{row.remove();this.sync()};q('rows').append(row);this.sync()};
  [['cleanMode',7,true],['currentStatus',1,true],['pauseSwitch',0,true],['fanMode',1,false],['cleaningMode',0,false],['suctionStrength',1,false]].forEach(x=>add(...x));q('add').onclick=()=>add();q('send').onclick=()=>this.send();q('pause').onclick=()=>this.action('vacuum','pause',{entity_id:this.config.entity});q('refresh').onclick=()=>this.action('homeassistant','update_entity',{entity_id:this.config.entity});this.update();}
  sync(){const obj=Object.create(null);for(const r of this.q('rows').children){const [c,k,v]=r.children;if(c.checked&&k.value.trim()&&v.value!=='')obj[k.value.trim()]=Number(v.value)}this.q('json').value=JSON.stringify(obj,null,2)}
  async action(domain,service,data){try{await this._hass.callService(domain,service,data);this.q('result').textContent='Servis tamamlandı; fiziksel hareketi kontrol edin.';return true}catch(e){this.q('result').textContent='Hata: '+(e.message||String(e));return false}}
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
  update(){if(!this.q||!this._hass)return;const s=this._hass.states[this.config.entity];const r=s?.attributes?.carvis_test_reported||{};const m=s?.attributes?.carvis_map;const qMap=this.q;const sourceLabels={current_map:'Aktif harita (TCL API)',reported:'Cihazın bildirdiği harita',manual:'Manuel temizlik haritası',v11_fallback:'V11 yedek değer (1)',manual_test:'Manuel istasyon testi',current_map_test:'Aktif harita testi',reported_test:'Bildirilen harita testi'};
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



// V3: attach to the actual vacuum control row, inside its shadow root.
(() => {
 if (window.__carvisV7GearInstalled) return;
 window.__carvisV7GearInstalled = true;
 let current, currentId, gear, panel;
 function* walk(root){for(const e of root.querySelectorAll('*')){yield e;if(e.shadowRoot)yield* walk(e.shadowRoot);}}
 function clear(){gear?.remove();panel?.remove();current=currentId=gear=panel=null;}
 function scan(){
  const hass=document.querySelector('home-assistant')?.hass;
  if(!hass?.states){clear();return;}
  const urlId=new URLSearchParams(location.search).get('more-info-entity-id');
  const all=[...walk(document)];
  const visible=all.filter(e=>e.localName==='more-info-vacuum' && e.getClientRects().length);
  const isCarvis=id=>typeof id==='string'&&id.startsWith('vacuum.')&&hass.states[id]?.attributes?.carvis_backend_version==='12';
  let vacuum, id;
  for(const element of visible){
    const ids=[element.stateObj?.entity_id,element._stateObj?.entity_id,element.entityId,element._entityId].filter(v=>typeof v==='string'&&v.startsWith('vacuum.'));
    // Never fall back to an unrelated TCL device if this dialog names another robot.
    const candidate=ids.length?ids[0]:(visible.length===1?urlId:null);
    if(isCarvis(candidate)){vacuum=element;id=candidate;break;}
  }
  if(!vacuum){clear();return;}
  if(current===vacuum && currentId===id && gear?.isConnected){if(panel)panel.hass=hass;return;}
  clear();
  const root=vacuum.shadowRoot||vacuum;
  const nodes=[...walk(root)];
  const buttons=nodes.filter(e=>['ha-icon-button','ha-button','mwc-icon-button','button','ha-control-button'].includes(e.localName)&&e.getClientRects().length);
  const locate=buttons.find(e=>/locate|map-marker|konum|bul/i.test([e.getAttribute('label'),e.getAttribute('title'),e.getAttribute('aria-label'),e.getAttribute('icon'),e.icon,e.innerHTML].join(' ')));
  const row=locate?.parentElement || buttons.map(b=>b.parentElement).find(r=>r && buttons.filter(b=>b.parentElement===r).length>=4);
  if(!row){console.debug('Carvis V3: control row not found',buttons);return;}
  for (const old of nodes.filter(e=>e.matches('button[aria-label="Komut testi"]'))) old.remove();
  current=vacuum;currentId=id;
  gear=document.createElement('button');gear.type='button';gear.title='Komut testi';gear.setAttribute('aria-label','Komut testi');
  const ref=locate||buttons.find(b=>b.parentElement===row);const rect=ref.getBoundingClientRect();
  gear.style.cssText=`display:inline-flex;align-items:center;justify-content:center;flex:none;width:${rect.width||40}px;height:${rect.height||40}px;border:0;border-radius:12px;background:var(--secondary-background-color);color:var(--primary-text-color);cursor:pointer;padding:0`;
  const icon=document.createElement('ha-icon');icon.setAttribute('icon','mdi:cog');icon.style.setProperty('--mdc-icon-size','20px');gear.append(icon);row.append(gear);
  gear.onclick=()=>{if(panel){panel.remove();panel=null;return;}panel=document.createElement('carvis-test-card');panel.setConfig({entity:id});panel.hass=document.querySelector('home-assistant')?.hass||hass;panel.style.cssText='display:block;width:100%;max-height:45vh;overflow:auto;box-sizing:border-box';root.append(panel);panel.shadowRoot.getElementById('panel').hidden=false;panel.shadowRoot.querySelector('.head').style.display='none';};
 }
 setInterval(()=>{try{scan()}catch(e){console.warn('Carvis V3',e)}},1000);
 console.info('Carvis V12 loaded');
})();
