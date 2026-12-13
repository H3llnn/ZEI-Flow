const assert=require('node:assert/strict');
const report=require('../dashboard/static/js/problem-report.js');
function fixture(api,clipboard){
 const nodes={};
 for(const id of ['report-preview','report-preview-panel','preview-report','copy-report','report-status'])nodes[id]={value:'',disabled:id==='copy-report',hidden:true,addEventListener(type,fn){this[type]=fn;},focus(){this.focused=true;},select(){this.selected=true;}};
 report.init({getElementById:id=>nodes[id]},api,{clipboard});return nodes;
}
(async()=>{
 let calls=0;
 const writes=[];
 const nodes=fixture(async()=>{calls++;return {report:'Token: [DISAMARKAN]\nPassword: [DISAMARKAN]'};},{writeText:async text=>writes.push(text)});
 assert.equal(calls,0);await nodes['copy-report'].click();assert.equal(writes.length,0);
 await nodes['preview-report'].click();assert.equal(calls,1);assert.equal(writes.length,0);
 assert.equal(nodes['report-preview-panel'].hidden,false);
 await nodes['copy-report'].click();assert.deepEqual(writes,[nodes['report-preview'].value]);
 const fail=fixture(async()=>{throw Error('secret-error');},{});
 fail['report-preview'].value='old';await fail['preview-report'].click();
 assert.equal(fail['report-preview'].value,'');assert.equal(fail['copy-report'].disabled,true);assert(!fail['report-status'].textContent.includes('secret-error'));
 const denied=fixture(async()=>({report:'safe preview'}),{writeText:async()=>{throw Error('denied');}});
 await denied['preview-report'].click();await denied['copy-report'].click();assert(denied['report-preview'].selected);assert.match(denied['report-status'].textContent,/manual/);
 console.log('Problem report preview/copy: PASS');
})().catch(error=>{console.error(error);process.exitCode=1;});
