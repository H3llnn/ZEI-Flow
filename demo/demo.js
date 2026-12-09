// Synthetic data only. No fetch, account tokens, storage or backend actions.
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
function showPage(){const id=location.hash==='#profiles'?'profiles':'overview';document.getElementById('overview').hidden=id!=='overview';document.getElementById('profiles').hidden=id!=='profiles';document.querySelectorAll('.demo-sidebar nav a').forEach(a=>{if(a.hash==='#'+id)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');});closeMenu();window.scrollTo(0,0);}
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
