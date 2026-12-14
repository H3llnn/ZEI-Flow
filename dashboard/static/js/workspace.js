'use strict';
const byId=id=>document.getElementById(id);
const escapeHTML=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const icon=name=>`<span class="icon ${name}" aria-hidden="true"></span>`;
let appClosing=false,appStopped=false;
let snapshot=null,selected=new Set(),filter='all',offline=true,polling=false,writing=false,lastUpdate=null,toastTimer;
let editId=null,featureId=null,draft=null,originalDraft='',settingsRevision='',accountDirty=false;
const labels={running:['▶','Berjalan'],paused:['Ⅱ','Dijeda'],stopped:['■','Berhenti'],attention:['!','Perlu perhatian'],connecting:['↻','Menghubungkan…'],stopping:['↻','Menghentikan…'],disabled:['−','Nonaktif']};
const names={hunt:'Hunt',battle:'Battle',daily:'Daily',owo:'OwO',gems:'Gems',huntbot:'Huntbot',shop:'Shop',sell:'Sell',sacrifice:'Sacrifice',open:'Open',quest:'Quest',pray:'Pray',curse:'Curse',cookie:'Cookie',rpp:'RPP',giveaway:'Giveaway',coinflip:'Coinflip',slots:'Slots',blackjack:'Blackjack',boss:'Boss',reactionBot:'Reaction Bot',level_grind:'Level Grind',autochannel:'Pergantian channel',security:'Pemantauan keamanan'};
const descriptions={hunt:'Menjalankan Hunt.',battle:'Menjalankan Battle.',daily:'Mengambil hadiah harian.',gems:'Memakai gem dari inventori.',huntbot:'Dapat memakai cash untuk Huntbot dan upgrade.',shop:'Membelanjakan cash untuk item.',sell:'Menjual item dari inventori.',sacrifice:'Mengorbankan item dari inventori.',open:'Membuka item dari inventori.',quest:'Menjalankan tugas quest sesuai pengaturan.',giveaway:'Mengikuti giveaway pada channel yang dikonfigurasi.',coinflip:'Mempertaruhkan cash.',slots:'Mempertaruhkan cash.',blackjack:'Mempertaruhkan cash.',security:'Memantau pesan keamanan dan menjeda saat perlu tindakan.'};
function toast(message){byId('toast').textContent=message;byId('toast').hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>byId('toast').hidden=true,5500);}
async function api(url,options={}){if(appStopped)throw new Error('ZeiFlow sudah dimatikan.');const response=await fetch(url,{credentials:'same-origin',...options,headers:{'Content-Type':'application/json',...(options.method?{'X-ZeiFlow-CSRF':snapshot?.csrf||''}:{}),...options.headers}});if(response.redirected){location.href='/login'+(ZeiFlowNotices.accountFromHash(location.hash)?location.hash:'');throw new Error('Sesi berakhir. Login kembali.');}const type=response.headers.get('content-type')||'';if(!type.includes('application/json'))throw new Error('Respons server tidak valid. Coba muat ulang.');const data=await response.json();if(!response.ok)throw new Error(data.error||'Operasi gagal. Periksa status sebelum mencoba lagi.');return data;}
function duration(seconds){if(seconds==null)return 'Belum dimulai';const minutes=Math.floor(seconds/60);return minutes>=60?`${Math.floor(minutes/60)} jam ${minutes%60} menit`:`${minutes} menit`;}
function stateName(a){return !a.enabled&&a.status==='stopped'?'disabled':a.status;}
function featureDirty(){return draft!==null&&(JSON.stringify(draft)!==originalDraft||!!byId('feature-list').querySelector(':invalid'));}
function dirty(){return accountDirty||featureDirty()||proxyDirty;}
function setDraft(cfg){draft=cfg;originalDraft=JSON.stringify(cfg);settingsRevision=settingsRevision||'';renderFeatures();updateDirty();}
function updateDirty(){byId('dirty-note').hidden=!featureDirty();}
function render(){
  const accounts=snapshot?.accounts||[];
  const focus=document.activeElement,focusCard=focus?.closest('[data-id]'),restore=focusCard?{id:focusCard.dataset.id,action:focus.dataset.action,checkbox:focus.matches('.select-account')}:null;
  const keys=new Set(accounts.map(a=>a.id));selected=new Set([...selected].filter(key=>keys.has(key)));
  const rows=[['all','Semua akun','▦'],['running','Berjalan','▶'],['paused','Dijeda','Ⅱ'],['stopped','Berhenti','■'],['attention','Perlu perhatian','!']];
  byId('summary').innerHTML=rows.map(([key,label,symbol])=>`<button data-filter="${key}" aria-pressed="${filter===key}"><span class="summary-label"><span class="summary-icon" aria-hidden="true">${symbol}</span>${label}</span><strong>${offline?'—':key==='all'?accounts.length:accounts.filter(a=>a.status===key).length}</strong></button>`).join('');
  const query=byId('search').value.trim().toLocaleLowerCase('id-ID');
  const visible=accounts.filter(a=>(filter==='all'||a.status===filter)&&a.name.toLocaleLowerCase('id-ID').includes(query)).sort((a,b)=>Number(b.status==='attention')-Number(a.status==='attention'));
  byId('cards').innerHTML=visible.map(a=>{
    const state=stateName(a),badge=offline?['?','Belum diketahui']:labels[state]||['?','Belum diketahui'];
    const disabled=offline||writing||!snapshot?.managed;
    const unavailable=a.hunt==null||a.battle==null;
    let controls='';
    if(a.busy)controls=`<button class="btn" disabled>${escapeHTML(badge[1])}</button>`;
    else if(!a.enabled&&a.status==='stopped')controls='<span class="muted">Aktifkan lewat Detail</span>';
    else if(a.status==='attention')controls='<button class="btn primary-soft" data-action="detail">Periksa akun</button>';
    else if(a.status==='stopped')controls=`<button class="btn primary-soft" data-action="start" ${disabled?'disabled':''}>${icon('play')}Mulai</button>`;
    else controls=`<button class="btn primary-soft" data-action="${a.status==='paused'?'resume':'pause'}" ${disabled?'disabled':''}>${a.status==='paused'?icon('play'):'Ⅱ'}${a.status==='paused'?'Lanjutkan':'Jeda'}</button><button class="btn quiet" data-action="stop" ${disabled?'disabled':''}>${icon('stop')}Berhenti</button>`;
    return `<article class="card account-card ${a.status==='attention'?'needs-attention':''} ${selected.has(a.id)?'selected':''}" data-id="${escapeHTML(a.id)}"><div class="card-top"><div class="avatar" aria-hidden="true">${escapeHTML(a.name.split(/\s+/).slice(0,2).map(p=>p[0]).join('').toUpperCase())}</div><div class="account-title"><h3>${escapeHTML(a.name)}</h3><small>${a.enabled?'Akun diaktifkan':'Akun nonaktif'}</small></div><span class="status ${offline?'paused':state}">${escapeHTML(badge[0])} ${escapeHTML(badge[1])}</span><label class="select-wrap"><input class="select-account" type="checkbox" aria-label="Pilih ${escapeHTML(a.name)}" ${selected.has(a.id)?'checked':''} ${offline||writing?'disabled':''}></label></div><div class="channel-row">${icon('channel')}<span>#${escapeHTML(a.channel)}</span><span class="server-name">${escapeHTML(a.server)}</span></div>${offline?'<p class="stale-label">Snapshot terakhir · Status aktual belum diketahui</p>':''}${a.reason?`<p class="reason">${escapeHTML(a.reason)}</p>`:''}<div class="session-row"><span>SESI INI</span><span>${duration(a.duration)}</span></div><div class="stats"><div class="stat"><strong class="${unavailable?'unavailable':''}">${unavailable?'Belum tersedia':a.hunt.toLocaleString('id-ID')}</strong><span>Hunt</span></div><div class="stat"><strong class="${unavailable?'unavailable':''}">${unavailable?'Belum tersedia':a.battle.toLocaleString('id-ID')}</strong><span>Battle</span></div></div><p class="activity">${icon('clock')}<span>${escapeHTML(a.last)}</span></p><div class="card-actions">${controls}<button class="text-btn" data-action="detail" ${offline||writing?'disabled':''}>Detail ↗</button></div></article>`;
  }).join('');
  if(restore){const target=document.querySelector(`[data-id="${CSS.escape(restore.id)}"] ${restore.checkbox?'.select-account':`[data-action="${restore.action}"]`}`);if(target&&!target.disabled)target.focus({preventScroll:true});}
  byId('account-count').textContent=`${visible.length} dari ${accounts.length} akun`;
  byId('scope-help').textContent=selected.size?`${selected.size} akun dipilih. Akun lain tidak terpengaruh.`:'Kontrol semua akun yang memenuhi syarat.';
  for(const [action,word] of [['start','Mulai'],['pause','Jeda'],['stop','Berhenti']])byId(action+'-label').textContent=selected.size?`${word} ${selected.size} akun terpilih`:`${word} Semua`;
  byId('selection-bar').hidden=!selected.size;byId('selection-count').textContent=`${selected.size} akun dipilih`;
  const scope=accounts.filter(a=>!selected.size||selected.has(a.id));
  for(const action of ['start','pause','stop'])document.querySelector(`[data-bulk="${action}"]`).disabled=offline||writing||!snapshot?.managed||!scope.some(a=>action==='start'?a.enabled&&['stopped','paused'].includes(a.status):action==='pause'?a.status==='running':['running','paused','connecting','attention'].includes(a.status));
  byId('add-account').disabled=offline||writing;
  byId('empty-state').hidden=visible.length!==0;
  if(!visible.length){byId('empty-state').innerHTML=offline?'<h3>Belum terhubung</h3><p>Menunggu data dari mesin ZeiFlow.</p>':accounts.length?'<h3>Tidak ada akun yang cocok</h3><p>Ubah pencarian atau tampilkan semua akun.</p><button class="btn" id="reset-filter">Hapus filter</button>':'<span class="empty-mark" aria-hidden="true">＋</span><h3>Tambahkan akun pertamamu</h3><p>Atur akun dan fitur, lalu mulai saat kamu siap.</p><button class="btn primary" id="empty-add">Tambah Akun</button>';byId('reset-filter')?.addEventListener('click',()=>{filter='all';byId('search').value='';render();});byId('empty-add')?.addEventListener('click',()=>openAccount());}
  document.body.classList.toggle('is-offline',offline);
  byId('connection-label').innerHTML=`<span class="dot"></span>${offline?'Terputus':'Terhubung'}`;
  byId('launcher-banner').hidden=!snapshot||snapshot.managed;
  byId('last-updated').textContent=lastUpdate?`Pembaruan terakhir ${lastUpdate.toLocaleTimeString('id-ID')}`:'Belum ada pembaruan';
}
async function refresh(){if(polling||appClosing)return;polling=true;try{snapshot=await api('/api/workspace');offline=false;lastUpdate=new Date();byId('connection-banner').hidden=true;byId('host').innerHTML=`${icon('terminal')}<span>Berjalan di <strong>${snapshot.host.mobile?'HP':'laptop'}</strong><small>${escapeHTML(snapshot.host.name)}</small></span>`;}catch(error){offline=true;byId('connection-banner').hidden=false;byId('connection-banner').textContent=`Koneksi dashboard belum tersedia. ${error.message} Status akun saat ini belum diketahui.`;}finally{polling=false;render();noticePanel.update(snapshot?.notifications||[],!offline);if(!offline)noticePanel.openHash(snapshot.accounts);}}
async function control(action,ids){
  if(offline||writing)return;
  writing=true;render();
  try{
  if(action==='start'){
    const targets=snapshot.accounts.filter(a=>(!ids||ids.includes(a.id))&&a.enabled&&['stopped','paused'].includes(a.status));
    if(!targets.length)return;
    let approved={};try{approved=JSON.parse(sessionStorage.getItem('zeiflow.workspace.review.v1')||'{}');}catch{}
    const reviews=await Promise.all(targets.map(async a=>{const cfg=await api(`/api/workspace/accounts/${a.id}/settings`);return {a,cfg,signature:JSON.stringify([cfg.revision,a.channels])};}));
    if(reviews.some(r=>approved[r.a.id]!==r.signature)){
      byId('start-summary').innerHTML=reviews.map(({a,cfg})=>{const active=activeFeatureNames(cfg.settings),risk=active.filter(name=>['Gems','Huntbot','Shop','Sell','Sacrifice','Open','Coinflip','Slots','Blackjack'].includes(name));return `<div class="review-account"><h3>${escapeHTML(a.name)}</h3><p>Channel: ${a.channels.map(escapeHTML).join(', ')}</p><p>Fitur aktif: ${active.map(escapeHTML).join(', ')||'Tidak ada'}</p>${risk.length?`<p class="risk-note">Memakai cash atau inventori: ${risk.map(escapeHTML).join(', ')}</p>`:''}</div>`;}).join('');
      const confirmed=await new Promise(resolve=>{const dlg=byId('start-dialog');dlg.returnValue='cancel';byId('confirm-start').onclick=()=>{dlg.close('start');};dlg.addEventListener('close',()=>resolve(dlg.returnValue==='start'),{once:true});dlg.showModal();});
      if(!confirmed)return;
    }
    for(const r of reviews)approved[r.a.id]=r.signature;
    try{sessionStorage.setItem('zeiflow.workspace.review.v1',JSON.stringify(approved));}catch{}
  }
  const data=await api('/api/workspace/control',{method:'POST',body:JSON.stringify({action,ids})});const count=data.results.filter(r=>r.changed).length;toast(action==='start'?`${count} akun diproses. Periksa status koneksinya.`:`${count} akun diperbarui.`);}catch(error){toast(error.message);}finally{writing=false;await refresh();}
}
function collectFeatures(cfg){const result=[];for(const [key,value] of Object.entries(cfg.commands||{})){if(value&&typeof value==='object'&&typeof value.enabled==='boolean')result.push({path:['commands',key,'enabled'],name:names[key]||key,description:descriptions[key]||'Menjalankan fitur sesuai konfigurasi.'});if(key==='sell_sac')for(const child of ['sell','sacrifice'])if(value?.[child])result.push({path:['commands',key,child,'enabled'],name:names[child],description:descriptions[child]});}for(const key of ['boss','reactionBot','level_grind','security'])if(typeof cfg[key]?.enabled==='boolean')result.push({path:[key,'enabled'],name:names[key],description:descriptions[key]||'Aktifkan sesuai kebutuhan.'});if(cfg.utilities?.autochannel)result.push({path:['utilities','autochannel','enabled'],name:names.autochannel,description:'Berpindah di antara channel akun ini.'});return result;}
function pathValue(cfg,path){return path.reduce((node,key)=>node?.[key],cfg);}
function activeFeatureNames(cfg){return collectFeatures(cfg).filter(f=>pathValue(cfg,f.path)).map(f=>f.name);}
function renderFeatures(){ZeiFlowSettingsForm.render(byId('feature-list'),draft,updateDirty);}
async function openFeatures(id){try{const data=await api(`/api/workspace/accounts/${id}/settings`);featureId=id;byId('copy-source').innerHTML='<option value="">Pilih akun sumber</option>'+snapshot.accounts.filter(a=>a.id!==id).map(a=>`<option value="${escapeHTML(a.id)}">${escapeHTML(a.name)}</option>`).join('');byId('acknowledge-security').hidden=!snapshot.accounts.find(a=>a.id===id)?.security_hold;settingsRevision=data.revision;byId('feature-title').textContent=`Pengaturan · ${data.account.name}`;byId('feature-state').textContent='Perubahan hanya untuk akun ini. Hentikan akun sebelum menyimpan; pengaturan berlaku saat Mulai berikutnya.';byId('feature-error').textContent='';setDraft(data.settings);byId('feature-dialog').showModal();}catch(error){toast(error.message);}}
async function openAccount(id=null){try{let a=null;if(id){const data=await api(`/api/workspace/accounts/${id}/settings`);a=data.account;}editId=id;const form=byId('account-form');form.reset();form.elements.name.value=a?.name||'';form.elements.channels.value=(a?.channels||[]).join(' ');form.elements.enabled.checked=a?.enabled??true;form.elements.token.required=!id;form.elements.proxy_id.innerHTML='<option value="">None (direct)</option>'+(snapshot?.proxies||[]).map(p=>`<option value="${escapeHTML(p.id)}">${escapeHTML(p.label)}</option>`).join('');if(a?.proxy_id&&!snapshot.proxies.some(p=>p.id===a.proxy_id)){const option=new Option('Proxy tersimpan (tidak tersedia)',a.proxy_id);form.elements.proxy_id.add(option);}form.elements.proxy_id.value=a?.proxy_id||'';byId('account-title').textContent=id?`Ubah akun · ${a.name}`:'Tambah Akun';byId('account-state').textContent='Disimpan tanpa menjalankan akun. Token lama dipertahankan bila kolomnya kosong.';byId('account-error').textContent='';accountDirty=false;byId('account-dialog').showModal();}catch(error){toast(error.message);}}
async function saveAccount(){const form=byId('account-form');if(!form.reportValidity())return false;const button=form.querySelector('[type=submit]');button.disabled=true;button.textContent='Menyimpan…';try{const payload={id:editId,revision:snapshot.revision,name:form.elements.name.value,token:form.elements.token.value,channels:form.elements.channels.value,enabled:form.elements.enabled.checked,proxy_id:form.elements.proxy_id.value||null};const data=await api('/api/workspace/accounts',{method:'POST',body:JSON.stringify(payload)});const newAccount=!editId;accountDirty=false;form.elements.token.value='';byId('account-dialog').close();await refresh();toast(data.message);if(newAccount)await openFeatures(data.id);return true;}catch(error){byId('account-error').textContent=error.message;return false;}finally{button.disabled=false;button.textContent='Simpan akun';}}
async function saveFeatures(){const button=byId('save-features');button.disabled=true;button.textContent='Menyimpan…';try{const invalid=byId('feature-list').querySelector(':invalid');if(invalid){invalid.reportValidity();throw new Error('Periksa kolom yang belum valid.');}const cfg=draft;if(!cfg||Array.isArray(cfg)||typeof cfg!=='object')throw new Error('Konfigurasi harus berupa JSON object.');const data=await api(`/api/workspace/accounts/${featureId}/settings`,{method:'POST',body:JSON.stringify({settings:cfg,revision:settingsRevision})});const saved=await api(`/api/workspace/accounts/${featureId}/settings`);settingsRevision=saved.revision;setDraft(saved.settings);byId('feature-error').textContent='';toast(data.message);await refresh();return true;}catch(error){byId('feature-error').textContent=error instanceof SyntaxError?'JSON belum valid. Perbaiki sebelum menyimpan.':error.message;return false;}finally{button.disabled=false;button.textContent='Simpan fitur';}}
async function guardedClose(dialog){if(dialog.id==='proxy-dialog'){if(proxyBusy)return false;if(proxyDirty&&!confirm('Buang perubahan proxy yang belum disimpan?'))return false;proxyDirty=false;dialog.close('cancel');return true;}const unsaved=dialog.id==='account-dialog'?accountDirty:dialog.id==='feature-dialog'&&featureDirty();if(!unsaved){dialog.close('cancel');if(dialog.id==='feature-dialog')draft=null;return true;}const choice=await new Promise(resolve=>{const guard=byId('dirty-dialog');guard.returnValue='stay';for(const [id,value] of [['dirty-save','save'],['dirty-discard','discard'],['dirty-stay','stay']])byId(id).onclick=()=>guard.close(value);guard.addEventListener('close',()=>resolve(guard.returnValue),{once:true});guard.showModal();});if(choice==='stay'||!choice)return false;if(choice==='save'&&!await(dialog.id==='account-dialog'?saveAccount():saveFeatures()))return false;accountDirty=false;if(dialog.id==='feature-dialog')draft=null;if(dialog.open)dialog.close('cancel');return true;}
async function loadHistory(){await ZeiFlowHistory.load(api);}
function navigate(){const view=['beranda','riwayat','backup','pengaturan'].includes(location.hash.slice(1))?location.hash.slice(1):'beranda';document.querySelectorAll('.workspace-view').forEach(section=>section.hidden=section.id!==`view-${view}`);document.querySelectorAll('.sidebar nav a,.bottom-nav a').forEach(link=>{const active=link.hash===`#${view}`;link.classList.toggle('active',active);if(active)link.setAttribute('aria-current','page');else link.removeAttribute('aria-current');});byId('page-name').textContent={beranda:'Beranda',riwayat:'Riwayat',backup:'Backup & Update',pengaturan:'Pengaturan'}[view];if(view==='pengaturan'){loadSecurityMonitor();loadProxyManager();networkPanel.load();}if(view==='riwayat')loadHistory();if(view==='backup'){loadBackups();loadUpdate();}if(snapshot&&!offline)noticePanel.openHash(snapshot.accounts);}
byId('summary').addEventListener('click',event=>{const b=event.target.closest('[data-filter]');if(b){filter=b.dataset.filter;render();}});
byId('search').addEventListener('input',render);
byId('cards').addEventListener('change',event=>{if(event.target.matches('.select-account')){const id=event.target.closest('[data-id]').dataset.id;event.target.checked?selected.add(id):selected.delete(id);render();}});
byId('cards').addEventListener('click',event=>{const b=event.target.closest('[data-action]');if(!b)return;const id=b.closest('[data-id]').dataset.id;if(b.dataset.action==='detail')openFeatures(id);else control(b.dataset.action,[id]).catch(error=>toast(error.message));});
document.querySelectorAll('[data-bulk]').forEach(b=>b.addEventListener('click',()=>control(b.dataset.bulk,selected.size?[...selected]:null).catch(error=>toast(error.message))));
byId('clear-selection').addEventListener('click',()=>{selected.clear();render();});byId('add-account').addEventListener('click',()=>openAccount());
byId('account-form').addEventListener('submit',event=>{event.preventDefault();saveAccount();});byId('account-form').addEventListener('input',()=>accountDirty=true);
byId('save-features').addEventListener('click',saveFeatures);byId('edit-account').addEventListener('click',async()=>{const id=featureId;if(await guardedClose(byId('feature-dialog')))openAccount(id);});
document.querySelectorAll('[data-close]').forEach(b=>b.addEventListener('click',()=>guardedClose(b.closest('dialog'))));for(const id of ['account-dialog','feature-dialog'])byId(id).addEventListener('cancel',event=>{event.preventDefault();guardedClose(byId(id));});
window.addEventListener('beforeunload',event=>{if(dirty()){event.preventDefault();event.returnValue='';}});window.addEventListener('hashchange',navigate);byId('refresh-history').addEventListener('click',loadHistory);


