'use strict';
const ZeiFlowNetwork = {
 init(doc, api, browser) {
  const get=id=>doc.getElementById(id), form=get('network-form');
  const enabled=get('network-enabled'), address=get('network-address');
  const save=get('network-save'), status=get('network-status'), link=get('network-url');
  let revision='', busy=false, dirty=false, request=0;
  form.addEventListener('input',()=>{dirty=true;});
  async function load() {
   if(busy||dirty)return;
   const current=++request;
   try {
    const {state}=await api('/api/workspace/network');
    if(current!==request||dirty||busy)return;
    save.disabled=!state.managed||state.restarting;
    if(!state.managed){status.textContent='Buka melalui launcher zeiflow untuk mengatur akses Wi-Fi.';return;}
    revision=state.revision;enabled.checked=state.configured_enabled;address.value=state.configured_address;
    link.hidden=!state.url;link.textContent=state.url||'';if(state.url)link.href=state.url;else link.removeAttribute('href');
    status.textContent=state.config_error?'Pengaturan jaringan tidak valid. Isi ulang lalu Simpan untuk memperbaiki.':state.restarting?'Dashboard sedang restart…':state.enabled?'Akses Wi-Fi aktif. Buka alamat di atas dari laptop pada Wi-Fi yang sama; login wajib.':'Akses lokal saja. Perangkat lain belum dapat membuka dashboard.';
   } catch(error){if(current!==request||busy)return;status.textContent='Status jaringan tidak tersedia. Muat ulang sebelum mengubahnya.';save.disabled=true;link.hidden=true;}
  }
  form.addEventListener('submit',async event=>{
   event.preventDefault();if(busy)return;
   if(!browser.confirm(enabled.checked?'Aktifkan akses HTTP dari Wi-Fi tepercaya dan restart dashboard? Hentikan semua akun terlebih dahulu. Jangan gunakan port forwarding.':'Simpan mode lokal dan restart dashboard? Akses laptop ke HP akan terputus. Hentikan semua akun terlebih dahulu.'))return;
   busy=true;++request;save.disabled=true;link.hidden=true;
   try {
    await api('/api/workspace/network',{method:'POST',body:JSON.stringify({enabled:enabled.checked,address:address.value,revision,confirmation:enabled.checked?'WIFI':''})});
    dirty=false;
    const remote=!['127.0.0.1','localhost'].includes(browser.location.hostname);
    status.textContent=remote&&!enabled.checked?'Mode lokal disimpan. Akses laptop akan terputus; buka 127.0.0.1:8000 melalui browser HP.':'Pengaturan disimpan. Dashboard restart; muat ulang halaman beberapa detik lagi. Akun tetap berhenti.';
    if(!remote||enabled.checked)browser.setTimeout(()=>browser.location.reload(),4000);
   } catch(error){status.textContent=error.message;busy=false;save.disabled=false;}
  });
  get('network-refresh').addEventListener('click',()=>{if(!dirty||browser.confirm('Buang perubahan jaringan yang belum disimpan dan muat ulang?')){dirty=false;load();}});
  return {load};
 }
};
if(typeof module!=='undefined')module.exports=ZeiFlowNetwork;
