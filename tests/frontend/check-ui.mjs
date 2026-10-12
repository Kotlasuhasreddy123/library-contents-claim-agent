// Test the actual frontend with fake media, fake server replies and no network.
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {JSDOM} from 'jsdom';
const root = new URL('../../web/',import.meta.url);
const html = await fs.readFile(new URL('index.html',root),'utf8');
const script = await fs.readFile(new URL('app.js',root),'utf8');
const css = await fs.readFile(new URL('style.css',root),'utf8');
await fs.mkdir(new URL('../../test-artifacts/ui-preview/',import.meta.url),{recursive:true});
const dom = new JSDOM(html,{url:'http://127.0.0.1:4178/',runScripts:'outside-only'});
const w = dom.window, el = id => w.document.getElementById(id);
let mediaStops = 0, audioPlays = 0, apiCalls = [], denyMedia = false, unlocked = true;
const blank = () => ({status:'capturing',books:[],items:[],review_queue:[],room:{floor_area_m2:null,wall_area_m2:null,shelved_wall_area_m2:null},totals:{book_count:0,books_identified:0,shelf_run_m:null}});
let packet = blank(), zone = 'unit1-row1';
async function savePreview(name) {
  const snapshot = dom.serialize().replace('<link rel="stylesheet" href="style.css">','<style>'+css+'</style>').replace('<script src="app.js"></script>','').replace('<body data-phase=', '<body data-phase=');
  const labelled = snapshot.replace('<main>', '<main><p style="font-size:12px;color:#8a673e;padding:10px 0">Layout preview with synthetic fixture data. This is not a recorded claim.</p>');
  await fs.writeFile(new URL('../../test-artifacts/ui-preview/'+name+'.html',import.meta.url),labelled);
}
w.fetch = async (url,options) => {
  const body = options?.body ? JSON.parse(options.body) : undefined;
  apiCalls.push({url,body});
  let result;
  if (url === '/api/health') result = {has_api_key:unlocked,access_required:!unlocked};
  else if (url === '/api/unlock') {
    if (body.access_code !== 'fixture-code') return {ok:false,status:401,json:async()=>({detail:'That access code did not match'})};
    unlocked=true;result={ok:true};
  }
  else if (url === '/api/sweeps') result = {id:'fixture-room',packet:blank()};
  else if (url.endsWith('/calibrate')) result = {packet};
  else if (url.endsWith('/second-country')) result = {complete:false};
  else result = {packet,zone,latest_frame:'frames/f000002.jpg'};
  return {ok:true,json:async () => structuredClone(result)};
};
const node = () => ({connect(){},disconnect(){}});
class FakeAudio {
  constructor(){this.state='running';this.currentTime=0;this.sampleRate=48000;this.destination={};}
  async resume(){}
  async close(){this.state='closed';}
  createMediaStreamSource(){return node();}
  createScriptProcessor(){return node();}
  createGain(){return {...node(),gain:{value:1}};}
  createBuffer(channels,length,rate){return {duration:length/rate,getChannelData:()=>new Float32Array(length)};}
  createBufferSource(){return {...node(),start(){audioPlays++;},stop(){}};}
}
w.AudioContext = FakeAudio;
Object.defineProperty(w.navigator,'mediaDevices',{value:{getUserMedia:async () => {
  if (denyMedia) { const e = Error('denied');e.name='NotAllowedError';throw e; }
  return {getTracks:() => [{stop(){mediaStops++;}},{stop(){mediaStops++;}}]};
}}});
w.HTMLMediaElement.prototype.play = async function(){};
w.HTMLCanvasElement.prototype.getContext = () => ({drawImage(){},beginPath(){},arc(){},fill(){},fillText(){},moveTo(){},lineTo(){},closePath(){},stroke(){}});
w.Image = class {naturalWidth=800;naturalHeight=600;set src(value){this.onload();}};
class FakeSocket {
  static OPEN=1;
  static instances=[];
  constructor(){this.readyState=1;this.bufferedAmount=0;this.sent=[];FakeSocket.instances.push(this);}
  send(raw){const m=JSON.parse(raw);this.sent.push(m);if(m.type==='zone')zone=m.zone;}
  close(){this.readyState=3;this.onclose?.();}
  emit(message){this.onmessage({data:JSON.stringify(message)});}
}
w.WebSocket=FakeSocket;
w.eval(script);
await new Promise(resolve=>setImmediate(resolve));
assert.equal(w.document.body.dataset.phase,'prepare');
assert.match(el('status').textContent,/Ready when you are/);
assert.equal(el('row-select').options.length,12);
await savePreview('prepare');
await el('start').onclick();
const socket=FakeSocket.instances.at(-1);
assert.equal(w.document.body.dataset.phase,'connecting');
socket.emit({type:'ready'});
assert.equal(w.document.body.dataset.phase,'scanning');
assert.equal(el('finish').disabled,false);
assert.equal(el('camera-placeholder').hidden,true);
socket.emit({type:'state',packet:{...blank(),books:[{id:'b0001',title:'Example fixture book',status:'identified',shelf:'unit1-row1',frame_ref:'frames/f000001.jpg'},{id:'b0002',title:'',status:'unidentified',shelf:'unit1-row1',frame_ref:'frames/f000001.jpg'},{id:'b0003',title:'',status:'unidentified',excluded:true,superseded_by_frame:'frames/f000002.jpg',shelf:'unit1-row1',frame_ref:'frames/f000001.jpg'}],totals:{book_count:2,books_identified:1,shelf_run_m:null},review_queue:[{ref_id:'b0002',reason:'Spine text is unreadable'}]},zone:'unit1-row1'});
const nameBook = el('inventory').querySelector('[aria-label="Name book b0002"]');
assert.ok(nameBook,'An unidentified book needs a direct correction control');
assert.equal(el('inventory').textContent.includes('b0003'),false,'Superseded proposals remain in the archive, not the live inventory');
assert.deepEqual([...el('book-target').options].map(option=>option.value),['current','b0001','b0002']);
nameBook.click();
assert.equal(el('title-correction').open,true);
assert.equal(el('book-target').value,'b0002');
el('camera-placeholder').hidden=false;
el('camera-placeholder-title').textContent='Camera preview';
el('camera-placeholder-detail').textContent='Synthetic layout test. No camera is active.';
await savePreview('scan');
el('camera-placeholder').hidden=true;
el('shelf-select').value='2';el('shelf-select').onchange();
assert.equal(socket.sent.at(-1).zone,'unit2-row1');
el('next-row').onclick();assert.equal(socket.sent.at(-1).zone,'unit2-row2');
el('shelf-select').value='room';el('shelf-select').onchange();
assert.equal(socket.sent.at(-1).zone,'room');
assert.equal(el('row-control').hidden,true);
assert.equal(el('next-row').disabled,true);
socket.emit({type:'state',packet,zone:'unit3-row13'});
assert.equal(el('view-label').textContent,'Shelf 3 · Row 13');
assert.equal(el('row-select').value,'13');
socket.emit({type:'frame_saved',frame_ref:'frames/f000001.jpg'});
el('freeze').onclick();
assert.equal(el('calibration').hidden,false);
el('calibration').getBoundingClientRect=()=>({left:0,top:0,width:800,height:600});
for (const [clientX,clientY] of [[10,10],[310,10],[310,410],[10,410]]) el('calibration').dispatchEvent(new w.MouseEvent('click',{clientX,clientY}));
assert.equal(el('calibrate').disabled,false);
el('refw').value='30';el('refh').value='40';el('refdesc').value='Measured fixture rectangle';
await el('calibrate').onclick();
const calibration=apiCalls.find(c=>c.url.endsWith('/calibrate')).body;
assert.equal(calibration.frame_ref,'frames/f000001.jpg');
assert.equal(calibration.width_cm,30);
assert.deepEqual(calibration.corners,[[10,10],[310,10],[310,410],[10,410]]);
el('inspect').onclick();assert.equal(socket.sent.at(-1).type,'inspect');
el('book-title').value='A Test Book';el('book-author').value='A Writer';
el('book-form').onsubmit({preventDefault(){}});
assert.equal(socket.sent.at(-1).type,'register_book');
assert.equal(socket.sent.at(-1).title,'A Test Book');
socket.emit({type:'action_result',ok:true,saved:true,message:'Saved b0001: A Test Book. You supplied this title; camera verification is pending.'});
assert.match(el('save-receipt').textContent,/Saved b0001/);
assert.equal(el('save-receipt').hidden,false);
socket.emit({type:'state',packet:{...blank(),books:[{id:'b0001',title:'A Test Book',author:'A Writer',status:'claimant_supplied',shelf:'unit1-row1',frame_ref:'frames/f000001.jpg'}],totals:{book_count:1,books_identified:0},review_queue:[]},zone:'unit1-row1'});
assert.match(el('inventory').textContent,/A Test Book/);
assert.match(el('inventory').textContent,/You supplied this/);
el('brief-mode').checked=false;el('brief-mode').onchange();
assert.equal(socket.sent.at(-1).mode,'guided');
el('brief-mode').checked=true;el('brief-mode').onchange();
assert.equal(socket.sent.at(-1).mode,'brief');
el('text').value='Skip this shelf';el('send').onclick();
assert.equal(socket.sent.at(-1).text,'Skip this shelf');
assert.match(el('transcript').textContent,/Skip this shelf/);
el('finish').onclick();
assert.equal(w.document.body.dataset.phase,'processing');
assert.equal(mediaStops,2,'Finish must release both camera and microphone');
assert.equal(socket.readyState,1,'Keep the connection for the spoken summary');
assert.equal(el('finish').disabled,true);
assert.equal(socket.sent.at(-1).type,'finish');
packet={...blank(),status:'ready_for_review',books:Array.from({length:10},(_,i)=>({id:'b'+i,title:i===0?'<img src=x onerror=alert(1)>':'Book '+i,status:'identified',shelf:'unit1-row1',frame_ref:'frames/f000001.jpg'})),totals:{book_count:10,books_identified:10,shelf_run_m:null},review_queue:[{ref_id:'room',reason:'Floor scale is unknown'}]};
socket.emit({type:'complete',packet,summary:'Fixture complete'});
assert.equal(w.document.body.dataset.phase,'review');
assert.equal(el('results').hidden,false);
assert.match(el('download').href,/fixture-room\/download$/);
assert.equal(el('compare').disabled,false);
assert.equal(el('inventory').querySelectorAll('img').length,0,'Titles must be rendered as text');
assert.match(el('inventory').textContent,/<img src=x/);
assert.match(el('room').textContent,/Unknown/);
assert.equal(el('review-details').open,true);
await savePreview('review');
el('review-details').open=false;
socket.emit({type:'state',packet,zone:'unit1-row1'});
assert.equal(el('review-details').open,false,'Polling should not reopen a closed review panel');
socket.emit({type:'audio',data:w.btoa(String.fromCharCode(0,0,0,0))});
assert.equal(audioPlays,1,'The summary should play after capture ends');
await el('compare').onclick();
assert.match(el('comparison').textContent,/incomplete comparison/);
await el('stop-result').onclick();
assert.equal(socket.readyState,3);
assert.equal(el('stop-result').disabled,true);
await el('new-scan').onclick();
assert.equal(w.document.body.dataset.phase,'prepare');
denyMedia=true;
await el('start').onclick();
assert.equal(w.document.body.dataset.phase,'prepare');
assert.match(el('status').textContent,/access was blocked/);
assert.equal(el('start').disabled,false);
assert.equal(mediaStops,2,'A denied retry must not activate capture');
unlocked=false;w.applyHealth({has_api_key:false,access_required:true});
assert.equal(w.document.body.dataset.locked,'true');
assert.equal(el('access-panel').hidden,false);
assert.equal(el('start').disabled,true);
el('access-code').value='wrong';
await el('access-form').onsubmit({preventDefault(){}});
assert.match(el('access-message').textContent,/did not match/);
assert.equal(el('start').disabled,true);
el('access-code').value='fixture-code';
await el('access-form').onsubmit({preventDefault(){}});
assert.equal(el('access-code').value,'');
assert.equal(el('access-panel').hidden,true);
assert.equal(el('start').disabled,false);
assert.equal(w.document.body.dataset.locked,'false');
dom.window.close();
console.log('UI workflow checks passed: stages, locations, calibration, corrections, evidence, media cleanup, summary, comparison, safe text, permission recovery and private unlocking. No camera, API or network used.');
