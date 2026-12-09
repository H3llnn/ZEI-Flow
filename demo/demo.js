// Synthetic data only. No fetch, account tokens or backend actions. Only appearance preferences use local storage.
const profiles = [
    {name:'Alpha',status:'Ready',channel:'#demo-lounge',sessions:4,events:730,note:'Profil contoh siap. Tidak ada tugas yang dijalankan.'},
    {name:'Beta',status:'Paused',channel:'#demo-garden',sessions:5,events:318,note:'Profil contoh dijeda untuk peninjauan manual.'},
    {name:'Gamma',status:'Offline',channel:'#demo-hub',sessions:3,events:200,note:'Profil contoh tidak terhubung. Tidak ada koneksi akun.'}
];
const sidebar = document.getElementById('demo-sidebar');
const menu = document.getElementById('menu-toggle');
const overlay = document.querySelector('.demo-overlay');
function closeMenu(){sidebar.classList.remove('is-open');overlay.hidden=true;menu.setAttribute('aria-expanded','false');}
menu.addEventListener('click',()=>{const open=!sidebar.classList.contains('is-open');sidebar.classList.toggle('is-open',open);overlay.hidden=!open;menu.setAttribute('aria-expanded',String(open));});
overlay.addEventListener('click',closeMenu);
document.addEventListener('keydown',e=>{if(e.key==='Escape'){closeMenu();menu.focus();}});
function showPage(){const requested=location.hash.slice(1);const id=['overview','profiles','settings','history'].includes(requested)?requested:'overview';for(const name of ['overview','profiles','settings','history'])document.getElementById(name).hidden=name!==id;document.querySelectorAll('.demo-sidebar nav a').forEach(a=>{if(a.hash==='#'+id)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');});closeMenu();window.scrollTo(0,0);}
window.addEventListener('hashchange',showPage);
const search=document.getElementById('profile-search'),status=document.getElementById('profile-status'),grid=document.getElementById('profile-grid');
function element(tag,text,className){const el=document.createElement(tag);el.textContent=text;if(className)el.className=className;return el;}
function renderProfiles(){
    const query=search.value.trim().toLowerCase();
    const filtered=profiles.filter(p=>(status.value==='all'||p.status===status.value)&&(p.name+' '+p.channel).toLowerCase().includes(query));
    grid.replaceChildren();
    for(const p of filtered){
        const card=element('article','','zf-card');
        const top=element('div','','demo-profile-top');
        top.append(element('span',p.name[0],'demo-avatar'),element('h2',p.name),element('span',p.status,'zf-status zf-'+p.status.toLowerCase()));
        const stats=element('dl','','demo-profile-stats');
        for(const [label,value] of [['Sessions',p.sessions],['Events',p.events]]){const group=element('div','');group.append(element('dt',label),element('dd',String(value)));stats.append(group);}
        const detail=element('details','');detail.append(element('summary','Detail profil contoh'),element('p',p.note,'demo-profile-detail'));
        card.append(top,element('p',p.channel,'demo-profile-channel'),stats,detail);grid.append(card);
    }
    document.getElementById('profile-count').textContent=filtered.length+' dari '+profiles.length+' profil contoh';
    document.getElementById('profile-empty').hidden=filtered.length!==0;
}
search.addEventListener('input',renderProfiles);status.addEventListener('change',renderProfiles);
document.getElementById('reset-filters').addEventListener('click',()=>{search.value='';status.value='all';renderProfiles();search.focus();});
showPage();renderProfiles();

const appearanceKey='zeiflow.demo.appearance.v1';
const appearanceForm=document.getElementById('appearance-form');
const textSize=document.getElementById('text-size');
const density=document.getElementById('card-density');
const feedback=document.getElementById('settings-feedback');
function applyAppearance(value){
    const settings={textSize:value?.textSize==='large'?'large':'standard',density:value?.density==='compact'?'compact':'comfortable'};
    textSize.value=settings.textSize;density.value=settings.density;
    document.body.classList.toggle('demo-text-large',settings.textSize==='large');
    document.body.classList.toggle('demo-compact',settings.density==='compact');
    return settings;
}
try{applyAppearance(JSON.parse(localStorage.getItem(appearanceKey)));}
catch{applyAppearance(null);feedback.textContent='Penyimpanan browser tidak tersedia atau data tidak valid. Default diterapkan.';}
appearanceForm.addEventListener('submit',e=>{
    e.preventDefault();
    const value=applyAppearance({textSize:textSize.value,density:density.value});
    try{localStorage.setItem(appearanceKey,JSON.stringify(value));feedback.textContent='Tampilan tersimpan di browser ini.';}
    catch{feedback.textContent='Tampilan diterapkan untuk sesi ini; penyimpanan browser tidak tersedia.';}
});
document.getElementById('reset-appearance').addEventListener('click',()=>{
    applyAppearance(null);
    try{localStorage.removeItem(appearanceKey);feedback.textContent='Tampilan kembali ke default.';}
    catch{feedback.textContent='Default diterapkan untuk sesi ini; penyimpanan browser tidak tersedia.';}
});

const historyEvents=[
    {time:'12:57',profile:'Alpha',type:'session',title:'Session started',message:'Sesi contoh baru dibuka pada profil Alpha.'},
    {time:'12:41',profile:'Beta',type:'status',title:'Profile paused',message:'Profil Beta dijeda untuk peninjauan manual.'},
    {time:'12:19',profile:'Gamma',type:'status',title:'Profile went offline',message:'Profil Gamma tidak terhubung.'},
    {time:'11:45',profile:'Alpha',type:'session',title:'Session completed',message:'Sesi contoh Alpha selesai.'},
    {time:'11:20',profile:'Beta',type:'session',title:'Session started',message:'Sesi contoh Beta dimulai.'},
    {time:'10:00',profile:'Gamma',type:'session',title:'Session started',message:'Sesi contoh Gamma dimulai.'}
];
const historySearch=document.getElementById('history-search');
const historyProfile=document.getElementById('history-profile');
const historyType=document.getElementById('history-type');
function renderHistory(){
    const query=historySearch.value.trim().toLowerCase();
    const filtered=historyEvents.filter(e=>(historyProfile.value==='all'||e.profile===historyProfile.value)&&(historyType.value==='all'||e.type===historyType.value)&&(e.title+' '+e.message+' '+e.profile).toLowerCase().includes(query));
    const list=document.getElementById('history-list');list.replaceChildren();
    for(const event of filtered){
        const item=element('li','','zf-card demo-event');
        const time=element('time',event.time);time.dateTime='2026-12-09T'+event.time+':00+07:00';
        const content=element('div','');content.append(element('h2',event.title),element('p',event.profile+' · '+event.message));
        item.append(time,content,element('span',event.type==='session'?'Session':'Status','demo-event-type'));list.append(item);
    }
    document.getElementById('history-count').textContent=filtered.length+' dari '+historyEvents.length+' aktivitas contoh · terbaru dahulu';
    document.getElementById('history-empty').hidden=filtered.length!==0;
}
historySearch.addEventListener('input',renderHistory);
historyProfile.addEventListener('change',renderHistory);historyType.addEventListener('change',renderHistory);
document.getElementById('reset-history').addEventListener('click',()=>{historySearch.value='';historyProfile.value='all';historyType.value='all';renderHistory();historySearch.focus();});
renderHistory();
