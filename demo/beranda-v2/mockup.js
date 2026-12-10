'use strict';
// Prototype only. No network, credentials, storage, or production controls.
const initialAccounts = [
  {id:1,name:'Akun Cadangan',initials:'AC',status:'attention',enabled:true,channel:'ruang-cadangan',server:'Server Pribadi',hunt:32,battle:30,duration:'18 menit',last:'Dijeda · 2 menit lalu',reason:'Channel tidak dapat diakses. Periksa ID dan izin akun.'},
  {id:2,name:'Akun Utama',initials:'AU',status:'running',enabled:true,channel:'ruang-utama',server:'Server Pribadi',hunt:148,battle:146,duration:'1 jam 12 menit',last:'Battle selesai · 20 detik lalu'},
  {id:3,name:'Akun Kedua',initials:'AK',status:'running',enabled:true,channel:'ruang-kedua',server:'Server Pribadi',hunt:96,battle:94,duration:'48 menit',last:'Hunt selesai · 8 detik lalu'},
  {id:4,name:'Akun Santai',initials:'AS',status:'paused',enabled:true,channel:'ruang-santai',server:'Server Pribadi',hunt:64,battle:63,duration:'32 menit',last:'Dijeda olehmu · 5 menit lalu'},
  {id:5,name:'Akun Baru',initials:'AB',status:'stopped',enabled:true,channel:'ruang-baru',server:'Server Pribadi',hunt:null,battle:null,duration:'Belum dimulai',last:'Belum dijalankan'},
  {id:6,name:'Akun Arsip',initials:'AA',status:'stopped',enabled:false,channel:'ruang-arsip',server:'Server Pribadi',hunt:null,battle:null,duration:'Belum dimulai',last:'Tidak disertakan dalam Mulai Semua'}
];
const statusInfo={running:['▶','Berjalan'],paused:['Ⅱ','Dijeda'],stopped:['■','Berhenti'],attention:['!','Perlu perhatian'],connecting:['↻','Menghubungkan…'],disabled:['−','Nonaktif']};
let accounts=structuredClone(initialAccounts),filter='all',offline=false,busy=false;
let selected=new Set(),toastTimer;
const $=id=>document.getElementById(id);
const escapeHTML=value=>String(value).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const icon=name=>`<span class="icon ${name}" aria-hidden="true"></span>`;
const labelFor=a=>a.enabled?a.status:'disabled';
function notify(message){$('toast').textContent=message;$('toast').hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('toast').hidden=true,4500);}
function stateBadge(a){const state=labelFor(a),[symbol,text]=offline?['?','Belum diketahui']:statusInfo[state];return `<span class="status ${offline?'paused':state}"><span aria-hidden="true">${symbol}</span>${text}</span>`;}
function card(a){
  const state=labelFor(a);
  const available=!offline&&!busy;
  let actions='';
  if(!a.enabled) actions='<span class="muted" style="font-size:11px">Aktifkan lewat Detail</span>';
  else if(a.status==='attention')actions=`<button class="btn primary-soft" data-action="channel" ${available?'':'disabled'}>Ubah channel</button>`;
  else if(a.status==='connecting')actions='<button class="btn" disabled>Menghubungkan…</button>';
  else if(a.status==='stopped')actions=`<button class="btn primary-soft" data-action="start" ${available?'':'disabled'}>${icon('play')}Mulai</button>`;
  else actions=`<button class="btn primary-soft" data-action="${a.status==='paused'?'resume':'pause'}" ${available?'':'disabled'}>${a.status==='paused'?icon('play'):'<span class="pause-symbol" aria-hidden="true">Ⅱ</span>'}${a.status==='paused'?'Lanjutkan':'Jeda'}</button><button class="btn quiet" data-action="stop" ${available?'':'disabled'}>${icon('stop')}Berhenti</button>`;
  const stat=(value,name)=>value===null?`<div class="stat"><strong class="unavailable">Belum tersedia</strong><span>${name}</span></div>`:`<div class="stat"><strong>${value.toLocaleString('id-ID')}</strong><span>${name}</span></div>`;
  return `<article class="account-card ${a.status==='attention'?'needs-attention':''} ${!a.enabled?'disabled-card':''} ${selected.has(a.id)?'selected':''}" data-id="${a.id}" aria-label="${escapeHTML(a.name)} — ${statusInfo[state][1]}"><div class="card-top"><div class="avatar" aria-hidden="true">${escapeHTML(a.initials)}</div><div class="account-title"><h3>${escapeHTML(a.name)}</h3><small>${a.enabled?'Akun diaktifkan':'Akun nonaktif'}</small></div>${stateBadge(a)}<label class="select-wrap"><input type="checkbox" class="select-account" aria-label="Pilih ${escapeHTML(a.name)}" ${selected.has(a.id)?'checked':''} ${offline||busy?'disabled':''}></label></div><div class="channel-row">${icon('channel')}<span>#${escapeHTML(a.channel)}</span><span class="server-name">${escapeHTML(a.server)}</span></div>${offline?'<p class="stale-label">Snapshot terakhir · Status aktual belum diketahui</p>':''}${a.reason?`<p class="reason">${escapeHTML(a.reason)}</p>`:''}<div class="session-row"><span>SESI INI</span><span>${escapeHTML(a.duration)}</span></div><div class="stats">${stat(a.hunt,'Hunt')}${stat(a.battle,'Battle')}</div><p class="activity">${icon('clock')}${escapeHTML(a.last)}</p><div class="card-actions">${actions}<button class="text-btn" data-action="detail" aria-label="Detail ${escapeHTML(a.name)}">Detail <span aria-hidden="true">↗</span></button></div></article>`;
}
function render(){
  const filters=[['all','Semua akun','▦'],['running','Berjalan','▶'],['paused','Dijeda','Ⅱ'],['stopped','Berhenti','■'],['attention','Perlu perhatian','!']];
  $('summary').innerHTML=filters.map(([key,label,symbol])=>{const count=key==='all'?accounts.length:accounts.filter(a=>a.status===key).length;return `<button data-filter="${key}" aria-pressed="${filter===key}"><span class="summary-label"><span class="summary-icon" aria-hidden="true">${symbol}</span>${label}</span><strong>${count}</strong></button>`;}).join('');
  const query=$('search').value.trim().toLocaleLowerCase('id-ID');
  const visible=accounts.filter(a=>(filter==='all'||a.status===filter)&&a.name.toLocaleLowerCase('id-ID').includes(query)).sort((a,b)=>Number(b.status==='attention')-Number(a.status==='attention')||a.id-b.id);
  $('cards').innerHTML=visible.map(card).join('');
  $('account-count').textContent=`${visible.length} dari ${accounts.length} akun`;
  $('scope-help').textContent=selected.size?`${selected.size} akun dipilih. Akun lain tidak terpengaruh.`:'Kontrol semua akun yang memenuhi syarat.';
  $('start-label').textContent=selected.size?`Mulai ${selected.size} akun terpilih`:'Mulai Semua';
  $('pause-label').textContent=selected.size?`Jeda ${selected.size} akun terpilih`:'Jeda Semua';
  $('stop-label').textContent=selected.size?`Berhenti ${selected.size} akun terpilih`:'Berhenti Semua';
  $('selection-bar').hidden=!selected.size;$('selection-count').textContent=`${selected.size} akun dipilih`;
  const targets=accounts.filter(a=>!selected.size||selected.has(a.id));
  document.querySelector('[data-bulk="start"]').disabled=offline||busy||!targets.some(a=>a.enabled&&(a.status==='stopped'||a.status==='paused'));
  document.querySelector('[data-bulk="pause"]').disabled=offline||busy||!targets.some(a=>a.status==='running');
  document.querySelector('[data-bulk="stop"]').disabled=offline||busy||!targets.some(a=>['running','paused'].includes(a.status));
  $('add-account').disabled=offline||busy;
  $('empty-state').hidden=visible.length!==0;
  if(!visible.length){$('empty-state').innerHTML=accounts.length?'<span class="empty-mark" aria-hidden="true">⌕</span><h3>Tidak ada akun yang cocok</h3><p>Coba nama lain atau tampilkan semua akun.</p><button class="btn" id="reset-filter">Hapus filter</button>':'<span class="empty-mark" aria-hidden="true">＋</span><h3>Tambahkan akun pertamamu</h3><p>Atur akun dan fitur, lalu mulai saat kamu siap.</p><button class="btn primary" id="empty-add">Tambah Akun</button>';$('reset-filter')?.addEventListener('click',()=>{filter='all';$('search').value='';render();});$('empty-add')?.addEventListener('click',showAdd);}
}
function showAdd(){if(offline)return;$('add-form').reset();$('add-dialog').showModal();}
async function transition(ids,action){
  if(offline||busy)return;
  const eligible=accounts.filter(a=>ids.includes(a.id)&&a.enabled&&(action==='start'||action==='resume'?['stopped','paused'].includes(a.status):action==='pause'?a.status==='running':['running','paused'].includes(a.status)));
  if(!eligible.length){notify('Tidak ada akun yang memenuhi syarat.');return;}
  busy=true;
  if(action==='start'||action==='resume')for(const a of eligible){a.status='connecting';a.last='Memeriksa kesiapan akun…';}
  render();
  await new Promise(resolve=>setTimeout(resolve,650));
  for(const a of eligible){a.status=action==='pause'?'paused':action==='stop'?'stopped':'running';a.last=action==='pause'?'Dijeda olehmu · baru saja':action==='stop'?'Dihentikan olehmu · baru saja':'Sesi dilanjutkan · baru saja';if(a.status==='running'&&a.hunt===null){a.hunt=0;a.battle=0;a.duration='Baru dimulai';}}
  busy=false;render();notify(`Simulasi: ${eligible.length} akun ${action==='pause'?'dijeda':action==='stop'?'dihentikan':'berjalan'}. Akun nonaktif dan perlu perhatian dilewati.`);
}
function showDetail(a,fixChannel=false){
  $('detail-title').textContent=`${fixChannel?'Ubah channel':'Detail'} · ${a.name}`;
  $('detail-content').innerHTML=fixChannel?`<p class="dialog-note">Contoh perbaikan channel. Tidak memeriksa Discord atau mengirim pesan.</p><label class="field">Channel tujuan<input id="repair-channel" value="${escapeHTML(a.channel)}" maxlength="60"></label><button class="btn primary wide" id="save-channel">Simpan channel contoh</button>`:`<p class="dialog-note">Pratinjau Detail akun. Pengaturan asli belum terhubung.</p><dl class="detail-list"><div><dt>Status</dt><dd>${statusInfo[labelFor(a)][1]}</dd></div><div><dt>Channel</dt><dd>#${escapeHTML(a.channel)}</dd></div><div><dt>Perangkat</dt><dd>${$('scene').value==='laptop'?'Laptop · Windows':'HP · Termux'}</dd></div><div><dt>Fitur contoh</dt><dd>Hunt, Battle, Daily</dd></div><div><dt>Cash & inventori</dt><dd>Fitur penggunaan nonaktif</dd></div></dl><label class="enable-row"><input type="checkbox" id="enabled-toggle" ${a.enabled?'checked':''} ${offline||busy?'disabled':''}>Sertakan akun dalam Mulai Semua</label>`;
  $('detail-dialog').showModal();
  $('enabled-toggle')?.addEventListener('change',event=>{a.enabled=event.target.checked;if(!a.enabled){a.status='stopped';a.last='Akun dinonaktifkan · baru saja';}render();notify('Simulasi: pengaturan akun diperbarui.');});
  $('save-channel')?.addEventListener('click',()=>{const value=$('repair-channel').value.trim().replace(/^#/,'');if(!value){$('repair-channel').focus();return;}a.channel=value;a.reason='';a.status='stopped';a.last='Channel diperbarui · belum dijalankan';$('detail-dialog').close();render();notify('Simulasi: channel disimpan. Tekan Mulai saat siap.');});
}
$('summary').addEventListener('click',event=>{const button=event.target.closest('[data-filter]');if(button){filter=button.dataset.filter;render();}});
$('search').addEventListener('input',render);
$('cards').addEventListener('change',event=>{if(!event.target.matches('.select-account'))return;const id=Number(event.target.closest('[data-id]').dataset.id);event.target.checked?selected.add(id):selected.delete(id);render();});
$('cards').addEventListener('click',event=>{const control=event.target.closest('[data-action]');if(!control)return;const a=accounts.find(item=>item.id===Number(control.closest('[data-id]').dataset.id));const action=control.dataset.action;if(action==='detail'||action==='channel')showDetail(a,action==='channel');else transition([a.id],action);});
document.querySelectorAll('[data-bulk]').forEach(button=>button.addEventListener('click',()=>transition(accounts.filter(a=>!selected.size||selected.has(a.id)).map(a=>a.id),button.dataset.bulk)));
$('clear-selection').addEventListener('click',()=>{selected.clear();render();});
$('add-account').addEventListener('click',showAdd);
$('add-form').addEventListener('submit',event=>{event.preventDefault();const fields=new FormData(event.target),name=String(fields.get('name')).trim(),channel=String(fields.get('channel')).trim().replace(/^#/,'');if(!name||!channel)return;accounts.push({id:Math.max(0,...accounts.map(a=>a.id))+1,name,initials:name.split(/\s+/).slice(0,2).map(part=>part[0]).join('').toUpperCase(),status:'stopped',enabled:true,channel,server:'Server Contoh',hunt:null,battle:null,duration:'Belum dimulai',last:'Belum dijalankan'});filter='all';$('search').value='';$('add-dialog').close();render();notify('Akun contoh ditambahkan. Belum dijalankan.');});
document.querySelectorAll('[data-close]').forEach(button=>button.addEventListener('click',()=>button.closest('dialog').close()));
document.querySelectorAll('[data-page]').forEach(button=>button.addEventListener('click',()=>{const page=button.dataset.page;$('detail-title').textContent=page;const descriptions={'Riwayat':'Rancangan berikutnya: aktivitas semua akun dengan filter akun, tanggal dan jenis aktivitas.','Backup & Update':'Rancangan berikutnya: backup sebelum perubahan, pemulihan terpandu dan update dari dashboard.','Pengaturan':'Rancangan berikutnya: tampilan, notifikasi, login, akses perangkat lain dan Matikan ZeiFlow.'};$('detail-content').innerHTML=`<p class="dialog-note">${descriptions[page]} Halaman ini belum menjadi bagian dari mockup Beranda.</p>`;$('detail-dialog').showModal();}));
function sceneChanged(){if(busy){$('scene').value=offline?'offline':'normal';return;}const scene=$('scene').value;accounts=scene==='empty'?[]:structuredClone(initialAccounts);selected.clear();filter='all';$('search').value='';offline=scene==='offline';document.body.classList.toggle('is-offline',offline);$('offline-banner').hidden=!offline;$('connection-label').innerHTML=`<span class="dot"></span>${offline?'Terputus':'Terhubung'}`;document.querySelector('.host').innerHTML=`${icon('terminal')}<span>Berjalan di <strong>${scene==='laptop'?'laptop':'HP'}</strong><small>${scene==='laptop'?'Laptop Pribadi · Windows':'Xiaomi · Termux'}</small></span>`;$('footer-state').textContent=offline?'Snapshot terakhir 14.32 · Belum tersambung':'Pembaruan terakhir baru saja';render();}
$('scene').addEventListener('change',sceneChanged);
$('reset').addEventListener('click',()=>{if(busy)return;$('scene').value='normal';sceneChanged();notify('Data contoh dikembalikan.');});
render();