byId('acknowledge-security').addEventListener('click',async()=>{if(!confirm('Sudah menyelesaikan pemeriksaan atau verifikasi secara manual di Discord? Ini tidak menyelesaikan captcha. Akun tetap dijeda setelah konfirmasi.'))return;const button=byId('acknowledge-security');button.disabled=true;try{const data=await api(`/api/workspace/accounts/${featureId}/acknowledge`,{method:'POST',body:JSON.stringify({confirmed:true})});toast(data.message);button.hidden=true;await refresh();}catch(error){toast(error.message);}finally{button.disabled=false;}});

byId('copy-features').addEventListener('click',async()=>{
 const source=byId('copy-source').value;if(!source){toast('Pilih akun sumber terlebih dahulu.');return;}
 if(featureDirty()&&!confirm('Ganti perubahan fitur yang belum disimpan dengan salinan akun sumber?'))return;
 const button=byId('copy-features');button.disabled=true;
 try{const data=await api(`/api/workspace/accounts/${source}/settings`);
 ZeiFlowSettingsForm.copyFeatures(draft,data.settings);
 renderFeatures();updateDirty();toast('Salinan dimuat untuk ditinjau. Belum disimpan. Keamanan, token, channel dan proxy tidak disalin.');
 }catch(error){toast(error.message);}finally{button.disabled=false;}
});
byId('delete-account').addEventListener('click',async()=>{
 const account=snapshot.accounts.find(a=>a.id===featureId);if(!account)return;
 const name=prompt(`Hapus akun ${account.name}? Koneksi akan dihentikan. Backup, riwayat dan berkas fitur lama tetap disimpan. Ketik nama akun persis:`);
 if(name===null)return;if(name!==account.name){toast('Nama konfirmasi tidak cocok.');return;}
 const button=byId('delete-account');button.disabled=true;
 try{const data=await api(`/api/workspace/accounts/${account.id}`,{method:'DELETE',body:JSON.stringify({name,revision:snapshot.revision})});draft=null;byId('feature-dialog').close();selected.delete(account.id);await refresh();toast(data.message);}
 catch(error){toast(error.message);}finally{button.disabled=false;}
});

