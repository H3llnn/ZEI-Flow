'use strict';
const ZeiFlowNotices={
 accountFromHash(hash){return /^#akun\/(acc_[a-f0-9]{24})$/.exec(hash)?.[1]||null;},
 init(doc,openDetail,toast,browser){
  const list=doc.getElementById('notification-list'),count=doc.getElementById('notification-count');
  let seen=new Set(),handledHash='',signature='';
  function update(notices,online){
   const next=online?JSON.stringify(notices):'offline';
   if(next===signature)return;
   signature=next;
   list.replaceChildren();
   if(!online){count.textContent='?';const item=doc.createElement('p');item.textContent='Koneksi terputus. Status masalah belum diketahui.';list.append(item);return;}
   count.textContent=String(notices.length);
   const current=new Set(notices.map(item=>item.id)),fresh=notices.filter(item=>!seen.has(item.id));
   seen=current;
   for(const notice of notices){
    const item=doc.createElement('article'),title=doc.createElement('strong'),message=doc.createElement('p'),button=doc.createElement('button');
    title.textContent=notice.name+' · '+notice.title;message.textContent=notice.message;button.textContent='Buka Detail akun';button.className='btn wide';button.type='button';
    button.addEventListener('click',()=>openDetail(notice.account_id));item.append(title,message,button);list.append(item);
   }
   if(!notices.length){const item=doc.createElement('p');item.textContent='Tidak ada masalah akun yang memerlukan tindakan.';list.append(item);}
   if(fresh.length)toast(`${fresh.length} masalah akun baru memerlukan tindakan. Buka Notifikasi untuk melihat Detail.`);
  }
  function openHash(accounts){
   const hash=browser.location.hash,key=ZeiFlowNotices.accountFromHash(hash);
   if(!key){handledHash='';return;}
   if(hash===handledHash)return;
   handledHash=hash;
   if(accounts.some(account=>account.id===key))openDetail(key);
   else toast('Akun dari notifikasi tidak ditemukan pada instalasi ini.');
  }
  return {update,openHash};
 }
};
if(typeof module!=='undefined')module.exports=ZeiFlowNotices;
