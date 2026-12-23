// Mock frontend: map refresh is read-only, image URL is same-origin, room metadata is rendered.
'use strict';
const assert=require('node:assert/strict'), fs=require('node:fs'), path=require('node:path'), vm=require('node:vm');
const registry=new Map();
const document={createElement:()=>fakeNode(),createTextNode:v=>v};
function fakeNode(){
  return {children:[],style:{},hidden:false,textContent:'',disabled:false,
    append(...nodes){this.children.push(...nodes);},
    replaceChildren(){this.children=[];},
    removeAttribute(attr){delete this[attr];}
  };
}
vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../www/carvis-test-card.js'),'utf8'),{
  document,HTMLElement:class{},customElements:{get:n=>registry.get(n),define:(n,c)=>registry.set(n,c)},
  window:{},setInterval:()=>{},console:{info(){}},URLSearchParams
});
async function main(){
  const Card=registry.get('carvis-map-card');
  assert.ok(Card);
  const nodes=new Map();
  const card=new Card();
  card.q=id=>{if(!nodes.has(id))nodes.set(id,fakeNode());return nodes.get(id)};
  const config={entity:'vacuum.example'};
  card.config=config;
  const calls=[];
  const image={state:'2026-12-23T20:00:00+00:00',attributes:{entity_picture:'/api/image_proxy/image.example_map?token=example'}};
  const visual={status:'ok',width:12,height:23,rooms:[{id:1,color:'#aabbcc'}],dock:'drawn'};
  const states={'vacuum.example':{attributes:{carvis_map_visual:visual,carvis_map_image_entity:'image.example_map'}},'image.example_map':image};
  card.hass={states,callService:async(...args)=>{calls.push(args)}};
  assert.ok(card.q('picture').src.startsWith('/api/image_proxy/image.example_map?'));
  assert.equal(card.q('rooms').children.length,1);
  assert.match(card.q('dock').textContent,/şarj istasyonu/);
  await card.refresh();
  assert.equal(JSON.stringify(calls),JSON.stringify([['vacuum','send_command',{entity_id:'vacuum.example',command:'carvis_map_render'}]]));
  image.attributes.entity_picture='https://example.invalid/private.png';
  card.update();
  assert.equal(card.q('picture').src,undefined);
  image.attributes.entity_picture='/api/image_proxy/image.example_map?token=example';
  visual.status='unavailable';card.update();
  assert.equal(card.q('rooms').children.length,0);
  assert.equal(card.q('picture').hidden,true);
  assert.match(card.q('status').textContent,/Harita okunamadı/);
  console.log('V13-B frontend map refresh, image proxy and status tests passed.');
}
main().catch(e=>{console.error(e);process.exit(1)});