let backupBusy=false;
async function loadBackups(){
 try{const data=await api('/api/workspace/backups');byId('backup-list').innerHTML=data.backups.map(b=>`<article class="card card-body mb-3"><strong>${escapeHTML(b.id)}</strong>${b.valid?`<p class="form-note">${escapeHTML(new Date(b.created).toLocaleString('id-ID'))} · ${(b.bytes/1024).toFixed(1)} KB · ${b.kind==='before-restore'?'Pengaman sebelum pemulihan':b.kind==='before-update'?'Pengaman sebelum update':'Manual'}</p><p class="form-note">Isi: ${b.files.map(escapeHTML).join(', ')}</p><p class="form-note">Mengandung kredensial—simpan pribadi.</p><button class="btn" data-restore-backup="${escapeHTML(b.id)}" ${backupBusy?'disabled':''}>Pulihkan</button>`:`<p class="form-error">${escapeHTML(b.message)}</p>`}</article>`).join('')||'<p class="form-note">Belum ada backup workspace. Backup konfigurasi otomatis lama tetap tersedia di folder backups.</p>';}catch(error){byId('backup-status').textContent=error.message;}
}
async function backupOperation(action,id=null){
 if(backupBusy||offline)return;
 if(snapshot.accounts.some(a=>['running','paused','connecting','stopping'].includes(a.status))){toast('Hentikan semua akun terlebih dahulu; Jeda belum cukup.');return;}
 if(action==='restore'&&!confirm(`Pulihkan ${id}? Akun, pengaturan fitur, proxy dan riwayat yang tercantum akan diganti. Backup kondisi saat ini dibuat dahulu. Login tetap sama. Akun tidak otomatis berjalan.`))return;
 backupBusy=true;writing=true;render();byId('create-backup').disabled=true;byId('backup-status').textContent=action==='restore'?'Membuat cadangan pengaman dan memulihkan…':'Membuat backup…';await loadBackups();
 try{const data=await api('/api/workspace/backups',{method:'POST',body:JSON.stringify({action,id,confirmation:id})});byId('backup-status').textContent=action==='restore'?`${data.result.message} Backup pengaman: ${data.result.safety_backup}`:`Backup selesai: ${data.result.id}`;await refresh();}
 catch(error){byId('backup-status').textContent=error.message;}
 finally{backupBusy=false;writing=false;render();byId('create-backup').disabled=false;await loadBackups();}
}
byId('create-backup').addEventListener('click',()=>backupOperation('create'));
byId('backup-list').addEventListener('click',event=>{const button=event.target.closest('[data-restore-backup]');if(button)backupOperation('restore',button.dataset.restoreBackup);});



