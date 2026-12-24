// Original drawings for the Sweeva 6500, its station and its consumables. No TCL artwork or logo.
const CARVIS_ART=(()=>{
  const pleats=Array.from({length:15},(_,i)=>`<path d="M20 ${17+i*4.6}h40" stroke="#c3ccd3" stroke-width="1.5"/>`).join('');
  const arm=a=>`<g transform="rotate(${a})"><path d="M-3 0L-4.5-19h9L3 0Z" fill="#2b3036"/><path d="M-4.5-19L-7-37M-2-19L-3-39M1-19V-39.5M3.5-19L5-38.5M4.5-19L8-36" stroke="#59626b" stroke-width="1.5" stroke-linecap="round"/></g>`;
  const blades=[0,1,2,3].map(i=>`<path d="M${17+i*22} 27l19 4v7l-19-4Z" fill="#3b4249"/><path d="M${17+i*22} 53l19-4v-7l-19 4Z" fill="#30363c"/>`).join('');
  // Top view, front facing up; drawn in a 100 x 100 box around 0,0.
  const robot=`<defs>
      <radialGradient id="rb" cx=".36" cy=".26" r=".9"><stop offset="0" stop-color="#5a6067"/><stop offset=".5" stop-color="#33383d"/><stop offset="1" stop-color="#1b1e21"/></radialGradient>
      <radialGradient id="rt" cx=".4" cy=".32" r=".8"><stop offset="0" stop-color="#666d74"/><stop offset="1" stop-color="#25292d"/></radialGradient>
    </defs>
    <g class="brush" transform="translate(31 -33)"><g class="spin"><path d="M0 0V-19M0 0L16.5 9.5M0 0L-16.5 9.5" stroke="#8b949c" stroke-width="2.6" stroke-linecap="round"/></g></g>
    <circle r="47" fill="#101214"/><circle r="44.5" fill="url(#rb)"/>
    <path d="M-43-13A45 45 0 0 1 43-13" fill="none" stroke="#6d757d" stroke-width="2" stroke-linecap="round"/>
    <circle r="40" fill="none" stroke="#fff" stroke-opacity=".08"/>
    <circle cy="-4" r="17.5" fill="#0d0f11"/><circle cy="-4" r="15" fill="url(#rt)"/><circle cy="-4" r="10.5" fill="none" stroke="#fff" stroke-opacity=".13"/>
    <rect x="-12" y="21" width="24" height="12" rx="6" fill="#08090a"/>
    <g fill="none" stroke="#5cb8ff" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M-8 25.2a3 3 0 1 0 4 0M-6 23.8v3.2"/><path d="M3 27.2l3-2.7 3 2.7M4 26.8v3.2h4v-3.2"/></g>`;
  // Station seen from above; the ramp faces down.
  const dock=`<path d="M-24 12h48l5 30a5 5 0 0 1-5 5h-48a5 5 0 0 1-5-5Z" fill="#565e66"/><path d="M-16 25h32M-17 33h34" stroke="#7d868e" stroke-width="2" stroke-linecap="round"/>
    <rect x="-33" y="-45" width="66" height="62" rx="17" fill="#15181b"/><rect x="-28" y="-41" width="56" height="50" rx="14" fill="#30353a"/>
    <path d="M4-31l-13 18h9l-4 14 14-19h-9Z" fill="#3ddc97"/>`;
  const hero=`<svg viewBox="0 0 176 150" role="img" aria-label="Robot süpürge ve şarj istasyonu">
    <defs>
      <linearGradient id="ha" x2="1"><stop offset="0" stop-color="#24282c"/><stop offset=".55" stop-color="#41474d"/><stop offset="1" stop-color="#1c1f22"/></linearGradient>
      <linearGradient id="hb" y2="1"><stop offset="0" stop-color="#5d646b"/><stop offset="1" stop-color="#363b40"/></linearGradient>
      <radialGradient id="hc" cx=".35" cy=".2" r="1"><stop offset="0" stop-color="#626970"/><stop offset=".6" stop-color="#34393e"/><stop offset="1" stop-color="#1d2023"/></radialGradient>
    </defs>
    <ellipse cx="88" cy="137" rx="80" ry="10" fill="#0b1a26" opacity=".14"/>
    <path d="M17 24h66l-3 108a5 5 0 0 1-5 5H25a5 5 0 0 1-5-5Z" fill="url(#ha)"/>
    <path d="M14 21q0-13 15-13h42q15 0 15 13v2q0 5-7 5H21q-7 0-7-5Z" fill="url(#hb)"/>
    <path d="M19 74h62" stroke="#0e1012" stroke-width="1.5"/><path d="M37 96h43l-1 37H37Z" fill="#0c0e10"/>
    <rect class="led" x="40" y="66" width="20" height="3" rx="1.5"/>
    <g class="unit"><path d="M58 113v9c0 11 24 19 53 19s53-8 53-19v-9Z" fill="#121416"/>
      <ellipse cx="111" cy="112" rx="53" ry="20" fill="#0f1113"/><ellipse cx="111" cy="110.5" rx="51" ry="18.5" fill="url(#hc)"/>
      <path d="M68 124v7M154 124v7" stroke="#3d444a" stroke-width="3" stroke-linecap="round"/>
      <path d="M93 98v7c0 4 8 7 18 7s18-3 18-7v-7Z" fill="#17191c"/><ellipse cx="111" cy="98" rx="18" ry="6.5" fill="#4b5259"/>
      <ellipse class="eye" cx="111" cy="120.5" rx="9" ry="2.6"/></g></svg>`;
  return {robot,dock,hero,
    main:`<svg viewBox="0 0 120 80" aria-hidden="true"><path d="M4 40l7-7h98l7 7-7 7H11Z" fill="#15181b"/><rect x="12" y="29" width="96" height="22" rx="9" fill="#23282c"/>${blades}<path d="M15 32Q60 52 105 32M15 48Q60 28 105 48" fill="none" stroke="#6b757e" stroke-width="2" stroke-dasharray="1.5 2.5"/></svg>`,
    side:`<svg viewBox="-44 -44 88 80" aria-hidden="true">${[0,120,240].map(arm).join('')}<circle r="8.5" fill="#15181b"/><circle r="4" fill="#525b64"/></svg>`,
    filter:`<svg viewBox="0 0 80 100" aria-hidden="true"><path d="M33 9V4h14v5" fill="none" stroke="#b4bec6" stroke-width="3"/><rect x="13" y="9" width="54" height="83" rx="4" fill="#dfe5e9" stroke="#aeb9c1" stroke-width="1.5"/><rect x="18" y="14" width="44" height="73" fill="#fbfcfd"/>${pleats}</svg>`};
})();
const CARVIS_STATES={cleaning:'Temizliyor',returning:'İstasyona dönüyor',docked:'İstasyonda',paused:'Duraklatıldı',idle:'Bekliyor',error:'Hata var'};
const CARVIS_PARTS=[['main','Ana fırça'],['side','Yan fırça'],['filter','Filtre']];

