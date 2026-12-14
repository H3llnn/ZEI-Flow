'use strict';
const ZeiFlowFeatureCopy={
 init(doc,api,done,busyChanged,label){
  const get=id=>doc.getElementById(id),dialog=get('bulk-copy-dialog'),source=get('bulk-copy-source'),targets=get('bulk-copy-targets');
  const preview=get('bulk-copy-preview'),confirm=get('bulk-copy-confirm'),ack=get('bulk-copy-ack'),status=get('bulk-copy-status'),review=get('bulk-copy-review');
  let accounts=[],plan=null,busy=false,generation=0;
  const ids=()=>[...targets.querySelectorAll('input:checked')].map(input=>input.value);
  function invalidate(){++generation;plan=null;ack.checked=false;confirm.disabled=true;review.replaceChildren();preview.disabled=busy||!source.value||!ids().length;status.textContent='Pilihan berubah. Buat pratinjau baru sebelum mengonfirmasi.';}
  function renderTargets(selected){
   targets.replaceChildren();
   for(const account of accounts.filter(a=>a.id!==source.value)){
    const row=doc.createElement('label'),input=doc.createElement('input'),text=doc.createElement('span');
    input.type='checkbox';input.value=account.id;input.checked=selected.has(account.id);
    text.textContent=account.name+(['running','paused','connecting','stopping'].includes(account.status)?' · hentikan sebelum menyimpan':'');
    row.append(input,text);targets.append(row);
   }
  }
  source.addEventListener('change',()=>{const selected=new Set(ids());renderTargets(selected);invalidate();});
  targets.addEventListener('change',invalidate);
  ack.addEventListener('change',()=>{confirm.disabled=busy||!plan||!ack.checked;});
  preview.addEventListener('click',async()=>{
   if(busy||!source.value||!ids().length)return;
   invalidate();const current=generation,payload={source:source.value,targets:ids()};busy=true;preview.disabled=true;ack.disabled=true;status.textContent='Menyiapkan pratinjau tanpa menyimpan…';
   try{
    const data=await api('/api/workspace/features/copy',{method:'POST',body:JSON.stringify({action:'preview',...payload})});
    if(current!==generation)return;
    plan={...payload,plan:data.preview.plan};review.replaceChildren();
    for(const target of data.preview.targets){
     const card=doc.createElement('article'),title=doc.createElement('strong'),description=doc.createElement('p');
     title.textContent=target.name;const counts=new Map();for(const path of target.changes){const parts=path.split('.'),name=label(parts[0]==='commands'?parts[1]:parts[0]);counts.set(name,(counts.get(name)||0)+1);}
     description.textContent=target.count?`${target.count} pengaturan berubah: `+[...counts].map(([name,n])=>`${name} (${n})`).join(', '):'Sudah sama; tidak ada file yang akan ditulis.';
     card.append(title,description);review.append(card);
    }
    status.textContent='Pratinjau siap. Belum disimpan. Centang persetujuan lalu konfirmasikan.';
   }catch(error){status.textContent=error.message;}
   finally{busy=false;ack.disabled=false;preview.disabled=!source.value||!ids().length;}
  });
  confirm.addEventListener('click',async()=>{
   if(busy||!plan||!ack.checked)return;
   busy=true;busyChanged(true);preview.disabled=true;confirm.disabled=true;source.disabled=true;targets.querySelectorAll('input').forEach(input=>input.disabled=true);status.textContent='Mencadangkan dan menyimpan salinan…';
   try{
    const data=await api('/api/workspace/features/copy',{method:'POST',body:JSON.stringify({action:'apply',...plan,confirmation:'SALIN'})});
    dialog.close();await done(data);
   }catch(error){invalidate();status.textContent=error.message+' Buat pratinjau lagi sebelum mencoba ulang.';}
   finally{busy=false;busyChanged(false);source.disabled=false;targets.querySelectorAll('input').forEach(input=>input.disabled=false);preview.disabled=!source.value||!ids().length;}
  });
  get('bulk-copy-close').addEventListener('click',()=>{if(!busy)dialog.close();});
  dialog.addEventListener('cancel',event=>{if(busy)event.preventDefault();});
  return {open(rows,selected=new Set()){
   accounts=rows;source.replaceChildren();const empty=doc.createElement('option');empty.value='';empty.textContent='Pilih akun sumber';source.append(empty);
   for(const account of accounts){const option=doc.createElement('option');option.value=account.id;option.textContent=account.name;source.append(option);}
   source.value='';renderTargets(selected);invalidate();status.textContent='Hanya pengaturan sumber yang sudah disimpan yang disalin. Hentikan seluruh akun tujuan sebelum konfirmasi.';dialog.showModal();
  }};
 }
};
if(typeof module!=='undefined')module.exports=ZeiFlowFeatureCopy;
