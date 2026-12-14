const assert=require('node:assert/strict');
const copy=require('../dashboard/static/js/feature-copy.js');
function element(tag='div'){
 return {tag,children:[],value:'',checked:false,disabled:false,textContent:'',append(...items){this.children.push(...items);},replaceChildren(){this.children=[];},addEventListener(event,fn){this[event]=fn;},showModal(){this.open=true;},close(){this.open=false;},querySelectorAll(selector){const result=[];const walk=node=>{for(const child of node.children){if(child.tag==='input'&&(selector!=='input:checked'||child.checked))result.push(child);walk(child);}};walk(this);return result;}};
}
function fixture(api){
 const nodes={};for(const id of ['bulk-copy-dialog','bulk-copy-source','bulk-copy-targets','bulk-copy-preview','bulk-copy-confirm','bulk-copy-ack','bulk-copy-status','bulk-copy-review','bulk-copy-close'])nodes[id]=element();
 const saved=[],busy=[];const panel=copy.init({getElementById:id=>nodes[id],createElement:element},api,async data=>saved.push(data),value=>busy.push(value),key=>key);
 const accounts=[0,1,2].map(i=>({id:'account-'+i,name:i===1?'<script>target</script>':'Account '+i,status:'stopped'}));
 panel.open(accounts,new Set(['account-1','account-2']));nodes['bulk-copy-source'].value='account-0';nodes['bulk-copy-source'].change();
 return {panel,nodes,saved,busy};
}
(async()=>{
 const calls=[];const review={plan:'reviewed-plan',targets:[{id:'account-1',name:'<script>target</script>',count:1,changes:['commands.hunt.enabled']},{id:'account-2',name:'Account 2',count:0,changes:[]}]};
 const ui=fixture(async(url,options)=>{const payload=JSON.parse(options.body);calls.push(payload);return payload.action==='preview'?{preview:review}:{result:{changed:1}};});
 await ui.nodes['bulk-copy-confirm'].click();assert.equal(calls.length,0);
 await ui.nodes['bulk-copy-preview'].click();assert.equal(calls.length,1);assert.equal(ui.nodes['bulk-copy-confirm'].disabled,true);
 assert.equal(ui.nodes['bulk-copy-review'].children[0].children[0].textContent,'<script>target</script>');
 ui.nodes['bulk-copy-ack'].checked=true;ui.nodes['bulk-copy-ack'].change();assert.equal(ui.nodes['bulk-copy-confirm'].disabled,false);
 await ui.nodes['bulk-copy-confirm'].click();assert.equal(calls[1].confirmation,'SALIN');assert.equal(calls[1].plan,'reviewed-plan');assert.deepEqual(calls[1].targets,['account-1','account-2']);assert.equal(ui.saved.length,1);assert.equal(ui.nodes['bulk-copy-dialog'].open,false);
 const changed=fixture(async()=>({preview:review}));await changed.nodes['bulk-copy-preview'].click();changed.nodes['bulk-copy-targets'].change();assert.equal(changed.nodes['bulk-copy-confirm'].disabled,true);assert.equal(changed.nodes['bulk-copy-review'].children.length,0);
 let release;const race=fixture(()=>new Promise(resolve=>release=resolve));const pending=race.nodes['bulk-copy-preview'].click();race.nodes['bulk-copy-targets'].change();release({preview:review});await pending;assert.equal(race.nodes['bulk-copy-review'].children.length,0);
 const fail=fixture(async(url,options)=>{if(JSON.parse(options.body).action==='preview')return {preview:review};throw Error('stale preview');});await fail.nodes['bulk-copy-preview'].click();fail.nodes['bulk-copy-ack'].checked=true;fail.nodes['bulk-copy-ack'].change();await fail.nodes['bulk-copy-confirm'].click();assert.equal(fail.nodes['bulk-copy-confirm'].disabled,true);assert.equal(fail.saved.length,0);
 console.log('Feature copy UI: selection, preview, consent, protected payload, stale changes and errors PASS');
})().catch(error=>{console.error(error);process.exitCode=1;});
