// Mock frontend: map refresh is read-only, image URL is same-origin, room metadata is rendered.
'use strict';
const assert=require('node:assert/strict'), fs=require('node:fs'), path=require('node:path'), vm=require('node:vm');
const registry=new Map();
const document={createElement:()=>fakeNode(),createElementNS:()=>fakeNode(),createTextNode:v=>v};
function fakeNode(){
  return {children:[],style:{},attrs:{},setAttribute(name,value){this.attrs[name]=String(value);},hidden:false,textContent:'',disabled:false,
    append(...nodes){this.children.push(...nodes);},
    replaceChildren(){this.children=[];},
    removeAttribute(attr){delete this[attr];}
  };
}
const ctx=vm.createContext({
  document,HTMLElement:class{},customElements:{get:n=>registry.get(n),define:(n,c)=>registry.set(n,c)},
  window:{},setInterval:()=>{},console:{info(){}},URLSearchParams
});
vm.runInContext(fs.readFileSync(path.join(__dirname,'../www/carvis-test-card.js'),'utf8'),ctx);
// Subscription, incremental updates, and the robot moving along the path.
async function scene(Card){
  let now=0,frame=null,reduced=false;
  Object.assign(ctx,{performance:{now:()=>now},requestAnimationFrame:f=>{frame=f;return 1;},cancelAnimationFrame:()=>{frame=null;},matchMedia:()=>({matches:reduced})});
  const advance=ms=>{now+=ms;const f=frame;frame=null;f?.(now);};
  const nodes=new Map(),card=new Card(),subs=[];
  let stopped=0;
  card.isConnected=true;
  card.q=id=>{if(!nodes.has(id))nodes.set(id,fakeNode());return nodes.get(id)};
  card.config={entity:'vacuum.example'};
  const visual={status:'ok',mapId:37,width:80,height:100,scene:'s-a',dock:'drawn',checked_at:1,rooms:[{id:1,color:'#aabbcc',label:[.5,.5],center:[1,1],old_name:'Salon'}]};
  const vacuum={state:'cleaning',attributes:{carvis_map_visual:visual}};
  const connection={subscribeMessage:async(callback,message)=>{subs.push({callback,message});return ()=>{stopped++;};}};
  const refreshHass=()=>{card.hass={states:{'vacuum.example':vacuum},connection,callService:async()=>{}};};
  refreshHass();
  await null;await null;
  assert.equal(JSON.stringify(subs.map(s=>s.message)),JSON.stringify([{type:'tcl_sweeva/map/subscribe',entity_id:'vacuum.example'}]));
  const send=message=>subs.at(-1).callback(message);
  const plan=(key,frame=[37])=>({key,frame,mapId:37,width:80,height:100,resolution:.05,view:[0,0,80,100],walls:'',floor:'',rooms:[{id:1,color:'#aabbcc',d:'M0 0Z'}],dock:{x:5,y:5,rotation:0}});
  const path=(from,...points)=>({status:'ok',from,points});
  send({key:'s-a',scene:plan('s-a'),path:path(0,[0,0],[10,0]),live:true,read_at:5});
  assert.equal(card._at,10);
  assert.equal(card.q('plan').style.display,'');
  assert.equal(card.q('replay').disabled,true);
  // New points only: the robot moves on from its last position.
  send({key:'s-a',path:path(2,[20,0]),live:true});
  assert.equal(card._track.length,20);
  assert.equal(card._at,10);
  advance(4500);assert.equal(card._at,15);
  // A changed wall redraws the plan without a jump.
  const line=card._line;
  send({key:'s-b',scene:plan('s-b'),path:path(3),live:true});
  assert.notEqual(card._line,line);
  assert.equal(card._at,15);
  assert.equal(card._line.attrs['stroke-dasharray'],'15 21');
  advance(4500);assert.equal(card._at,20);
  // New plan and new points together, then the end of the run.
  send({key:'s-c',scene:plan('s-c'),path:path(3,[30,0]),live:true});
  assert.equal(card._at,20);
  advance(4500);assert.equal(card._at,25);
  send({key:'s-c',path:path(4),live:false});
  assert.equal(card.q('replay').disabled,false);
  advance(4500);assert.equal(card._at,30);
  // Replay survives repeated messages and stops cleanly when the path disappears.
  card.replay();
  assert.equal(card.q('replay').disabled,true);
  advance(2500);assert.equal(card._at,15);
  send({key:'s-c',path:path(4),live:false});
  assert.equal(card._at,15);
  const late=frame;
  send({key:'s-c',path:{status:'empty',from:0,points:[]},live:false});
  assert.equal(card._run,null);
  assert.equal(card._robot.style.display,'none');
  assert.equal(card.q('replay').hidden,true);
  late(now+100);
  // Another coordinate frame places the robot directly.
  send({key:'s-c',path:path(0,[0,0],[10,0]),live:true});
  send({key:'s-d',scene:plan('s-d',[38]),path:path(0,[0,0],[10,0],[40,0]),live:true});
  assert.equal(card._at,40);
  reduced=true;
  send({key:'s-d',path:path(3,[50,0]),live:true});
  assert.equal(card._at,50);
  // A renumbered room offers its old name for confirmation only.
  visual.scene='s-d';refreshHass();
  assert.equal(subs.length,1);
  assert.deepEqual(card.q('rooms').children.map(r=>r.children[1]),['ID 1 · onay bekleyen ad: Salon']);
  assert.deepEqual(card.q('labels').children.map(l=>l.textContent),['1']);
  card.startEdit();
  assert.equal(card._edit.inputs.get(1).value,'Salon');
  assert.match(card.q('editStatus').textContent,/Oda düzeni değişmiş/);
  // Room numbers that move to other rooms close the form instead of saving old names there.
  // A slightly larger map and a label that jumps inside the same room keep it open.
  visual.width=81;visual.rooms=[{...visual.rooms[0],label:[.9,.5],center:[1.2,1]}];refreshHass();
  assert.notEqual(card._edit,null);
  visual.rooms=[{...visual.rooms[0],center:[4,1]}];refreshHass();
  assert.equal(card._edit,null);
  assert.match(card.q('status').textContent,/adlar kaydedilmedi/);
  card.startEdit();
  visual.rooms=[{id:1,color:'#aabbcc',label:[.9,.5],name:'Mutfak'}];refreshHass();
  assert.equal(card._edit,null);
  // A plan that disappears during a replay must not break the animation.
  send({key:'s-d',path:path(4),live:false});
  reduced=false;card.replay();
  const orphan=frame;
  send({key:null,scene:null,path:{status:'not_read',from:0,points:[]},live:false});
  orphan(now+100);
  send({key:'s-d',scene:plan('s-d',[38]),path:path(0,[0,0],[10,0],[40,0],[50,0]),live:true});
  assert.equal(card._at,50);
  // An update that does not fit is not applied; the card subscribes again.
  send({key:'s-unknown',path:path(0),live:true});
  assert.equal(card._at,50);
  assert.equal(stopped,1);
  card._tried=0;refreshHass();await null;await null;
  assert.equal(subs.length,2);
  // After a reload of the integration the card asks the new one.
  send({key:'s-d',scene:plan('s-d',[38]),path:path(0,[0,0]),live:true});
  visual.status='not_read';delete visual.scene;card._tried=0;refreshHass();await null;await null;
  assert.equal(subs.length,3);
  // Further updates before the first answer must not cancel the new subscription.
  refreshHass();refreshHass();
  assert.equal(subs.length,3);assert.equal(stopped,2);
  send({key:null,scene:null,path:{status:'not_read',from:0,points:[]},live:false});
  card._tried=0;refreshHass();
  assert.equal(subs.length,3);
  assert.equal(card._live,false);
  assert.equal(card.q('stage').hidden,true);
  assert.equal(card.q('placeholder').hidden,false);
  send({key:'s-d',scene:plan('s-d',[38]),path:path(0,[0,0]),live:true});
  card.disconnectedCallback();
  assert.equal(stopped,3);
  subs[2].callback({key:'x',scene:null,path:null,live:false});
  assert.equal(card._scene.key,'s-d');
}
async function main(){
  // Path helpers: position and heading follow the reported points.
  const track=vm.runInContext('carvisTrack([[0,0],[10,0],[10,10]])',ctx),at=d=>vm.runInContext('carvisPosition',ctx)(track,d);
  assert.equal(track.length,20);
  assert.deepEqual([at(5).x,at(5).y,at(5).heading],[5,0,90]);
  assert.deepEqual([at(15).x,at(15).y,at(15).heading],[10,5,180]);
  assert.deepEqual([at(20).x,at(20).y],[10,10]);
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
  // Named and unnamed rooms: legend, map label position, and the name editor.
  visual.mapId=37;
  visual.rooms=[{id:1,color:'#aabbcc',label:[0.25,0.5],name:'Salon'},{id:2,color:'#ddeeff',label:[0.75,0.5]},{id:3,color:'#ddeeff',label:[5,0]}];
  card.update();
  const labels=card.q('labels').children;
  assert.deepEqual(labels.map(l=>l.textContent),['Salon','2']);
  assert.equal(labels[0].style.left,'25%');
  assert.deepEqual(card.q('rooms').children.map(r=>r.children[1]),['Salon (ID 1)','ID 2','ID 3']);
  assert.equal(card.q('editor').hidden,true);
  assert.equal(card.q('edit').hidden,false);
  card.startEdit();
  assert.equal(card.q('editor').hidden,false);
  const input=id=>card._edit.inputs.get(id);
  assert.equal(input(1).value,'Salon');
  input(2).value=' SALON ';
  await card.saveNames();
  assert.equal(calls.length,0);
  assert.match(card.q('editStatus').textContent,/Aynı ad/);
  input(2).value=' Yatak   odası ';
  card.update();  // a routine state update must not discard typed text
  assert.equal(input(2).value,' Yatak   odası ');
  await card.saveNames();
  assert.equal(JSON.stringify(calls.pop()),JSON.stringify(['vacuum','send_command',{entity_id:'vacuum.example',command:'carvis_room_names',params:{mapId:37,names:{1:'Salon',2:'Yatak odası',3:''}}}]));
  assert.equal(card.q('editor').hidden,true);
  card.startEdit();visual.mapId=38;card.update();
  assert.equal(card._edit,null);
  // Robot status and consumables come from the vacuum entity only.
  states['vacuum.example'].state='docked';
  states['vacuum.example'].attributes.carvis_consumables={main:64,side:18,filter:4};
  card.update();
  assert.equal(card.q('state').textContent,'İstasyonda');
  assert.equal(card.q('left-side').textContent,'%18');
  assert.deepEqual(['main','side','filter'].map(p=>card.q('part-'+p).className.trim()),['part','part low','part worn']);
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
  await scene(Card);
  console.log('V13-B frontend map refresh, image proxy and status tests passed.');
}
main().catch(e=>{console.error(e);process.exit(1)});
