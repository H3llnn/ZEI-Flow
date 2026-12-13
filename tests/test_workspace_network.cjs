const assert=require('node:assert/strict');
const network=require('../dashboard/static/js/workspace-network.js');
const state={managed:true,enabled:false,address:'',configured_enabled:false,configured_address:'',revision:'initial',url:''};
function fixture(api,remote=false){
 const nodes={};
 for(const id of ['network-form','network-enabled','network-address','network-save','network-status','network-url','network-refresh'])nodes[id]={value:'',checked:false,disabled:true,hidden:true,addEventListener(type,fn){this[type]=fn;},removeAttribute(name){delete this[name];}};
 const timers=[];const browser={confirm:()=>true,location:{hostname:remote?'192.168.1.20':'127.0.0.1',reload(){}},setTimeout:fn=>timers.push(fn)};
 const panel=network.init({getElementById:id=>nodes[id]},api,browser);
 return {nodes,panel,timers,browser};
}
(async()=>{
 const requests=[];
 const ui=fixture(async(url,options)=>{requests.push({url,options});return {state};});
 await ui.panel.load();assert.equal(ui.nodes['network-enabled'].checked,false);assert.equal(ui.nodes['network-url'].hidden,true);
 ui.nodes['network-enabled'].checked=true;ui.nodes['network-address'].value='192.168.1.20';ui.nodes['network-form'].input();
 await ui.nodes['network-form'].submit({preventDefault(){}});
 const payload=JSON.parse(requests[1].options.body);assert.equal(payload.confirmation,'WIFI');assert.equal(payload.revision,'initial');assert.equal(ui.timers.length,1);
 const remote=fixture(async()=>({state:{...state,enabled:true,configured_enabled:true,url:'http://192.168.1.20:8000'}}),true);
 await remote.panel.load();remote.nodes['network-enabled'].checked=false;await remote.nodes['network-form'].submit({preventDefault(){}});
 assert.equal(remote.timers.length,0);assert.match(remote.nodes['network-status'].textContent,/browser HP/);
 let resolve;
 const race=fixture(()=>new Promise(r=>resolve=r));const loading=race.panel.load();
 race.nodes['network-address'].value='192.168.1.99';race.nodes['network-form'].input();resolve({state});await loading;
 assert.equal(race.nodes['network-address'].value,'192.168.1.99');
 const fail=fixture(async()=>{throw Error('offline');});await fail.panel.load();assert.equal(fail.nodes['network-save'].disabled,true);
 console.log('Network UI: opt-in, revision, restart, remote disable, dirty race and errors PASS');
})().catch(error=>{console.error(error);process.exitCode=1;});
