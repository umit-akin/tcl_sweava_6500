// Lightweight DOM simulation: verify V12 device routing, not the HA frontend.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = fs.readFileSync(path.join(__dirname,'../www/carvis-test-card.js'),'utf8');
const elements = new Map();
const items = [];
let scan;
const location = {search:''};
const hass={states:{
    'vacuum.test_one':{attributes:{carvis_backend_version:'12'}},
    'vacuum.test_two':{attributes:{carvis_backend_version:'12'}},
    'vacuum.other_brand':{attributes:{}}
}};
function elem(localName){
    return {
        localName, attributes:{}, isConnected:true, innerHTML:'',
        style:{setProperty(){}}, children:[],
        getAttribute(k){return this.attributes[k]||'';},
        setAttribute(k,v){this.attributes[k]=v;},
        getClientRects(){return this.isConnected?[{}]:[];},
        getBoundingClientRect(){return {width:40,height:40};},
        append(node){node.parentElement=this;this.children.push(node);},
        matches(query){return query==='button[aria-label="Komut testi"]' &&
            this.localName==='button'&&this.attributes['aria-label']==='Komut testi';},
        remove(){this.isConnected=false;
            if(this.parentElement)this.parentElement.children=this.parentElement.children.filter(x=>x!==this);}
    };
}
function makeVacuum(id){
    const el=elem('more-info-vacuum');
    el.stateObj=id?{entity_id:id}:undefined;
    const row=elem('div'), locate=elem('button'); locate.setAttribute('title','locate');
    row.append(locate);
    el.shadowRoot={querySelectorAll(){return row.children;}};
    return {el,row};
}
const document={
    querySelector(s){return s==='home-assistant'?{hass}:null;},
    querySelectorAll(){return items.map(x=>x.el);},
    createElement:elem
};
vm.runInNewContext(source,{
    document,location,window:{},HTMLElement:class{},
    customElements:{get:n=>elements.get(n),define:(n,c)=>elements.set(n,c)},
    URLSearchParams,
    setInterval:fn=>{scan=fn;},
    console:{info(){},warn(...args){throw new Error(args.join(' '));},debug(){}}
});
const gearCount=vac=>vac.row.children.filter(e=>e.attributes['aria-label']==='Komut testi').length;
const a=makeVacuum('vacuum.test_one'), b=makeVacuum('vacuum.other_brand');
items.push(a);scan();assert.equal(gearCount(a),1);
scan();assert.equal(gearCount(a),1);
items.splice(0,1,b);location.search='?more-info-entity-id=vacuum.test_one';
scan();assert.equal(gearCount(a),0);assert.equal(gearCount(b),0); // URL cannot override actual foreign entity
items.splice(0,1,a);a.el.stateObj={entity_id:'vacuum.test_two'};scan();
assert.equal(gearCount(a),1); // other supported robot also receives gear
a.el.stateObj=undefined;scan();assert.equal(gearCount(a),1); // no explicit id: valid URL fallback
location.search='?more-info-entity-id=vacuum.other_brand';scan();assert.equal(gearCount(a),0);
items.splice(0);scan();
console.log('Frontend device routing simulation passed.');