// Distances along the path, so drawing and the robot position always agree.
function carvisTrack(points){
  const at=[0];
  for(let i=1;i<points.length;i++)at.push(at[i-1]+Math.hypot(points[i][0]-points[i-1][0],points[i][1]-points[i-1][1]));
  return {points,at,length:at[at.length-1]||0};
}
function carvisPosition(track,distance){
  const {points,at}=track;
  if(points.length<2)return {x:points[0][0],y:points[0][1],heading:0};
  let low=1,high=points.length-1;
  while(low<high){const mid=(low+high)>>1;if(at[mid]<distance)low=mid+1;else high=mid;}
  const [ax,ay]=points[low-1],[bx,by]=points[low],step=at[low]-at[low-1];
  const t=step?Math.max(0,Math.min(1,(distance-at[low-1])/step)):1;
  return {x:ax+(bx-ax)*t,y:ay+(by-ay)*t,heading:Math.atan2(by-ay,bx-ax)*180/Math.PI+90};
}

// Active-map viewer: vector plan and path, with the PNG image entity as fallback.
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
        .top,.meta{display:flex;justify-content:space-between;gap:12px;align-items:center;flex-wrap:wrap}
        h3{font-family:inherit;line-height:1.3;font-size:17px;font-weight:600;margin:0}
        button{appearance:none;border:0;border-radius:9px;padding:10px 14px;background:var(--primary-color,#168a84);color:var(--text-primary-color,#fff);font:inherit;font-weight:600;cursor:pointer}
        button:disabled{opacity:.5;cursor:default}
        .map{display:grid;place-items:center;min-height:170px;margin:13px 0 10px;border:1px solid var(--divider-color);border-radius:12px;background:var(--secondary-background-color);overflow:hidden}
        .stage{position:relative;max-width:100%}
        img{width:100%;height:100%;object-fit:contain;image-rendering:pixelated;display:block}
        #plan{display:block;width:100%;height:100%;overflow:visible}
        #plan .wall{fill:#34424f;stroke:#34424f;stroke-width:.55;stroke-linejoin:round}
        #plan .floor{fill:#dbe2e8;stroke:#dbe2e8}
        #plan .room{stroke-width:1;stroke-linejoin:round}
        #plan .swath,#plan .line{fill:none;stroke:#fff;stroke-linecap:round;stroke-linejoin:round}
        #plan .swath{stroke-opacity:.38}
        #plan .line{stroke-opacity:.95}
        .spin{animation:carvis-spin .7s linear infinite;animation-play-state:paused}
        .moving .spin{animation-play-state:running}
        @keyframes carvis-spin{to{transform:rotate(360deg)}}
        .hero{display:flex;align-items:center;gap:16px;margin-top:12px}
        .hero svg{width:128px;flex:none}
        .hero .led{fill:#e9f3ff}
        .hero .eye{fill:#46525d}
        .hero.docked .led{fill:#3ddc97}
        .hero.moving .eye{fill:#5cb8ff}
        .hero.error .eye,.hero.error .led{fill:#ff6b5e}
        .hero.moving .unit{animation:carvis-roam 3.2s ease-in-out infinite}
        @keyframes carvis-roam{50%{transform:translateX(9px)}}
        #state{font-size:18px;font-weight:600}
        .parts{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin-top:14px}
        .part{border:1px solid var(--divider-color);border-radius:12px;padding:10px 8px;text-align:center;font-size:12px;line-height:1.5}
        .part svg{height:52px;max-width:100%}
        .part b{display:block;font-size:15px}
        .bar{height:5px;border-radius:3px;background:var(--divider-color);overflow:hidden;margin-top:6px}
        .bar i{display:block;height:100%;background:#2fa37c}
        .part.low .bar i{background:#d9822b}
        .part.worn .bar i{background:#d64545}
        @media (prefers-reduced-motion:reduce){.spin,.hero.moving .unit{animation:none}}
        .labels{position:absolute;inset:0;pointer-events:none}
        .label{position:absolute;transform:translate(-50%,-50%);max-width:34%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;padding:1px 6px;border-radius:7px;background:#ffffffd9;color:#1d2b36;font-size:12px;font-weight:600;line-height:1.45}
        .label.unnamed{opacity:.75;font-weight:400}
        .editor{margin-top:12px;display:grid;gap:8px}
        .editor label{display:grid;grid-template-columns:11px 44px 1fr;gap:8px;align-items:center;font-size:13px}
        .editor input{min-width:0;font:inherit;color:var(--primary-text-color);background:var(--secondary-background-color);border:1px solid var(--divider-color);border-radius:8px;padding:8px}
        .actions{display:flex;gap:8px;flex-wrap:wrap}
        button.plain{background:var(--secondary-background-color);color:var(--primary-text-color)}
        #edit{margin-top:10px}
        .placeholder{padding:24px;text-align:center;color:var(--secondary-text-color);font-size:13px;line-height:1.5}
        [hidden]{display:none!important}
        .meta{font-size:12px;color:var(--secondary-text-color);line-height:1.6}
        .rooms{display:flex;gap:5px 10px;flex-wrap:wrap;margin-top:10px}
        .room{display:flex;gap:5px;align-items:center;font-size:12px}
        .swatch{width:11px;height:11px;display:inline-block;border:1px solid #7f8a9060;border-radius:3px}
        #status{font-size:13px;margin:9px 0 0;min-height:1em;line-height:1.4;color:var(--secondary-text-color);overflow-wrap:anywhere}
      </style>
      <ha-card class="${config.embedded?'embedded':''}">
        <div class="top"><h3>Carvis haritası</h3><div class="actions"><button id="replay" type="button" class="plain" hidden>Rotayı oynat</button><button id="refresh" type="button">Haritayı yenile</button></div></div>
        <div id="hero" class="hero">${CARVIS_ART.hero}<div><div id="state"></div><div id="battery" class="meta"></div></div></div>
        <div id="status" role="status">Harita henüz okunmadı.</div>
        <div class="map"><div id="stage" class="stage" hidden><img id="picture" alt="Carvis aktif kat haritası ve tespit edilen şarj istasyonu" hidden><svg id="plan" role="img" aria-label="Kat haritası, robot ve temizlik rotası" style="display:none"></svg><div id="labels" class="labels"></div></div><div id="placeholder" class="placeholder">Haritayı yenile düğmesiyle mevcut haritayı oku.</div></div>
        <div class="meta"><span id="dimensions"></span><span id="updated"></span></div>
        <div id="rooms" class="rooms"></div>
        <button id="edit" type="button" class="plain" hidden>Oda adlarını düzenle</button>
        <form id="editor" class="editor" hidden>
          <div id="fields" class="editor"></div>
          <div class="actions"><button id="save" type="submit">Kaydet</button><button id="cancel" type="button" class="plain">Vazgeç</button></div>
          <div id="editStatus" class="meta" role="status"></div>
        </form>
        <div id="dock" class="meta"></div>
        <div id="parts" class="parts">${CARVIS_PARTS.map(([key,label])=>`<div class="part" id="part-${key}" hidden>${CARVIS_ART[key]}<div>${label}</div><b id="left-${key}"></b><div class="bar"><i id="bar-${key}"></i></div></div>`).join('')}</div>
      </ha-card>`;
    this.q=id=>this.shadowRoot.getElementById(id);
    this.q('refresh').onclick=()=>this.refresh();
    this.q('picture').onload=()=>{if(!this._imageSrc)return;this.showPicture(true);};
    this.q('picture').onerror=()=>{if(!this._imageSrc)return;this.showPicture(false);this.q('placeholder').textContent='Harita görseli alınamadı. Image varlığını kontrol edin ve yeniden deneyin.';};
    this._drop?.();
    this._scene=this._path=this._track=this._readAt=null;
    this.q('replay').onclick=()=>this.replay();
    this._edit=null;
    this.q('edit').onclick=()=>this.startEdit();
    this.q('cancel').onclick=()=>this.closeEdit();
    this.q('editor').onsubmit=event=>{event.preventDefault();this.saveNames();};
    this.update();
  }
  set hass(value){this._hass=value;this.update();}
  showPicture(visible){
    this.q('picture').hidden=!visible||!!this._scene;
    this.q('stage').hidden=!visible&&!this._scene;
    this.q('placeholder').hidden=visible||!!this._scene;
  }
  connectedCallback(){if(this.q)this.update();}
  disconnectedCallback(){this._drop?.();cancelAnimationFrame(this._frame);this._run=null;}
  // Geometry arrives over a subscription, so it is never stored in entity states.
  subscribe(key){
    const connection=this._hass?.connection;
    if(!connection?.subscribeMessage||!this.isConnected)return;
    // A reloaded integration starts without a map; the old subscription stays silent then.
    const stale=this._scene&&this._hass.states[this.config.entity]?.attributes?.carvis_map_visual?.status==='not_read';
    if(this._drop&&!stale&&(!key||key===this._scene?.key))return;
    if(this._tried&&Date.now()-this._tried<5000)return;
    this._tried=Date.now();
    this._drop?.();
    let open=true,stop=null;
    this._drop=()=>{open=false;this._drop=null;stop?.();};
    connection.subscribeMessage(message=>{if(open)this.receive(message);},{type:'tcl_sweeva/map/subscribe',entity_id:this.config.entity})
      .then(unsubscribe=>{stop=()=>Promise.resolve(unsubscribe()).catch(()=>{});if(!open)stop();})
      .catch(()=>{if(open)this._drop=null;});
  }
  // An update leaves out a plan the card already has and sends only the new path points.
  receive({key,scene,path,live,read_at:readAt}){
    const old=this._scene,before=this._track,known=path?.from||0;
    if((scene===undefined&&old?.key!==key)||known>(this._path?.points.length||0)){this._drop?.();return;}
    if(scene===undefined)scene=old;
    else{
      this._scene=scene?{...scene,key}:null;
      if(old&&!scene)this._imageSrc=undefined;  // update() then shows the image or the hint again
      if(scene)this.drawPlan();
    }
    const all=known?this._path.points.slice(0,known).concat(path.points):path?.points||[];
    this._path=path?{status:path.status,points:all}:null;this._live=live;this._readAt=readAt;
    const points=scene&&path?.status==='ok'?all:[];
    this._track=points.length?carvisTrack(points):null;
    if(scene){
      const d=points.length?'M'+points.map(p=>p.join(' ')).join('L'):'';
      this._swath.setAttribute('d',d);this._line.setAttribute('d',d);
      // Room or wall changes keep the motion; only a new coordinate frame or another path ends it.
      const n=before?.points.length||0,sameFrame=JSON.stringify(old?.frame)===JSON.stringify(scene.frame);
      const continues=sameFrame&&n>0&&points.length>=n&&before.points[n-1].join()===points[n-1].join();
      if(continues&&points.length>n)this.travel(this._run?Math.min(this._at,before.length):before.length,9000);
      else if(continues&&this._run)this.place(this._at);
      else{cancelAnimationFrame(this._frame);this._run=null;this.place(this._track?.length||0);}
    }
    this.update();
  }
  drawPlan(){
    const s=this._scene,plan=this.q('plan'),NS='http://www.w3.org/2000/svg';
    const make=(name,attrs,parent=plan)=>{const el=document.createElementNS(NS,name);for(const k in attrs)el.setAttribute(k,attrs[k]);parent.append(el);return el;};
    plan.replaceChildren();
    plan.setAttribute('viewBox',s.view.join(' '));
    const defs=make('defs',{});
    const wood=make('pattern',{id:'wood',width:30,height:7,patternUnits:'userSpaceOnUse'},defs);
    make('path',{d:'M0 0H30M0 3.5H30M8 0V3.5M23 3.5V7',stroke:'#fff','stroke-width':.2,'stroke-opacity':.32,fill:'none'},wood);
    make('path',{class:'floor',d:s.floor,'fill-rule':'evenodd'});
    for(const room of s.rooms)make('path',{class:'room',d:room.d,fill:room.color,stroke:room.color,'fill-rule':'evenodd'});
    for(const room of s.rooms)make('path',{d:room.d,fill:'url(#wood)','fill-rule':'evenodd'});
    // Real size when large enough: a 35 cm robot with a brush track of about 18 cm.
    const metre=s.resolution>0?1/s.resolution:20,smallest=Math.max(s.view[2],s.view[3])*.06;
    this._size=Math.max(.35*metre,smallest);
    this._swath=make('path',{class:'swath','stroke-width':.18*metre});
    this._line=make('path',{class:'line','stroke-width':Math.max(.35,smallest*.06)});
    make('path',{class:'wall',d:s.walls,'fill-rule':'evenodd'});
    if(s.dock){
      const g=make('g',{transform:`translate(${s.dock.x} ${s.dock.y}) rotate(${s.dock.rotation}) scale(${this._size/100})`});
      g.innerHTML=CARVIS_ART.dock;
    }
    this._robot=make('g',{});this._robot.innerHTML=CARVIS_ART.robot;
  }
  place(distance){
    if(!this._scene)return;
    this._at=distance;
    const total=this._track?.length||0,dash=`${distance} ${total+1}`;
    for(const el of [this._swath,this._line])el.setAttribute('stroke-dasharray',dash);
    const dock=this._scene.dock,docked=this._hass?.states[this.config.entity]?.state==='docked'&&!this._run;
    let spot=null;
    if(docked&&dock){
      const a=dock.rotation*Math.PI/180,step=this._size*.62;
      spot={x:dock.x-Math.sin(a)*step,y:dock.y+Math.cos(a)*step,heading:dock.rotation+180};
    }else if(!docked&&this._track)spot=carvisPosition(this._track,distance);
    this._robot.style.display=spot?'':'none';
    if(spot)this._robot.setAttribute('transform',`translate(${spot.x} ${spot.y}) rotate(${spot.heading}) scale(${this._size/100})`);
  }
  travel(from,duration,replay=false){
    cancelAnimationFrame(this._frame);
    const to=this._track.length;
    if(typeof matchMedia==='function'&&matchMedia('(prefers-reduced-motion:reduce)').matches){this._run=null;this.place(to);return;}
    const run=this._run={replay},start=performance.now();
    const step=now=>{
      if(this._run!==run||!this._track)return;
      const t=Math.max(0,Math.min(1,(now-start)/duration));
      if(t===1)this._run=null;
      this.place(from+(this._track.length-from)*t);
      if(t<1)this._frame=requestAnimationFrame(step);else this.update();
    };
    this._frame=requestAnimationFrame(step);
  }
  replay(){
    if(!this._scene||!(this._track?.length>0))return;
    this.travel(0,Math.max(5000,Math.min(25000,this._track.length*12)),true);this.update();
  }
  updateRobot(state){
    const q=this.q,key=state?.state,moving=key==='cleaning'||key==='returning',battery=state?.attributes?.carvis_test_reported?.battery;
    q('hero').className='hero '+(moving?'moving':key==='docked'||key==='error'?key:'');
    q('state').textContent=CARVIS_STATES[key]||'Durum bilinmiyor';
    q('battery').textContent=typeof battery==='number'?'Pil %'+battery:'';
    const left=state?.attributes?.carvis_consumables;
    for(const [part] of CARVIS_PARTS){
      const value=left?.[part],known=typeof value==='number';
      q('part-'+part).hidden=!known;
      if(!known)continue;
      q('part-'+part).className='part '+(value<=5?'worn':value<=20?'low':'');
      q('left-'+part).textContent='%'+value;
      q('bar-'+part).style.width=value+'%';
    }
  }
  pathText(){
    const path=this._path;
    if(!this._scene||!path)return '';
    if(path.status==='ok'){
      const metres=Math.round((this._track?.length||0)*(this._scene.resolution||0));
      return (this._live?'Rota izleniyor':'Son bildirilen rota')+(metres?' · yaklaşık '+metres+' m':'');
    }
    if(path.status==='empty')return 'TCL bu harita için rota göndermedi.';
    if(path.status==='outside_map'||path.status==='unsupported_format')return 'Rota verisi haritayla eşleşmedi, çizilmedi.';
    return '';
  }
  validRooms(){
    const visual=this._hass?.states[this.config.entity]?.attributes?.carvis_map_visual;
    if(visual?.status!=='ok'||!Array.isArray(visual.rooms))return [];
    return visual.rooms.filter(r=>Number.isInteger(r?.id)&&r.id>=1&&r.id<=64&&/^#[0-9a-f]{6}$/i.test(r.color));
  }
  swatch(color){
    const el=document.createElement('i');el.className='swatch';el.style.backgroundColor=color;return el;
  }
  // The saved name of a room whose position or size no longer matches; shown only for confirmation.
  oldName(room){return typeof room.old_name==='string'?room.old_name:'';}
  // Whether the numbers still mean the rooms the open form was filled for.
  sameRooms(edit,visual,rooms){
    if(edit.mapId!==visual.mapId||rooms.length!==edit.rooms.length)return false;
    return rooms.every(room=>{
      const old=edit.rooms.find(r=>r.id===room.id);
      if(!old||(old.name||'')!==(room.name||'')||this.oldName(old)!==this.oldName(room))return false;
      const [a,b]=[old.center,room.center];
      return !Array.isArray(a)||!Array.isArray(b)||Math.hypot(a[0]-b[0],a[1]-b[1])<=1;
    });
  }
  startEdit(){
    const rooms=this.validRooms();
    if(!rooms.length)return;
    this._serviceError=null;
    const inputs=new Map();
    this.q('fields').replaceChildren();
    for(const room of rooms){
      const row=document.createElement('label'),id=document.createElement('span'),input=document.createElement('input');
      id.textContent='ID '+room.id;
      input.type='text';input.maxLength=40;input.placeholder='Örn. Salon';input.value=room.name||this.oldName(room);
      row.append(this.swatch(room.color),id,input);this.q('fields').append(row);inputs.set(room.id,input);
    }
    this._edit={mapId:this._hass.states[this.config.entity].attributes.carvis_map_visual.mapId,rooms,inputs};
    this.q('editStatus').textContent=(rooms.some(r=>this.oldName(r))?'Oda düzeni değişmiş. Eski adların doğru odada olduğunu kontrol edip kaydedin. ':'')+'Boş bırakılan odanın adı silinir.';
    this.update();
  }
  closeEdit(){this._edit=null;this.update();}
  async saveNames(){
    const edit=this._edit;
    if(!edit||this._saving||!this._hass)return;
    const names={},seen=new Set();
    for(const [id,input] of edit.inputs){
      const name=input.value.trim().replace(/\s+/g,' '),key=name.toLocaleLowerCase('tr');
      if(name&&seen.has(key)){this.q('editStatus').textContent='Aynı ad iki odaya verilemez: '+name;return;}
      if(name)seen.add(key);
      names[id]=name;
    }
    this._saving=true;this.q('save').disabled=true;this.q('editStatus').textContent='Kaydediliyor…';
    try{
      await this._hass.callService('vacuum','send_command',{entity_id:this.config.entity,command:'carvis_room_names',params:{mapId:edit.mapId,names}});
      if(this._edit===edit)this._edit=null;
    }catch(e){this.q('editStatus').textContent='Oda adları kaydedilemedi: '+(e.message||String(e));}
    finally{this._saving=false;this.q('save').disabled=false;this.update();}
  }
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
    this.updateRobot(s);
    this.subscribe(visual?.scene);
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
      this.showPicture(false);
      if(src&&!this._scene){q('placeholder').textContent='Harita görüntüleniyor…';q('picture').src=src;}
      else{q('picture').removeAttribute('src');}
    }
    if(!src)q('placeholder').textContent=reading?'TCL aktif haritası okunuyor…':ready?'Harita çözüldü; image varlığı henüz hazır değil.':'Haritayı yenile düğmesiyle mevcut haritayı oku.';
    q('dimensions').textContent=ready?visual.width+' × '+visual.height+' piksel'+(visual.resolution?' · '+Math.round(visual.resolution*100)+' cm/piksel':''):'';
    const readAt=Math.max(visual?.checked_at||0,this._readAt||0);
    q('updated').textContent=ready&&readAt?'Okuma: '+new Date(readAt*1000).toLocaleTimeString():'';
    q('dock').textContent=ready?(visual.dock==='drawn'?'Yeşil şimşekli simge: şarj istasyonu':visual.dock==='invalid_position'?'İstasyon koordinatı harita ile uyuşmadı.':'İstasyon konumu doğrulanmadı.')+(this.pathText()?' · '+this.pathText():''):'';
    const scene=this._scene;
    q('plan').style.display=scene?'':'none';
    q('replay').hidden=!scene||!(this._track?.length>0);
    q('replay').disabled=!!this._run?.replay||!!this._live;
    if(scene&&!this._run)this.place(this._track?.length||0);
    if(scene)this.showPicture(true);
    if(scene){
      const ratio=scene.view[2]/scene.view[3];
      q('stage').style.aspectRatio=String(ratio);
      q('stage').style.width='min(100%, '+Math.round((this.config.embedded?460:620)*ratio)+'px)';
      q('stage').className='stage'+(this._run||s?.state==='cleaning'?' moving':'');
    }else if(ready&&visual.width>0&&visual.height>0){
      // Size the frame like the image, so relative label positions match its pixels.
      const ratio=visual.width/visual.height;
      q('stage').style.aspectRatio=String(ratio);
      q('stage').style.width='min(100%, '+Math.round((this.config.embedded?380:460)*ratio)+'px)';
    }
    const rooms=this.validRooms();
    // A refresh may bring another map or room layout; never save old fields onto it.
    if(ready&&this._edit&&!this._saving&&!this.sameRooms(this._edit,visual,rooms)){
      this._edit=null;
      q('status').textContent=this._serviceError='Harita değişti, adlar kaydedilmedi. Oda adları formunu yeniden açın.';
    }
    q('editor').hidden=!this._edit;
    q('edit').hidden=!!this._edit||!rooms.length;
    const sig=JSON.stringify([rooms,scene?.key]);
    if(sig!==this._roomSignature){
      this._roomSignature=sig;q('rooms').replaceChildren();q('labels').replaceChildren();
      for(const item of rooms){
        const name=typeof item.name==='string'?item.name:'';
        const el=document.createElement('span');el.className='room';
        el.append(this.swatch(item.color),document.createTextNode(name?name+' (ID '+item.id+')':'ID '+item.id+(this.oldName(item)?' · onay bekleyen ad: '+this.oldName(item):'')));q('rooms').append(el);
        if(!Array.isArray(item.label)||item.label.length!==2||item.label.some(v=>typeof v!=='number'||!(v>=0&&v<=1)))continue;
        const label=document.createElement('span');label.className=name?'label':'label unnamed';
        label.textContent=name||String(item.id);
        let [x,y]=item.label;
        if(scene){x=(x*scene.width-scene.view[0])/scene.view[2];y=(y*scene.height-scene.view[1])/scene.view[3];}
        label.style.left=x*100+'%';label.style.top=y*100+'%';q('labels').append(label);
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
  const supported=id=>typeof id==='string'&&id.startsWith('vacuum.')&&['12','13','14'].includes(hass.states[id]?.attributes?.carvis_backend_version);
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
