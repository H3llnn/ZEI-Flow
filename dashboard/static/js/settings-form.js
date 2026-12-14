/* Typed, lossless configuration form. No account/token persistence here. */
(function (root) {
    'use strict';
    const labels = {core:'Dasar',commands:'Fitur',enabled:'Aktif',prefix:'Prefix perintah',monitor_bot_id:'ID bot yang dipantau',cooldown:'Cooldown',interval:'Interval',interval_min:'Interval (menit)',interval_h:'Interval (jam)',interval_s:'Interval (detik)',use_shortform:'Gunakan singkatan',targets:'Target',channels:'Daftar Channel ID',amount:'Jumlah',cash_to_spend:'Budget cash',upgrade:'Upgrade',priorities:'Prioritas upgrade',efficiency:'Efisiensi',duration:'Durasi',cost:'Biaya',gain:'Hasil',exp:'Pengalaman',radar:'Radar',order:'Urutan',lowestToHighest:'Dari tier terendah',tiers:'Tier gem',types:'Jenis gem',use_gems_set:'Gunakan set gem',min_cash_trigger:'Pemicu cash minimum',type:'Jenis item',crate:'Crate',lootbox:'Lootbox',auto_solve:'Selesaikan quest otomatis',use_alt_account:'Gunakan akun pendamping',active_commands:'Daftar perintah',itemsToBuy:'Jumlah item dibeli',security:'Keamanan',notifications:'Notifikasi',desktop:'Laptop / desktop',mobile:'HP',sound:'Bunyi',title:'Judul',toast:'Toast',tts:'Teks ke suara',vibrate:'Getaran',time:'Durasi',position:'Posisi',bg_color:'Warna latar',text_color:'Warna teks',webhook:'Webhook',url:'Alamat URL',open_captcha_url_on_pc:'Buka verifikasi di laptop',open_captcha_url_on_mobile:'Buka verifikasi di HP',captcha_solver:'Layanan captcha',service:'Layanan',stealth:'Typing dan jeda',typing_enabled:'Typing aktif',speed_preset:'Preset kecepatan',speed_custom:'Kecepatan khusus',reaction_min:'Waktu reaksi minimum',reaction_max:'Waktu reaksi maksimum',key_delay_min:'Jeda tombol minimum',key_delay_max:'Jeda tombol maksimum',enter_delay_min:'Jeda Enter minimum',enter_delay_max:'Jeda Enter maksimum',mistake_rate:'Tingkat kesalahan',human_break:'Jeda berkala',duration_min:'Durasi (menit)',reactionBot:'Reaction Bot',hunt_and_battle:'Hunt dan Battle',pray_and_curse:'Pray dan Curse',boss:'Boss',ignore_guilds:'Server yang dilewati',join_all_guilds:'Ikuti semua server',join_chance:'Peluang bergabung',level_grind:'Level Grind',max_length:'Panjang maksimum',min_length:'Panjang minimum',utilities:'Utilitas',autochannel:'Pergantian channel',gambling:'Gambling',min_balance:'Saldo minimum',max_balance:'Saldo maksimum',bet_strategy:'Strategi taruhan',max_bet:'Taruhan maksimum',sell_sac:'Sell / Sacrifice',sell:'Sell',sacrifice:'Sacrifice',huntbot:'Huntbot',gems:'Gems',quest:'Quest',open:'Open',rpp:'RPP',shop:'Shop',owo:'OwO',hunt:'Hunt',battle:'Battle',daily:'Daily',pray:'Pray',curse:'Curse',cookie:'Cookie',giveaway:'Giveaway',coinflip:'Coinflip',slots:'Slots',blackjack:'Blackjack',id:'ID target',ping:'Mention target',common:'Common',uncommon:'Uncommon',rare:'Rare',epic:'Epic',mythical:'Mythical',legendary:'Legendary',fabled:'Fabled',empoweredGem:'Empowered Gem',huntGem:'Hunt Gem',luckyGem:'Lucky Gem',specialGem:'Special Gem'};
    const options = {speed_preset:['slow','medium','fast'],bet_strategy:['flat','martingale'],side:['h','t'],position:['top','middle','bottom']};
    const esc = value => String(value).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    const label = key => labels[key] || key.replace(/_/g,' ').replace(/([a-z])([A-Z])/g,'$1 $2');
    function entries(config) {
        const result=[];
        function walk(value,path) {
            if(value!==null && typeof value==='object') {
                if(Array.isArray(value) && value.every(v=>v===null||typeof v!=='object')) result.push({path,value});
                else Object.keys(value).forEach(key=>walk(value[key],path.concat(key)));
            } else result.push({path,value});
        }
        walk(config,[]);return result;
    }
    function apply(config,path,value) {
        let node=config;for(const key of path.slice(0,-1))node=node[key];
        node[path[path.length-1]]=value;
    }
    function parse(raw,original) {
        if(typeof original==='boolean')return Boolean(raw);
        if(typeof original==='number'){
            if(String(raw).trim()===''||!Number.isFinite(Number(raw)))throw new Error('Isi angka yang valid.');
            const n=Number(raw);if(Number.isInteger(original)&&!Number.isSafeInteger(n))throw new Error('Angka bulat berada di luar batas aman.');
            return n;
        }
        if(original===null)throw new Error('Nilai kosong khusus dipertahankan tanpa perubahan.');
        return String(raw);
    }
    function render(container,config,onChange) {
        const fields=entries(config), fieldMap=new Map(),groups=new Map();
        for(const field of fields){const p=field.path;const group=p[0]==='commands'?p.slice(0,2):p.slice(0,1);const key=JSON.stringify(group);if(!groups.has(key))groups.set(key,{path:group,fields:[]});groups.get(key).fields.push(field);}
        let index=0;
        function control(value,path,title) {
            const id='setting-field-'+index++;fieldMap.set(id,{value,path});
            const common=`id="${id}" data-setting="${id}"`;
            const secret=/api_key|password|secret|token|webhook.*url/i.test(path.join('.'));
            if(typeof value==='boolean')return `<label class="typed-field toggle-field form-check form-switch"><span>${esc(title)}</span><input ${common} class="form-check-input" type="checkbox" role="switch" ${value?'checked':''}></label>`;
            if(value===null)return `<div class="typed-field"><span>${esc(title)}</span><span class="text-secondary">Nilai kosong khusus · dipertahankan</span></div>`;
            const choices=options[path[path.length-1]];
            let input;
            if(choices&&typeof value==='string')input=`<select ${common} class="form-select">${[...new Set([value,...choices])].map(v=>`<option value="${esc(v)}" ${v===value?'selected':''}>${esc(v)}</option>`).join('')}</select>`;
            else input=`<input ${common} class="form-control" type="${typeof value==='number'?'number':secret?'password':'text'}" ${typeof value==='number'?'step="any"':''} value="${esc(value)}" autocomplete="${secret?'new-password':'off'}" spellcheck="false">`;
            const hint=path[path.length-1]==='prefix'?'Spasi di akhir prefix dipertahankan.':secret?'Disamarkan pada layar. Jangan bagikan kredensial ini.':'';
            return `<label class="typed-field"><span>${esc(title)}</span>${input}${hint?`<small class="text-secondary">${hint}</small>`:''}</label>`;
        }
        container.innerHTML=[...groups.values()].map(group=>`<details class="settings-group"><summary>${esc(label(group.path[group.path.length-1]))}<small>${group.fields.length} pengaturan</small></summary><div class="settings-group-body">${group.fields.map(field=>{
            const relative=field.path.slice(group.path.length),title=relative.map(label).join(' › ')||label(field.path[field.path.length-1]);
            if(!Array.isArray(field.value))return control(field.value,field.path,title);
            const range=['cooldown','interval'].includes(field.path[field.path.length-1])&&field.value.length===2&&field.value.every(v=>typeof v==='number');
            const id='setting-list-'+index++;fieldMap.set(id,field);
            return `<fieldset class="typed-list" data-list="${id}"><legend>${esc(title)}</legend><p class="form-note">${range?'Rentang minimum dan maksimum; pertahankan satuan yang dipakai fitur.':'Satu nilai per baris. Tipe nilai lama dipertahankan.'}</p><div class="list-items">${field.value.map((v,i)=>`<div class="list-item">${control(v,field.path.concat(i),range?(i?'Maksimum':'Minimum'):`Item ${i+1}`)}${range?'':`<button type="button" class="btn quiet" data-remove="${id}" data-index="${i}" aria-label="Hapus item ${i+1}">Hapus</button>`}</div>`).join('')}</div>${range?'':`<button type="button" class="btn" data-add="${id}">Tambah item</button>`}</fieldset>`;
        }).join('')}</div></details>`).join('');
        const changed=event=>{
            const control=event.target.closest('[data-setting]');if(!control)return;
            const field=fieldMap.get(control.dataset.setting);if(!field)return;
            try {const value=parse(control.type==='checkbox'?control.checked:control.value,field.value);apply(config,field.path,value);control.setCustomValidity('');onChange();}
            catch(error){control.setCustomValidity(error.message);onChange();}
        };
        container.oninput=changed;container.onchange=changed;
        container.onclick=event=>{
            const button=event.target.closest('[data-add],[data-remove]');if(!button)return;
            const field=fieldMap.get(button.dataset.add||button.dataset.remove);if(!field)return;
            const array=field.path.reduce((node,key)=>node[key],config);
            if(button.dataset.remove)array.splice(Number(button.dataset.index),1);
            else array.push(typeof array[0]==='number'?0:typeof array[0]==='boolean'?false:'');
            const opened=[...container.querySelectorAll('details')].map(d=>d.open);
            render(container,config,onChange);container.querySelectorAll('details').forEach((d,i)=>d.open=opened[i]);onChange();
        };
    }
    function copyFeatures(target,source) {
        const protectedNames=new Set(['channel','channels','channelid','channelids','token','password','proxy','proxyid','security','auth','secret','apikey','webhook','url']);
        function merge(dst,src){
            for(const [key,value] of Object.entries(src)){
                const normalized=key.toLowerCase().replace(/[^a-z0-9]/g,'');
                if(protectedNames.has(normalized)||/token|password|secret|apikey|webhook|proxy/.test(normalized))continue;
                if(value&&typeof value==='object'&&!Array.isArray(value)){
                    if(!dst[key]||typeof dst[key]!=='object'||Array.isArray(dst[key]))dst[key]={};
                    merge(dst[key],value);
                }else dst[key]=JSON.parse(JSON.stringify(value));
            }
        }
        for(const key of ['commands','stealth','reactionBot','boss','level_grind','utilities','gambling']) {
            if(source[key]&&typeof source[key]==='object'&&!Array.isArray(source[key])){
                if(!target[key]||typeof target[key]!=='object'||Array.isArray(target[key]))target[key]={};
                merge(target[key],source[key]);
            }
        }
        return target;
    }
    const api={entries,apply,parse,render,copyFeatures};
    if(typeof module!=='undefined'&&module.exports)module.exports=api;
    else root.ZeiFlowSettingsForm=api;
})(typeof window==='undefined'?globalThis:window);
