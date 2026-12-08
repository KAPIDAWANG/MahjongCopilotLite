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
    monkeypatch.setattr(B, 'MIGRATION_FILE', tmp_path / 'skin_unlock_migrated.flag')
    B.ensure_settings()
    assert json.loads(settings.read_text(encoding='utf-8'))['enable_skin_unlock'] is True


def test_ensure_settings_migrates_stale_skin_default(tmp_path, monkeypatch):
    """老 settings.json 里 enable_skin_unlock=false 应被一次性升级为 true。"""
    template = tmp_path / 'settings.template.json'
    template.write_text(json.dumps({'enable_skin_unlock': True}), encoding='utf-8')
    settings = tmp_path / 'settings.json'
    settings.write_text(json.dumps({'enable_skin_unlock': False, 'custom': 1}), encoding='utf-8')
    flag = tmp_path / 'skin_unlock_migrated.flag'
    monkeypatch.setattr(B, 'TEMPLATE', template)
    monkeypatch.setattr(B, 'SETTINGS', settings)
    monkeypatch.setattr(B, 'MIGRATION_FILE', flag)
    B.ensure_settings()
    cfg = json.loads(settings.read_text(encoding='utf-8'))
    assert cfg['enable_skin_unlock'] is True
    assert cfg['custom'] == 1
    assert flag.exists()
    # 用户之后手动关掉，标记仍在 → 不再被强制打开
    settings.write_text(json.dumps({'enable_skin_unlock': False, 'custom': 1}), encoding='utf-8')
    B.ensure_settings()
    assert json.loads(settings.read_text(encoding='utf-8'))['enable_skin_unlock'] is False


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


def test_setup_only_does_not_launch_main(monkeypatch):
    """--setup-only 只准备环境，不应启动 main.py（启动器负责启动，避免重复启动）。"""
    monkeypatch.setattr(B, 'find_python312', lambda: 'python')
    monkeypatch.setattr(B, 'ensure_venv', lambda py: Path('unused'))
    monkeypatch.setattr(B, 'ensure_deps', lambda venv: None)
    monkeypatch.setattr(B, 'ensure_settings', lambda: None)
    monkeypatch.setattr(B, 'ensure_models', lambda venv: None)
    monkeypatch.setattr(B, 'ensure_cert', lambda venv: None)
    monkeypatch.setattr(B.sys, 'argv', ['bootstrap.py', '--setup-only'])
    called = []
    monkeypatch.setattr(B, '_run', lambda *a, **kw: called.append(a) or type('P', (), {'returncode': 0})())
    assert B.main() == 0
    assert called == [], "--setup-only 不应调用 _run 启动任何子进程"


def test_find_python312_checks_plain_python(monkeypatch):
    """python3.12 / python3 / python 应被正常探测（不是仅 py 启动器）。"""
    calls = []
    def fake_run(cmd, *a, **kw):
        calls.append(cmd)
        if isinstance(cmd, list) and cmd[0] == 'python3.12':
            return type('P', (), {'returncode': 0, 'stdout': '3.12'})()
        return type('P', (), {'returncode': 1, 'stdout': ''})()
    monkeypatch.setattr(B.subprocess, 'run', fake_run)
    # 禁用注册表/环境变量候选，确保只有末尾的启动器候选参与
    monkeypatch.delenv('PYTHON', raising=False)
    monkeypatch.delenv('PYTHON312', raising=False)
    if hasattr(B, 'winreg'):
        monkeypatch.setattr(B, 'winreg', None, raising=False)
    monkeypatch.setattr(B.os, 'name', 'posix')
    assert B.find_python312() == 'python3.12'
    assert any(isinstance(c, list) and c[0] == 'python3.12' for c in calls)

