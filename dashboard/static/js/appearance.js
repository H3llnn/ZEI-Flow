(() => {
    const key = 'zeiflow.dashboard.appearance.v1';
    const root = document.documentElement;
    let warning = '';
    function apply(value) {
        const settings = {textSize: value?.textSize === 'large' ? 'large' : 'standard', density: value?.density === 'compact' ? 'compact' : 'comfortable'};
        root.dataset.textSize = settings.textSize;
        root.dataset.density = settings.density;
        return settings;
    }
    let settings;
    try { settings = apply(JSON.parse(localStorage.getItem(key))); }
    catch { settings = apply(null); warning = 'Penyimpanan browser tidak tersedia atau data tidak valid. Default diterapkan.'; }
    document.addEventListener('DOMContentLoaded', () => {
        const form = document.getElementById('appearance-form');
        const textSize = document.getElementById('appearance-text-size');
        const density = document.getElementById('appearance-density');
        const feedback = document.getElementById('appearance-feedback');
        function sync() { textSize.value = settings.textSize; density.value = settings.density; }
        sync();
        if (warning) feedback.textContent = warning;
        form.addEventListener('submit', event => {
            event.preventDefault();
            settings = apply({textSize: textSize.value, density: density.value});
            try { localStorage.setItem(key, JSON.stringify(settings)); feedback.textContent = 'Tampilan tersimpan di browser ini.'; }
            catch { feedback.textContent = 'Tampilan diterapkan untuk sesi ini; penyimpanan browser tidak tersedia.'; }
        });
        document.getElementById('reset-appearance').addEventListener('click', () => {
            settings = apply(null);
            sync();
            try { localStorage.removeItem(key); feedback.textContent = 'Tampilan kembali ke default.'; }
            catch { feedback.textContent = 'Default diterapkan untuk sesi ini; penyimpanan browser tidak tersedia.'; }
        });
    });
})();
