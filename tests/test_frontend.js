'use strict';
const assert=require('node:assert/strict'), fs=require('node:fs'), path=require('node:path'),vm=require('node:vm');
const registry=new Map(), listeners=new Map(), calls=[];
let scan;
const hass={states:{'vacuum.carvis':{attributes:{carvis_backend_version:'13',carvis_map_visual:{status:'not_read'}}},'vacuum.other':{attributes:{}}}};
const style=()=>({setProperty(k,v,p=''){this[k]=v;this[k+'-priority']=p;},getPropertyValue(k){return this[k]||'';},getPropertyPriority(k){return this[k+'-priority']||'';},removeProperty(k){delete this[k];delete this[k+'-priority'];}});
function elem(localName){
 const node={localName,attributes:{},style:style(),children:[],isConnected:true,hidden:false,innerHTML:'',
  getAttribute(k){return this.attributes[k]||null;},setAttribute(k,v){this.attributes[k]=String(v);},hasAttribute(k){return k in this.attributes;},removeAttribute(k){delete this.attributes[k];},
  append(...ns){for(const n of ns){n.parentElement=this;n.isConnected=true;this.children.push(n);}},
  insertBefore(n,ref){n.parentElement=this;n.isConnected=true;this.children.splice(this.children.indexOf(ref),0,n);},
  remove(){this.isConnected=false;if(this.parentElement)this.parentElement.children=this.parentElement.children.filter(n=>n!==this);},
  getRootNode(){let n=this;while(n.parentElement)n=n.parentElement;return n;},
  querySelectorAll(){return this.children.flatMap(n=>[n,...n.querySelectorAll('*')]);},
  querySelector(q){return q==='.menu'?this.children.find(n=>n.className==='menu'):null;},
  getClientRects(){return this.isConnected&&!this.hidden&&this.style.display!=='none'?[this.getBoundingClientRect()]:[];},
  getBoundingClientRect(){return {x:600,y:110,left:600,right:648,top:110,bottom:158,width:48,height:this.className==='menu'?430:48};},
  matches(q){return this.localName==='button'&&(this.hasAttribute('data-carvis-control')||this.getAttribute('aria-label')==='Komut testi');},
  focus(){this.focused=true;},
  attachShadow(){const r=elem('shadow-root');Object.defineProperty(r,'innerHTML',{set(){const m=elem('div');m.className='menu';r.append(m);}});this.shadowRoot=r;return r;}
 };return node;
}
const body=elem('body');
const vacuum=elem('more-info-vacuum'), other=elem('more-info-vacuum');
vacuum.stateObj={entity_id:'vacuum.carvis'};other.stateObj={entity_id:'vacuum.other'};
body.append(vacuum);
vacuum.shadowRoot=elem('shadow-root');
other.shadowRoot=elem('shadow-root');
const row=elem('div'),locate=elem('button');locate.setAttribute('title','Locate');row.append(locate);vacuum.shadowRoot.append(row);
let panel;
const keys=['map','clean','find','mapInfo','probe','charge','command','shadow','mqtt','discovery'];
function makePanel(){
 const p=elem('carvis-test-card'),nodes={};
 for(const id of ['panel','sectionBar','sectionTitle','mapToggle','visualMap'])nodes[id]=elem('div');
 const sections=keys.map(k=>({dataset:{carvisSection:k},hidden:true}));
 p.setConfig=config=>{p.config=config;};
 p.q=id=>nodes[id];p.shadowRoot={querySelectorAll:()=>sections};p.update=()=>{};
 p.showSection=registry.get('carvis-test-card').prototype.showSection;
 Object.defineProperty(p,'hass',{set(v){p._hass=v;}});
 nodes.visualMap.refresh=()=>{calls.push('carvis_map_render');hass.states['vacuum.carvis'].attributes.carvis_map_visual={status:'ok'};};
 p.sections=sections;p.activeSection=null;panel=p;return p;
}
const doc={body,querySelector:s=>s==='home-assistant'?{hass}:null,querySelectorAll:()=>body.querySelectorAll('*'),
 createElement:n=>n==='carvis-test-card'?makePanel():elem(n),
 addEventListener(k,fn){listeners.set(k,fn);},removeEventListener(k,fn){if(listeners.get(k)===fn)listeners.delete(k);}};