let updateState=null,updatePolling=false,updateTimer=null;
async function loadUpdate(){
 if(updatePolling||appClosing)return;updatePolling=true;
 try{const data=await api('/api/workspace/update');updateState=data.state;const active=['checking','updating','restarting'].includes(updateState.status);
 byId('update-status').textContent=updateState.message+(updateState.current?' Versi: '+updateState.current.slice(0,7):'')+(updateState.target&&updateState.available?' → '+updateState.target.slice(0,7):'')+(updateState.backup?' Backup pengaman: '+updateState.backup:'');
 byId('update-changes').innerHTML=(updateState.changes||[]).map(text=>`<li>${escapeHTML(text)}</li>`).join('');
 byId('check-update').disabled=active||updateState.status==='unavailable';byId('install-update').disabled=active||updateState.status!=='ready'||!updateState.available;
 byId('create-backup').disabled=active||backupBusy;
 if(active){clearTimeout(updateTimer);updateTimer=setTimeout(loadUpdate,2000);}
 }catch(error){byId('update-status').textContent='Mesin belum dapat dijangkau. Menunggu dashboard tersambung kembali…';clearTimeout(updateTimer);updateTimer=setTimeout(loadUpdate,3000);}
 finally{updatePolling=false;}
}
async function updateOperation(action){
 if(action==='install'){
 if(snapshot?.accounts.some(a=>['running','paused','connecting','stopping'].includes(a.status))){toast('Hentikan semua akun sebelum update.');return;}
 if(!confirm(`Pasang pembaruan ${updateState?.target?.slice(0,7)}? Backup dibuat dahulu. Dashboard dimulai ulang dan akun tetap berhenti.`))return;
 }
 byId('check-update').disabled=true;byId('install-update').disabled=true;
 try{await api('/api/workspace/update',{method:'POST',body:JSON.stringify({action,target:updateState?.target})});await loadUpdate();}
 catch(error){byId('update-status').textContent=error.message;byId('check-update').disabled=false;}
}
byId('check-update').addEventListener('click',()=>updateOperation('check'));
byId('install-update').addEventListener('click',()=>updateOperation('install'));


