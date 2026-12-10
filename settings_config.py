"""Complete local settings without replacing existing values or account files."""
import copy
import json
import os
from pathlib import Path
import tempfile


def _fill_missing(current, defaults):
    changed = False
    for key, value in defaults.items():
        if key not in current:
            current[key] = copy.deepcopy(value)
            changed = True
        elif isinstance(current[key], dict) and isinstance(value, dict):
            changed = _fill_missing(current[key], value) or changed
    return changed


def complete_settings(config_dir=None):
    """Return (changed, backup_path); invalid input is left untouched."""
    config_dir = Path(config_dir) if config_dir is not None else Path(__file__).resolve().parent / 'config'
    target = config_dir / 'settings.json'
    defaults = json.loads((config_dir / 'settings.example.json').read_text(encoding='utf-8'))
    if not isinstance(defaults, dict) or not defaults:
        raise ValueError('settings.example.json must contain a nonempty JSON object')
    original = target.read_bytes() if target.exists() else None
    current = json.loads(original.decode('utf-8')) if original is not None else {}
    if not isinstance(current, dict):
        raise ValueError('settings.json must contain a JSON object')
    if not _fill_missing(current, defaults):
        return False, None
    backup = None
    if original is not None:
        with tempfile.NamedTemporaryFile(prefix='settings.', suffix='.bak', dir=config_dir, delete=False) as stream:
            backup = Path(stream.name)
            stream.write(original)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', prefix='settings.', suffix='.tmp', dir=config_dir, delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(current, stream, indent=4, ensure_ascii=False)
            stream.write('\n')
        os.replace(temporary, target)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()
    return True, backup


if __name__ == '__main__':
    try:
        changed, backup = complete_settings()
    except (OSError, ValueError) as error:
        # Do not print JSON contents: settings may contain private values.
        print('Settings repair failed (' + type(error).__name__ + '); existing settings were preserved.')
        raise SystemExit(1)
    print('Settings completed.' if changed else 'Settings already complete; no changes.')
    if backup:
        print('Previous settings backup: ' + str(backup))
