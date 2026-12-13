const assert=require('node:assert/strict');
const notices=require('../dashboard/static/js/workspace-notices.js');
const key='acc_'+'a'.repeat(24);
function node(){return {textContent:'',children:[],append(...items){this.children.push(...items);},replaceChildren(){this.children=[];},addEventListener(name,fn){this[name]=fn;}};}
const list=node(),count=node(),opened=[],toasts=[],browser={location:{hash:''}};
const panel=notices.init({getElementById:id=>id==='notification-list'?list:count,createElement:node},id=>opened.push(id),text=>toasts.push(text),browser);
const data=[{id:key+':verification',account_id:key,name:'<script>unsafe</script>',title:'Perlu pemeriksaan',message:'Periksa Discord.'}];
panel.update(data,true);panel.update(data,true);assert.equal(toasts.length,1);
assert.equal(list.children[0].children[0].textContent,'<script>unsafe</script> · Perlu pemeriksaan');
list.children[0].children[2].click();assert.deepEqual(opened,[key]);
panel.update([],false);panel.update(data,true);assert.equal(toasts.length,1);
panel.update([],true);panel.update(data,true);assert.equal(toasts.length,2);
browser.location.hash='#akun/'+key;panel.openHash([{id:key}]);panel.openHash([{id:key}]);assert.equal(opened.length,2);
browser.location.hash='#beranda';panel.openHash([]);browser.location.hash='#akun/'+key;panel.openHash([{id:key}]);assert.equal(opened.length,3);
assert.equal(notices.accountFromHash('#akun/../../secret'),null);
assert.equal(notices.accountFromHash('#akun/'+key),key);
console.log('Notices UI: dedup, recovery, offline, text rendering and account deep links PASS');