let securityRequest=0;
async function loadSecurityMonitor(){
 const request=++securityRequest;byId('security-monitor-status').textContent='Memuat status keamanan…';
 try{const data=await api('/api/workspace/security');if(request!==securityRequest)return;
 byId('security-monitor-cards').innerHTML=data.accounts.map(a=>{
 const state=labels[a.status]||['?','Belum diketahui'];const metric=(key,label)=>`<div><span>${label}</span><strong>${a.counters[key]===null?'Belum tersedia':Number(a.counters[key]).toLocaleString('id-ID')}</strong></div>`;
 return `<article class="card card-body ${a.security_hold?'needs-attention':''}"><div class="section-heading"><h3>${escapeHTML(a.name)}</h3><span class="status ${escapeHTML(a.status)}">${escapeHTML(state.join(' '))}</span></div><p class="form-note">Pemantauan: ${a.monitoring_enabled?'Aktif':'Nonaktif'}${a.observed?' · Statistik tercatat':' · Belum ada data runtime'}</p>${a.reason?`<p class="reason">${escapeHTML(a.reason)}</p>`:''}<div class="security-counters">${metric('warnings','Warning')}${metric('bans','Ban terdeteksi')}${metric('captchas','Captcha selesai')}</div><p class="form-note">Angka mengikuti statistik tersimpan; nol bukan jaminan akun bebas risiko.</p><ul class="security-events">${a.events.map(e=>`<li><time>${escapeHTML(e.time)}</time><span>${escapeHTML(e.title)}</span></li>`).join('')||'<li>Belum ada kejadian keamanan pada log proses ini.</li>'}</ul><button class="btn" data-security-detail="${escapeHTML(a.id)}">Buka Detail akun</button></article>`;
 }).join('')||'<p class="form-note">Belum ada akun tersimpan.</p>';
 byId('security-monitor-status').textContent=`Diperbarui ${new Date().toLocaleTimeString('id-ID')}. Isi pesan dan kredensial tidak ditampilkan.`;
 }catch(error){if(request!==securityRequest)return;byId('security-monitor-cards').replaceChildren();byId('security-monitor-status').textContent=`Status keamanan belum diketahui. ${error.message}`;}
}
byId('refresh-security').addEventListener('click',loadSecurityMonitor);
byId('security-monitor-cards').addEventListener('click',event=>{const button=event.target.closest('[data-security-detail]');if(button)openFeatures(button.dataset.securityDetail);});
setInterval(()=>{if(!appClosing&&!byId('view-pengaturan').hidden)loadSecurityMonitor();},5000);