const window={innerWidth:1440,innerHeight:920,addEventListener(){},removeEventListener(){}};
const ctx=vm.createContext({window,document:doc,HTMLElement:class{},customElements:{get:n=>registry.get(n),define:(n,c)=>registry.set(n,c)},URLSearchParams,location:{search:''},setInterval:fn=>scan=fn,console:{info(){},warn(...v){throw Error(v.join(' '));}}});
vm.runInContext(fs.readFileSync(path.join(__dirname,'../www/carvis-test-card.js'),'utf8'),ctx);
const control=kind=>row.children.find(n=>n.getAttribute('data-carvis-control')===kind);
const popup=()=>row.children.find(n=>n.hasAttribute('data-carvis-menu'))||vacuum.shadowRoot.querySelectorAll('*').find(n=>n.hasAttribute('data-carvis-menu'));
function choose(k){const m=popup();assert.ok(m);let btn=m.shadowRoot.querySelectorAll('*').find(n=>n.getAttribute('data-section')===k);assert.ok(btn);btn.onclick();}
const visible=()=>panel.sections.filter(s=>!s.hidden).map(s=>s.dataset.carvisSection);
scan();assert.ok(control('map'));assert.ok(control('menu'));assert.equal(locate.style.display,'none');
scan();assert.equal(row.children.filter(n=>n.hasAttribute('data-carvis-control')).length,2);
control('map').onclick();assert.deepEqual(visible(),['map']);assert.deepEqual(calls,['carvis_map_render']);assert.equal(panel.hidden,false);
control('menu').onclick();assert.ok(popup());assert.equal(popup().shadowRoot.querySelectorAll('*').filter(n=>n.getAttribute('role')==='menuitem').length,9);
choose('clean');assert.deepEqual(visible(),['clean']);assert.equal(popup(),undefined);assert.equal(calls.length,1);
control('menu').onclick();choose('mqtt');assert.deepEqual(visible(),['mqtt']);
control('menu').onclick();choose('find');assert.deepEqual(visible(),['find']);assert.equal(calls.length,1);
panel.showSection(null);assert.equal(panel.hidden,true);
control('map').onclick();assert.deepEqual(visible(),['map']);assert.equal(calls.length,1);
control('map').onclick();assert.equal(panel.hidden,true);
control('menu').onclick();assert.ok(popup());listeners.get('keydown')({key:'Escape',preventDefault(){},stopPropagation(){}});assert.equal(popup(),undefined);
control('menu').onclick();listeners.get('pointerdown')({composedPath:()=>[body]});assert.equal(popup(),undefined);
const right=vm.runInContext('carvisPopupPosition({left:600,right:648,top:110,bottom:158},258,430,1440,920)',ctx);
assert.equal(right.left,658);assert.equal(right.top,110);
const mobile=vm.runInContext('carvisPopupPosition({left:300,right:348,top:100,bottom:148},258,430,390,730)',ctx);
assert.ok(mobile.left>=8&&mobile.left+258<=390-8&&mobile.top>=8&&mobile.top+430<=730-8);
vacuum.stateObj={entity_id:'vacuum.other'};scan();assert.equal(control('menu'),undefined);assert.equal(locate.style.display,undefined);
vacuum.stateObj={entity_id:'vacuum.carvis'};hass.states['vacuum.carvis'].attributes={carvis_backend_version:'12'};scan();assert.equal(control('map'),undefined);assert.ok(control('menu'));assert.equal(locate.style.display,undefined);
console.log('DOM simulation: 9 grouped options, one section, map-only first read, no menu motion, right/mobile positions, cleanup, and V12 compatibility passed.');
