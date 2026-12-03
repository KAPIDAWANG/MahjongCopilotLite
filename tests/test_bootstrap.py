"""bootstrap.py 首次运行自举的纯函数单测（不真建 venv / 不装依赖）。"""
import json
from pathlib import Path

import pytest

import bootstrap as B


def test_check_only_runs(monkeypatch, capsys):
    monkeypatch.setattr(B, 'find_python312', lambda: 'python')
    assert B.check_only() is None
    out = capsys.readouterr().out
    assert '项目根目录' in out


def test_read_write_cfg_roundtrip(tmp_path):
    cfg_file = tmp_path / 'pyvenv.cfg'
    cfg_file.write_text(
        'home = C:\\Old\\Python312\nexecutable = C:\\Old\\python.exe\n'
        'command = old command\n', encoding='utf-8')
    mp = pytest.MonkeyPatch()
    mp.setattr(B, 'PYVENV_CFG', cfg_file)
    try:
        cfg = B._read_cfg()
        assert cfg['home'].startswith('C:')
        cfg['home'] = 'C:\\New\\Python312'
        cfg['executable'] = 'C:\\New\\python.exe'
        B._write_cfg(cfg)
        text = cfg_file.read_text(encoding='utf-8')
        assert 'New' in text and 'command = old command' in text
        assert B._read_cfg()['command'] == 'old command'
    finally:
        mp.undo()


def test_ensure_settings_creates_from_template(tmp_path, monkeypatch):
    template = tmp_path / 'settings.template.json'
    template.write_text(json.dumps({'enable_skin_unlock': True}), encoding='utf-8')
    settings = tmp_path / 'settings.json'
    monkeypatch.setattr(B, 'TEMPLATE', template)
    monkeypatch.setattr(B, 'SETTINGS', settings)
    B.ensure_settings()
    assert json.loads(settings.read_text(encoding='utf-8'))['enable_skin_unlock'] is True
    settings.write_text('{"custom": 1}', encoding='utf-8')
    B.ensure_settings()
    assert json.loads(settings.read_text(encoding='utf-8')) == {'custom': 1}


def test_deps_missing_detects(monkeypatch):
    class P:
        returncode = 0
        stdout = 'PIL,riichi'
    monkeypatch.setattr(B.subprocess, 'run', lambda *a, **kw: P())
    assert B._deps_missing(Path('unused')) == ['PIL', 'riichi']


def test_ensure_cert_creates_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(B, 'ROOT', tmp_path)
    B.ensure_cert(Path('unused'))
    assert (tmp_path / 'mitm_config').is_dir()