let proxySnapshot=null,proxyEditId=null,proxyEditRevision=null,proxyBusy=false,proxyDirty=false;
async function loadProxyManager(){
 try{proxySnapshot=await api('/api/workspace/proxies');
 byId('proxy-list').innerHTML=proxySnapshot.proxies.map(p=>`<article class="card card-body proxy-card mt-3"><div class="section-heading"><h3>${escapeHTML(p.label||p.host)}</h3><span class="status ${p.status==='ok'?'running':p.status==='fail'?'attention':'stopped'}">${p.status==='ok'?'Uji berhasil':p.status==='fail'?'Uji gagal':'Belum diuji'}</span></div><p class="form-note">${escapeHTML(p.type)} · ${escapeHTML(p.host)}:${escapeHTML(p.port)} · ${p.enabled===false?'Nonaktif':'Aktif'}</p><p class="form-note">Autentikasi: ${p.has_password?'Password tersimpan':'Tanpa password'} · Terakhir diuji: ${p.last_check?escapeHTML(new Date(p.last_check).toLocaleString('id-ID')):'Belum pernah'}</p><p class="form-note">Dipakai: ${p.accounts.map(a=>escapeHTML(a.name)).join(', ')||'Belum ditugaskan'}</p><div class="dirty-actions"><button class="btn" data-proxy-edit="${escapeHTML(p.id)}" ${proxyBusy?'disabled':''}>Edit</button><button class="btn" data-proxy-test="${escapeHTML(p.id)}" ${proxyBusy||p.enabled===false?'disabled':''}>Uji koneksi</button><button class="btn danger" data-proxy-delete="${escapeHTML(p.id)}" ${proxyBusy||p.accounts.length?'disabled':''}>Hapus</button></div>${p.accounts.length?'<small class="text-secondary">Ubah penugasan akun dahulu sebelum menghapus proxy.</small>':''}</article>`).join('')||'<p class="form-note">Belum ada proxy. Akun tanpa proxy memakai koneksi direct.</p>';
 byId('proxy-status').textContent='Daftar proxy dimuat. Hasil uji hanya menunjukkan koneksi saat pengujian, bukan jaminan stabilitas atau bebas ban.';
 }catch(error){byId('proxy-status').textContent=error.message;byId('proxy-list').replaceChildren();}
}
function showProxy(id=null){
 if(proxyBusy||!proxySnapshot)return;const p=proxySnapshot.proxies.find(p=>p.id===id);proxyEditId=id;proxyEditRevision=proxySnapshot.revision;const form=byId('proxy-form');form.reset();
 for(const key of ['label','host','username'])form.elements[key].value=p?.[key]||'';
 form.elements.type.value=p?.type||'socks5';form.elements.port.value=p?.port||'';form.elements.enabled.checked=p?.enabled!==false;form.elements.password.value='';
 byId('proxy-title').textContent=id?'Edit proxy':'Tambah proxy';byId('proxy-form-error').textContent='';proxyDirty=false;byId('proxy-dialog').showModal();
}
async function proxyOperation(action,id=null){
 if(proxyBusy)return;if(action==='save'&&!byId('proxy-form').reportValidity())return;
 if(action==='delete'&&!confirm('Hapus proxy ini? Backup konfigurasi dibuat dahulu. Akun tidak diubah.'))return;
 const payload={action,id:id||proxyEditId,revision:action==='save'?proxyEditRevision:proxySnapshot.revision};
 if(action==='save'){const f=byId('proxy-form').elements;Object.assign(payload,{label:f.label.value,host:f.host.value.trim(),port:Number(f.port.value),type:f.type.value,username:f.username.value,password:f.password.value,enabled:f.enabled.checked,clear_password:f.clear_password.checked});}
 proxyBusy=true;byId('proxy-form').querySelector('[type="submit"]').disabled=true;byId('proxy-status').textContent=action==='test'?'Menguji koneksi…':'Memproses proxy…';
 try{const response=await api('/api/workspace/proxies',{method:'POST',body:JSON.stringify(payload)});if(action==='save'){proxyDirty=false;byId('proxy-form').elements.password.value='';byId('proxy-dialog').close();}toast(response.result.message);await refresh();}
 catch(error){byId('proxy-form-error').textContent=error.message;toast(error.message);}
 finally{proxyBusy=false;byId('proxy-form').querySelector('[type="submit"]').disabled=false;await loadProxyManager();}
}
byId('add-proxy').addEventListener('click',()=>showProxy());byId('refresh-proxies').addEventListener('click',loadProxyManager);
byId('proxy-form').addEventListener('input',()=>proxyDirty=true);byId('proxy-form').addEventListener('submit',event=>{event.preventDefault();proxyOperation('save');});
byId('proxy-list').addEventListener('click',event=>{const button=event.target.closest('[data-proxy-edit],[data-proxy-test],[data-proxy-delete]');if(!button)return;if(button.dataset.proxyEdit)showProxy(button.dataset.proxyEdit);else if(button.dataset.proxyTest)proxyOperation('test',button.dataset.proxyTest);else proxyOperation('delete',button.dataset.proxyDelete);});
byId('proxy-dialog').addEventListener('cancel',event=>{event.preventDefault();guardedClose(byId('proxy-dialog'));});


