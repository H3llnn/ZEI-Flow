/* Read-only presentation of existing history analytics. No database writes. */
(function(root){
 'use strict';
 const esc=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const number=value=>Number.isFinite(Number(value))?Number(value):0;
 const fmt=value=>number(value).toLocaleString('id-ID');
 function selectSessions(data,id='all',search=''){
  const query=search.trim().toLocaleLowerCase('id-ID');
  return data.filter(s=>(id==='all'||String(s.id)===id)&&(`Sesi ${s.id} ${s.date||''} ${s.end_time?'Selesai':'Belum tercatat selesai'}`).toLocaleLowerCase('id-ID').includes(query));
 }
 function sum(sessions){return sessions.reduce((total,s)=>{for(const k of ['hunts','battles','commands','captchas'])total[k]+=number(s.stats?.[k]);return total;},{hunts:0,battles:0,commands:0,captchas:0});}
 function requestURL(start,end){if(start&&end&&start>end)throw new Error('Tanggal awal harus sebelum atau sama dengan tanggal akhir.');const params=new URLSearchParams();if(start)params.set('start_date',start);if(end)params.set('end_date',end);return '/api/history/analytics'+(params.size?'?'+params:'');}
 function frame(content,title,width=640){return `<svg class="history-svg" style="min-width:${width}px" viewBox="0 0 ${width} 250" role="img" aria-label="${esc(title)}"><title>${esc(title)}</title>${content}</svg>`;}
 function activity(sessions){
  if(!sessions.length)return '<p class="history-chart-empty">Tidak ada sesi yang cocok.</p>';
  const max=Math.max(1,...sessions.flatMap(s=>['hunts','battles','captchas'].map(k=>number(s.stats?.[k]))));
  const width=Math.max(640,sessions.length*65+70),step=(width-70)/sessions.length;
  let marks=`<path d="M50 20V210H${width-10}" class="history-axis"/>`;
  for(let t=0;t<=4;t++){const y=210-t*45;marks+=`<path d="M50 ${y}H${width-10}" class="history-grid"/><text x="44" y="${y+4}" text-anchor="end">${esc(fmt(max*t/4))}</text>`;}
  sessions.forEach((s,i)=>{const x=55+i*step;['hunts','battles','captchas'].forEach((key,j)=>{const v=number(s.stats?.[key]),height=Math.max(0,v)/max*180;marks+=`<rect x="${x+j*15}" y="${210-height}" width="12" height="${height}" class="series-${j+1}"><title>Sesi ${esc(s.id)} · ${key}: ${esc(v)}</title></rect>`;});marks+=`<text x="${x+20}" y="232" text-anchor="middle">S${esc(s.id)}</text>`;});
  return frame(marks,'Hunt, Battle dan captcha per sesi',width);
 }
 function cashChart(rows){
  if(!rows.length)return '<p class="history-chart-empty">Tidak ada catatan cash pada rentang tanggal ini.</p>';
  const values=rows.map(r=>number(r.amount)),min=Math.min(0,...values),max=Math.max(1,...values),range=max-min||1;
  const coords=rows.map((r,i)=>[55+(rows.length===1?280:i/(rows.length-1)*560),210-(values[i]-min)/range*180]);
  let marks='<path d="M55 20V210H625" class="history-axis"/>';
  for(let t=0;t<=4;t++){const y=210-t*45;marks+=`<path d="M55 ${y}H625" class="history-grid"/><text x="49" y="${y+4}" text-anchor="end">${esc(fmt(min+range*t/4))}</text>`;}
  marks+=`<polyline points="${coords.map(p=>p.join(',')).join(' ')}" class="cash-line"/>`;
  coords.forEach(([x,y],i)=>{marks+=`<circle cx="${x}" cy="${y}" r="3" class="cash-point"><title>${esc(rows[i].timestamp)} · ${esc(fmt(values[i]))}</title></circle>`;});
  marks+=`<text x="55" y="233">${esc(rows[0].timestamp)}</text><text x="625" y="247" text-anchor="end">${esc(rows[rows.length-1].timestamp)}</text>`;
  return frame(marks,'Cash menurut urutan pencatatan; jarak titik bukan durasi waktu');
 }
 function composition(totals){
  const items=[['Hunt',totals.hunts],['Battle',totals.battles],['Perintah lain',Math.max(0,totals.commands-totals.hunts-totals.battles)]];
  const max=Math.max(1,...items.map(x=>x[1]));
  return items.map(([label,value],i)=>`<div class="composition-row"><span>${label}</span><div class="composition-track"><div class="series-${i+1}" style="width:${Math.max(0,value)/max*100}%"></div></div><strong>${fmt(value)}</strong></div>`).join('');
 }
 function init(){
  const $=id=>document.getElementById(id);if(!$('workspace-history'))return;
  let data=null,request=0,page=0,cashPage=0,api=null;
  function render(){
   if(!data)return;
   const selected=selectSessions(data.sessions,$('history-session').value,$('history-search-new').value),totals=sum(selected),all=data.totals;
   $('history-totals').innerHTML=[['Sesi',all.total_sessions],['Hunt',all.all_time_hunts],['Battle',all.all_time_battles],['Perintah',all.all_time_commands],['Captcha',all.all_time_captchas]].map(([name,value])=>`<div class="card card-body"><small>${name} · seluruh waktu</small><strong>${fmt(value)}</strong></div>`).join('');
   $('history-selection').textContent=`${selected.length} sesi cocok · ${fmt(totals.hunts)} Hunt · ${fmt(totals.battles)} Battle · ${fmt(totals.commands)} perintah · ${fmt(totals.captchas)} captcha`;
   const plotted=selected.slice(-30);$('history-activity').innerHTML=activity(plotted);$('history-activity-note').textContent=`${plotted.length} sesi terbaru dari ${selected.length} sesi yang cocok. Semua sesi dapat dibaca pada daftar di bawah.`;
   $('history-composition').innerHTML=composition(totals);
   const cash=data.cash_history.slice(-500);$('history-cash').innerHTML=cashChart(cash);$('history-cash-note').textContent=`${cash.length} dari ${data.cash_history.length} catatan terakhir. Mengikuti tanggal, tidak mengikuti filter sesi/pencarian. Jarak titik menunjukkan urutan pencatatan, bukan durasi.`;
   const ordered=selected.slice().reverse(),pages=Math.max(1,Math.ceil(ordered.length/30));page=Math.min(page,pages-1);
   $('history-content').innerHTML=ordered.slice(page*30,page*30+30).map(s=>`<article class="history-row"><div><strong>Sesi ${esc(s.id)}</strong><small>${esc(s.date||'Tanggal tidak tersedia')} · ${s.start_time?new Date(s.start_time*1000).toISOString().slice(11,19):'Waktu tidak tersedia'} · ${s.end_time?'Selesai':'Belum tercatat selesai'}</small></div><span>${fmt(s.stats?.hunts)} Hunt · ${fmt(s.stats?.battles)} Battle · ${fmt(s.stats?.commands)} perintah · ${fmt(s.stats?.captchas)} captcha</span></article>`).join('')||'<p class="form-note">Tidak ada sesi yang cocok.</p>';
   $('history-page').textContent=`Halaman ${page+1} / ${pages}`;$('history-prev').disabled=page===0;$('history-next').disabled=page>=pages-1;
   const cashRows=data.cash_history.slice().reverse(),cashPages=Math.max(1,Math.ceil(cashRows.length/30));cashPage=Math.min(cashPage,cashPages-1);
   $('history-cash-table').innerHTML=cashRows.slice(cashPage*30,cashPage*30+30).map(r=>`<tr><td>${esc(r.timestamp)}</td><td>${fmt(r.amount)}</td></tr>`).join('')||'<tr><td colspan="2">Belum ada catatan cash.</td></tr>';
   $('cash-page').textContent=`Halaman ${cashPage+1} / ${cashPages}`;$('cash-prev').disabled=cashPage===0;$('cash-next').disabled=cashPage>=cashPages-1;
  }
  async function load(fetchAPI){if(fetchAPI)api=fetchAPI;if(!api)return;const id=++request;$('history-status-new').textContent='Memuat riwayat lokal…';$('history-results').hidden=true;try{const url=requestURL($('history-start').value,$('history-end').value);const received=await api(url);if(id!==request)return;if(!Array.isArray(received.sessions)||!Array.isArray(received.cash_history)||!received.totals)throw new Error('Format riwayat tidak valid.');data=received;const old=$('history-session').value;$('history-session').replaceChildren(new Option('Semua sesi dalam rentang','all'));data.sessions.forEach(s=>$('history-session').add(new Option(`Sesi ${s.id} · ${s.date||'Tanpa tanggal'}`,String(s.id))));if([...$('history-session').options].some(o=>o.value===old))$('history-session').value=old;page=0;cashPage=0;render();$('history-results').hidden=false;$('history-status-new').textContent='Riwayat dimuat dari database lokal. Tanggal/waktu mengikuti nilai tersimpan. Data lama tidak memiliki identitas akun per sesi.';}catch(error){if(id===request){data=null;$('history-status-new').textContent=error.message;}}}
  for(const name of ['history-start','history-end'])$(name).addEventListener('change',()=>load());
  for(const name of ['history-session','history-search-new'])$(name).addEventListener('input',()=>{page=0;render();});
  $('history-reset').addEventListener('click',()=>{for(const name of ['history-start','history-end','history-search-new'])$(name).value='';$('history-session').value='all';load();});
  for(const [id,change] of [['history-prev',-1],['history-next',1]])$(id).addEventListener('click',()=>{page+=change;render();});
  for(const [id,change] of [['cash-prev',-1],['cash-next',1]])$(id).addEventListener('click',()=>{cashPage+=change;render();});
  return {load};
 }
 const exported={selectSessions,sum,requestURL,activity,cashChart,composition};
 if(typeof module!=='undefined'&&module.exports)module.exports=exported;
 else root.ZeiFlowHistory=init();
})(typeof window==='undefined'?globalThis:window);
