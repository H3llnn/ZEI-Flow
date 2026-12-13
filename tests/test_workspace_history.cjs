const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const h=require('../dashboard/static/js/workspace-history.js');
const sessions=[{id:1,date:'2026-12-10',end_time:1,stats:{hunts:2,battles:3,commands:8,captchas:1}},
 {id:2,date:'2026-12-11',end_time:null,stats:{hunts:4,battles:5,commands:11,captchas:2}}];
const original=JSON.stringify(sessions);
assert.equal(h.selectSessions(sessions,'2').length,1);
assert.equal(h.selectSessions(sessions,'all','Selesai').length,2); // Both labels contain selesai.
assert.equal(h.selectSessions(sessions,'all','Belum tercatat').length,1);
assert.equal(h.selectSessions(sessions,'all','2026-12-10')[0].id,1);
assert.deepEqual(h.sum(sessions),{hunts:6,battles:8,commands:19,captchas:3});
assert.equal(h.requestURL('2026-12-10','2026-12-11'),'/api/history/analytics?start_date=2026-12-10&end_date=2026-12-11');
assert.equal(h.requestURL('',''),'/api/history/analytics');
assert.throws(()=>h.requestURL('2026-12-12','2026-12-10'));
assert(h.activity(sessions).includes('<svg'));
assert(h.activity(sessions).includes('Sesi 1'));
assert(h.activity([]).includes('Tidak ada sesi'));
assert(!h.activity([{id:'<script>',stats:{hunts:1}}]).includes('<script>'));
assert(h.cashChart([{timestamp:'2026-12-10 10:00:00',amount:777}]).includes('<circle'));
assert(!h.cashChart([{timestamp:'<img>',amount:0}]).includes('<img>'));
assert(!h.cashChart([{timestamp:'t',amount:-10},{timestamp:'u',amount:0}]).includes('NaN'));
assert(h.composition(h.sum(sessions)).includes('Perintah lain'));
assert(h.composition(h.sum(sessions)).includes('>5</strong>')); // 19 - 6 - 8; captcha is not subtracted.
assert.equal(JSON.stringify(sessions),original);
const source=fs.readFileSync(path.join(__dirname,'../dashboard/static/js/workspace-history.js'),'utf8');
assert(!source.includes("method:'POST'"));
assert(!source.includes("method:'DELETE'"));
console.log('History: filters, totals, no input mutation, chart data, escaping and date query PASS');

// Exercise the real UI controller with a small DOM adapter, without browser/network.
const vm=require('node:vm');
const elements=new Map();
function element(id){
 if(!elements.has(id))elements.set(id,{id,value:id==='history-session'?'all':'',innerHTML:'',textContent:'',hidden:false,disabled:false,options:[],handlers:{},
  addEventListener(name,fn){this.handlers[name]=fn;},replaceChildren(...items){this.options=items;this.value=items[0]?.value||'';},add(option){this.options.push(option);}});
 return elements.get(id);
}
const context={window:{},document:{getElementById:element},URLSearchParams,Option:class{constructor(text,value){this.text=text;this.value=value;}}};
vm.createContext(context);
vm.runInContext(fs.readFileSync(path.join(__dirname,'../dashboard/static/js/workspace-history.js'),'utf8'),context);
(async()=>{
 const data={sessions:Array.from({length:41},(_,i)=>({id:i+1,date:'2026-12-10',stats:{hunts:2,battles:1,commands:4,captchas:0}})),cash_history:[{timestamp:'2026-12-10 10:00:00',amount:777}],totals:{total_sessions:41,all_time_hunts:82,all_time_battles:41,all_time_commands:164,all_time_captchas:0}};
 await context.window.ZeiFlowHistory.load(async()=>data);
 assert.equal(element('history-results').hidden,false);
 assert(element('history-page').textContent.includes('1 / 2'));
 assert.equal((element('history-content').innerHTML.match(/<article/g)||[]).length,30);
 element('history-next').handlers.click();
 assert.equal((element('history-content').innerHTML.match(/<article/g)||[]).length,11);
 const cash=element('history-cash').innerHTML;
 element('history-session').value='1';element('history-session').handlers.input();
 assert(element('history-selection').textContent.startsWith('1 sesi'));
 assert.equal(element('history-cash').innerHTML,cash);
 element('history-start').value='2026-12-12';element('history-end').value='2026-12-10';
 await context.window.ZeiFlowHistory.load(async()=>{throw Error('must not fetch invalid range');});
 assert(element('history-status-new').textContent.includes('Tanggal awal'));
 assert.equal(element('history-results').hidden,true);
 element('history-start').value='';element('history-end').value='';
 await context.window.ZeiFlowHistory.load(async()=>({sessions:[],cash_history:[],totals:{}}));
 assert(element('history-content').innerHTML.includes('Tidak ada sesi'));
 let resolveOld;
 const oldRequest=context.window.ZeiFlowHistory.load(()=>new Promise(resolve=>resolveOld=resolve));
 await context.window.ZeiFlowHistory.load(async()=>data);
 resolveOld({sessions:[],cash_history:[],totals:{}});await oldRequest;
 assert(element('history-selection').textContent.startsWith('41 sesi'));
 console.log('History UI controller: pagination, session/cash isolation, empty/error and request races PASS');
})().catch(error=>{console.error(error);process.exitCode=1;});