async function shutdownApplication(){
 if(appClosing||appStopped)return;
 if(!confirm('Matikan ZeiFlow sepenuhnya? Semua akun dihentikan, statistik dan riwayat disimpan, lalu dashboard ditutup. Untuk membuka kembali perlu menjalankan launcher.'))return;
 const button=byId('shutdown-app');button.disabled=true;appClosing=true;writing=true;render();clearTimeout(updateTimer);
 let saved=false;
 try{
  const started=await api('/api/workspace/shutdown',{method:'POST',body:JSON.stringify({confirmation:'MATIKAN'})});
  let state=started.state;
  for(let attempt=0;attempt<180;attempt++){
   byId('shutdown-status').textContent=state.message;
   if(state.status==='error')throw new Error(state.message);
   if(state.status==='closing')saved=true;
   await new Promise(resolve=>setTimeout(resolve,500));
   try{state=(await api('/api/workspace/shutdown')).state;}
   catch(error){
    if(saved){
     let reachable=false;
     try{await fetch('/api/launcher/health',{cache:'no-store'});reachable=true;}catch{}
     if(!reachable){appStopped=true;byId('shutdown-screen').hidden=false;return;}
    }
    throw error;
   }
  }
  throw new Error('Penutupan belum dapat dikonfirmasi. Periksa status mesin; jangan anggap data sudah tersimpan.');
 }catch(error){byId('shutdown-status').textContent=error.message;toast(error.message);}
 finally{if(!appStopped){appClosing=false;writing=false;button.disabled=false;await refresh();}}
}
byId('shutdown-app').addEventListener('click',shutdownApplication);


