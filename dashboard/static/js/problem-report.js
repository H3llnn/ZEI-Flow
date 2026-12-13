'use strict';
const ZeiFlowProblemReport = {
 init(doc, api, browser) {
  const get=id=>doc.getElementById(id);
  const preview=get('report-preview'), panel=get('report-preview-panel');
  const generate=get('preview-report'), copy=get('copy-report'), status=get('report-status');
  generate.addEventListener('click',async()=>{
   generate.disabled=true;copy.disabled=true;preview.value='';panel.hidden=true;
   status.textContent='Menyiapkan pratinjau tanpa kredensial…';
   try {
    const data=await api('/api/workspace/report');
    if(typeof data.report!=='string'||!data.report)throw new Error('empty');
    preview.value=data.report;panel.hidden=false;copy.disabled=false;
    status.textContent='Pratinjau siap. Belum ada teks yang disalin atau dikirim.';
   } catch(error) {
    status.textContent='Laporan tidak tersedia. Periksa koneksi/login lalu coba lagi.';
   } finally {generate.disabled=false;}
  });
  copy.addEventListener('click',async()=>{
   if(copy.disabled||!preview.value)return;
   copy.disabled=true;
   try {
    await browser.clipboard.writeText(preview.value);
    status.textContent='Laporan yang ditampilkan sudah disalin.';
   } catch(error) {
    preview.focus();preview.select();
    status.textContent='Browser menolak salin otomatis. Teks dipilih; gunakan Salin secara manual.';
   } finally {copy.disabled=!preview.value;}
  });
 }
};
if(typeof module!=='undefined')module.exports=ZeiFlowProblemReport;
