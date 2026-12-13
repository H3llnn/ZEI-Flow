"""Guided local setup and shortcuts; never starts Discord accounts."""
import argparse
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parent
MARKER = '# ZeiFlow guided shortcut'


def confirm(message, default=True):
    answer = input(message + (' [Y/n]: ' if default else ' [y/N]: ')).strip().lower()
    while answer not in ('', 'y', 'yes', 'n', 'no'):
        answer = input('Ketik y untuk ya atau n untuk tidak: ').strip().lower()
    return default if not answer else answer in ('y', 'yes')


def backup_config(root):
    source = root / 'config'
    if not source.exists():
        return None
    if source.is_symlink() or any(path.is_symlink() for path in source.rglob('*')):
        raise ValueError('Config memiliki symbolic link; setup dibatalkan agar sumber tidak berubah.')
    directory = root / 'backups' / 'guided-setup'
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    target = Path(tempfile.mkdtemp(prefix='config-', dir=directory))
    shutil.copytree(source, target / 'config')
    # Credentials in backups must not become readable by other Android users.
    for path in (target / 'config').rglob('*'):
        path.chmod(0o700 if path.is_dir() else 0o600)
    (target / 'config').chmod(0o700)
    return target


def termux_shortcuts(root, python, prefix, home):
    if not prefix.is_absolute() or not home.is_absolute():
        raise ValueError('Lokasi Termux harus berupa path absolut.')
    script = '# ZeiFlow workspace launcher\n' + MARKER + '\nexec ' + shlex.quote(str(python)) + ' ' + shlex.quote(str(root / 'zeiflow_launcher.py')) + ' "$@"\n'
    targets = [(prefix / 'bin' / 'zeiflow', '#!/bin/sh\n' + script),
               (home / '.shortcuts' / 'ZeiFlow', '#!' + str(prefix / 'bin' / 'bash') + '\n' + script)]
    # Validate both targets before writing either one.
    for target, _ in targets:
        if target.is_symlink() or (target.exists() and MARKER not in target.read_text(encoding='utf-8') and
                                   '# ZeiFlow workspace launcher' not in target.read_text(encoding='utf-8')):
            raise ValueError('Shortcut milik file lain tidak ditimpa: ' + str(target))
    for target, content in targets:
        target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='\n', dir=target.parent, delete=False) as stream:
            temporary = Path(stream.name)
        try:
            with temporary.open('w', encoding='utf-8', newline='\n') as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            temporary.chmod(0o700)
            os.replace(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)
    return [target for target, _ in targets]


def windows_shortcut(root, python, desktop=None):
    # Fixed PowerShell code; paths travel as environment data, never shell code.
    script = r'''
$ErrorActionPreference = 'Stop'
$directory = $env:ZEIFLOW_SHORTCUT_DESKTOP
if (-not $directory) { $directory = [Environment]::GetFolderPath('DesktopDirectory') }
if (-not $directory -or -not [IO.Directory]::Exists($directory)) { throw 'Desktop tidak tersedia.' }
$target = Join-Path $directory 'ZeiFlow.lnk'
$shell = New-Object -ComObject WScript.Shell
if (Test-Path -LiteralPath $target) {
    $item = Get-Item -LiteralPath $target -Force
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Shortcut symbolic link tidak ditimpa.' }
    $existing = $shell.CreateShortcut($target)
    if ($existing.Description -ne 'ZeiFlow guided workspace launcher') { throw 'Shortcut milik file lain tidak ditimpa.' }
}
$temporary = Join-Path $directory ([Guid]::NewGuid().ToString() + '.lnk')
try {
    $shortcut = $shell.CreateShortcut($temporary)
    $shortcut.TargetPath = $env:ZEIFLOW_SHORTCUT_PYTHON
    $shortcut.Arguments = $env:ZEIFLOW_SHORTCUT_ARGS
    $shortcut.WorkingDirectory = $env:ZEIFLOW_SHORTCUT_ROOT
    $shortcut.Description = 'ZeiFlow guided workspace launcher'
    $shortcut.WindowStyle = 1
    $shortcut.Save()
    Move-Item -LiteralPath $temporary -Destination $target -Force
    Write-Output $target
} finally {
    if (Test-Path -LiteralPath $temporary) { Remove-Item -LiteralPath $temporary -Force }
}
'''
    env = os.environ.copy()
    env.update(ZEIFLOW_SHORTCUT_DESKTOP=str(desktop) if desktop is not None else '',
               ZEIFLOW_SHORTCUT_PYTHON=str(python), ZEIFLOW_SHORTCUT_ROOT=str(root),
               ZEIFLOW_SHORTCUT_ARGS=subprocess.list2cmdline([str(root / 'zeiflow_launcher.py')]))
    result = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', script],
                            env=env, capture_output=True, text=True, timeout=30, shell=False)
    if result.returncode:
        raise ValueError('Shortcut Desktop gagal dibuat; file lain tidak ditimpa. Gunakan zeiflow.cmd atau pilih nama/lokasi shortcut lain secara manual.')
    return result.stdout.strip()