let authBusy=false;
async function dashboardAuthOperation(action){
 if(authBusy)return;const form=byId('dashboard-password-form');
 if(action==='password'&&!form.reportValidity())return;
 const current=form.elements.current_password.value;
 if(!current){byId('dashboard-auth-status').textContent='Isi password saat ini terlebih dahulu.';form.elements.current_password.focus();return;}
 if(action==='password'&&form.elements.new_password.value!==form.elements.confirmation.value){byId('dashboard-auth-status').textContent='Konfirmasi password baru tidak cocok.';return;}
 if(!confirm(action==='password'?'Ganti password dashboard dan cabut semua sesi? Kamu harus login kembali. Akun Discord tetap berjalan.':'Keluar dari seluruh perangkat, termasuk browser ini? Akun Discord tetap berjalan.'))return;
 authBusy=true;const controls=[...document.querySelectorAll('#dashboard-password-form button,#logout-all-devices')];controls.forEach(b=>b.disabled=true);byId('dashboard-auth-status').textContent='Menyimpan pengaturan login…';
 try{const payload={action,current_password:current};if(action==='password')Object.assign(payload,{new_password:form.elements.new_password.value,confirmation:form.elements.confirmation.value});const data=await api('/api/workspace/auth',{method:'POST',body:JSON.stringify(payload)});form.reset();byId('dashboard-auth-status').textContent=data.message;location.href='/login';}
 catch(error){byId('dashboard-auth-status').textContent=error.message;form.elements.current_password.value='';}
 finally{authBusy=false;controls.forEach(b=>b.disabled=false);}
}
byId('dashboard-password-form').addEventListener('submit',event=>{event.preventDefault();dashboardAuthOperation('password');});
byId('logout-all-devices').addEventListener('click',()=>dashboardAuthOperation('logout_all'));
const featureCopyPanel=ZeiFlowFeatureCopy.init(document,api,async data=>{toast(`${data.result.changed} akun diperbarui. ${data.message}`);await refresh();},busy=>{writing=busy;render();},key=>names[key]||key);
byId('bulk-copy-open').addEventListener('click',()=>{if(offline||writing)return;if(dirty()){toast('Simpan atau buang perubahan form sebelum menyalin fitur massal.');return;}if(snapshot.accounts.length<2){toast('Tambahkan minimal dua akun untuk menyalin fitur.');return;}featureCopyPanel.open(snapshot.accounts,selected);});
const noticePanel=ZeiFlowNotices.init(document,id=>{if(dirty()){toast('Simpan atau buang perubahan yang belum disimpan sebelum membuka Detail akun lain.');return;}byId('feature-dialog').open&&byId('feature-dialog').close();openFeatures(id);},toast,window);
const networkPanel=ZeiFlowNetwork.init(document,api,window);
navigate();refresh();setInterval(refresh,2500);

ZeiFlowProblemReport.init(document, api, navigator);
