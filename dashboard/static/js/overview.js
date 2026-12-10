let overviewChart = null;
let overviewRequest = 0;

window.loadOverview = async function() {
    const requestId = ++overviewRequest;
    const status = document.getElementById('overview-status');
    const recent = document.getElementById('overview-recent');
    const empty = document.getElementById('overview-chart-empty');
    const canvas = document.getElementById('overview-chart');
    const metrics = {sessions: 'total_sessions', commands: 'all_time_commands', hunts: 'all_time_hunts', battles: 'all_time_battles'};
    status.textContent = 'Memuat statistik lokal…';
    recent.replaceChildren();
    empty.hidden = true;
    canvas.hidden = true;
    if (overviewChart) { overviewChart.destroy(); overviewChart = null; }
    for (const key of Object.keys(metrics)) document.getElementById('overview-' + key).textContent = '—';
    try {
        const response = await fetch('/api/history/analytics');
        if (requestId !== overviewRequest) return;
        if (response.redirected || response.status === 401) throw new Error('Sesi login berakhir. Silakan login kembali.');
        if (!response.ok) throw new Error('Statistik gagal dimuat. Tekan Refresh Overview untuk mencoba lagi.');
        const data = await response.json();
        if (requestId !== overviewRequest) return;
        if (!Array.isArray(data.sessions) || !data.totals ||
            Object.values(metrics).some(key => !Number.isFinite(data.totals[key]) || data.totals[key] < 0) ||
            data.sessions.some(s => !s.stats || !Number.isFinite(s.stats.commands) || s.stats.commands < 0)) {
            throw new Error('Format statistik lokal tidak valid.');
        }
        for (const [key, field] of Object.entries(metrics)) document.getElementById('overview-' + key).textContent = data.totals[field].toLocaleString('id-ID');
        for (const s of data.sessions.slice(-3).reverse()) {
            const item = document.createElement('li');
            const label = document.createElement('span');
            label.textContent = `Session ${s.id}`;
            const detail = document.createElement('small');
            detail.textContent = `${s.date || 'Tanggal tidak tersedia'} · ${s.stats.commands.toLocaleString('id-ID')} commands · ${s.end_time ? 'Selesai' : 'Belum tercatat selesai'}`;
            label.append(detail);
            item.append(label);
            recent.append(item);
        }
        if (!data.sessions.length) {
            const item = document.createElement('li');
            item.textContent = 'Belum ada sesi tersimpan.';
            recent.append(item);
            empty.textContent = 'Belum ada sesi tersimpan.';
            empty.hidden = false;
        } else if (typeof Chart === 'undefined') {
            empty.textContent = 'Grafik tidak tersedia. Ringkasan dan daftar sesi tetap dapat dibaca.';
            empty.hidden = false;
        } else {
            const sessions = data.sessions.slice(-20);
            canvas.hidden = false;
            overviewChart = new Chart(canvas, {
                type: 'bar',
                data: {labels: sessions.map(s => `Session ${s.id}`), datasets: [{label: 'Commands', data: sessions.map(s => s.stats.commands), backgroundColor: '#c995ff'}]},
                options: {responsive: true, maintainAspectRatio: false, scales: {y: {beginAtZero: true, ticks: {precision: 0, color: '#b4aebe'}}, x: {ticks: {color: '#b4aebe'}}}, plugins: {legend: {display: false}}}
            });
        }
        status.textContent = 'Snapshot SQLite lokal dimuat · ' + new Date().toLocaleTimeString('id-ID');
    } catch (error) {
        if (requestId !== overviewRequest) return;
        status.textContent = error instanceof SyntaxError ? 'Respons server tidak valid. Coba Refresh Overview atau login kembali.' : error.message;
    }
};