def run_guided(root=ROOT, setup_complete=False):
    root = Path(root).resolve()
    print('ZeiFlow — setup dan shortcut terpandu\nAkun tidak otomatis dijalankan. Akun/config lama tidak direset.')
    print('1/3 · Setup dashboard')
    from zeiflow_launcher import existing_dashboard
    if setup_complete:
        print('Setup-only sudah selesai oleh installer; tidak dijalankan dua kali.')
    elif existing_dashboard():
        print('Dashboard sudah berjalan. Setup dilewati; matikan melalui dashboard sebelum memperbaiki dependency/config.')
    elif confirm('Jalankan setup dependency dan lengkapi konfigurasi yang hilang?'):
        backup = backup_config(root)
        if backup:
            print('Backup konfigurasi: ' + str(backup) + '\nBackup mengandung kredensial; jangan dibagikan.')
        result = subprocess.run([sys.executable, str(root / 'zeiflow_setup.py'), '--setup-only'], cwd=root, shell=False)
        if result.returncode:
            print('Setup gagal. Shortcut dan peluncuran dibatalkan. Simpan backup untuk pemulihan.')
            return 1
    else:
        print('Setup dilewati. Login yang belum dibuat tetap memerlukan setup sebelum dashboard dapat dibuka.')
    print('\n2/3 · Shortcut')
    termux = 'TERMUX_VERSION' in os.environ or 'com.termux' in os.environ.get('PREFIX', '')
    if termux:
        if confirm('Pasang perintah zeiflow dan shortcut Termux:Widget?'):
            prefix = os.environ.get('PREFIX')
            if not prefix:
                raise ValueError('PREFIX Termux tidak tersedia. Buka panduan ini dari Termux asli.')
            for target in termux_shortcuts(root, sys.executable, Path(prefix), Path.home()):
                print('Terpasang: ' + str(target))
            print('Pasang Termux:Widget dari sumber yang sama dengan Termux (misalnya F-Droid).\n'
                  'Di layar utama HP, tambah widget Termux:Widget lalu pilih ZeiFlow.\n'
                  'Perintah zeiflow juga tetap dapat dipakai. Tidak ada autostart saat HP menyala.')
    elif os.name == 'nt':
        if confirm('Buat shortcut ZeiFlow di Desktop Windows?'):
            print('Terpasang: ' + windows_shortcut(root, sys.executable))
    else:
        print('Shortcut terpandu tersedia untuk Windows dan Termux. Platform ini dapat memakai python zeiflow_launcher.py.')
    print('\n3/3 · Buka dashboard\nLogin memakai kredensial lama. Kelola akun dan fitur melalui web.\n'
          'Shortcut membuka mesin dan dashboard; akun tetap menunggu Mulai.\n'
          'Shortcut Chrome hanya membuka web dan tidak menyalakan mesin yang sudah dimatikan.')
    if confirm('Buka dashboard sekarang?'):
        return subprocess.run([sys.executable, str(root / 'zeiflow_launcher.py')], cwd=root, shell=False).returncode
    print('Selesai. Buka lagi melalui shortcut atau zeiflow.cmd (Windows) / zeiflow (Termux).')
    return 0


def main():
    parser = argparse.ArgumentParser(description='Panduan setup dan shortcut ZeiFlow')
    parser.add_argument('--finish-setup', action='store_true', help='Lanjutkan dari setup-only yang sudah berhasil')
    args = parser.parse_args()
    try:
        return run_guided(setup_complete=args.finish_setup)
    except (EOFError, KeyboardInterrupt):
        print('\nPanduan dibatalkan. Tidak ada penghapusan akun/config; langkah yang sudah selesai tetap tersimpan.')
        return 1
    except (OSError, ValueError, subprocess.TimeoutExpired):
        print('Langkah setup/shortcut gagal. Tidak ada reset akun/config. Gunakan launcher lama dan periksa panduan GUIDED_SETUP.md.')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
