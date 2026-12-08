#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MahjongCopilotLite 首次运行自举（仅用标准库）。

目标：别人 clone 本项目后第一次就能跑起来。
- 探测本机 Python 3.12
- 新建 .venv，或修复从别的机器拷来的 .venv（pyvenv.cfg 路径错误）
- 安装依赖、生成 settings.json、处理模型文件
- 以用户级权限安装 MITM 证书（无需管理员）

用法：
    python bootstrap.py            # 自举后启动 main.py
    python bootstrap.py --check    # 只自检并打印环境信息，不写文件
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
VENV_PY = VENV / "Scripts" / "python.exe" if os.name == "nt" else VENV / "bin" / "python"
PYVENV_CFG = VENV / "pyvenv.cfg"
SETTINGS = ROOT / "settings.json"
TEMPLATE = ROOT / "settings.template.json"
REQ = ROOT / "requirements.txt"
MODELS = ROOT / "models"
EXPORT_4P = ROOT / "scripts" / "export_onnx.py"
EXPORT_3P = ROOT / "scripts" / "export_onnx_3p.py"


def info(msg: str) -> None:
    print(f"[bootstrap] {msg}", flush=True)


def warn(msg: str) -> None:
    print(f"[bootstrap][warn] {msg}", flush=True)


def fail(msg: str) -> None:
    print(f"[bootstrap][ERR ] {msg}", flush=True)


def _run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=str(ROOT), **kw)


def _python_version(exe: str) -> str | None:
    try:
        p = subprocess.run([exe, "-c",
                            "import sys;print('%d.%d' % sys.version_info[:2])"],
                           capture_output=True, text=True, timeout=15)
        if p.returncode == 0:
            return p.stdout.strip()
    except Exception:
        pass
    return None


def find_python312() -> str | None:
    """探测可用的 Python 3.12 解释器，本机优先。"""
    candidates: list[str] = []
    if os.name == "nt":
        candidates += [os.environ.get(p, "") for p in ("PYTHON", "PYTHON312")]
        try:
            import winreg  # type: ignore
            for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
                for key in (r"SOFTWARE\Python\PythonCore\3.12\InstallPath",
                            r"SOFTWARE\Python\PythonCore\3.12-32\InstallPath"):
                    try:
                        with winreg.OpenKey(hive, key) as k:
                            candidates.append(str(winreg.QueryValueEx(k, "Executable")[0]))
                    except OSError:
                        pass
        except Exception:
            pass
        candidates += [r"C:\Program Files\Python312\python.exe",
                       r"C:\Python312\python.exe"]
        for base in (Path(os.environ.get("LOCALAPPDATA", "")),
                     Path(os.environ.get("USERPROFILE", "")) / "AppData" / "Local"):
            candidates.append(str(base / "Programs" / "Python" / "Python312" / "python.exe"))
    candidates += ["py", "python3.12", "python3", "python"]

    seen: set[str] = set()
    for cand in candidates:
        if not cand or cand in seen:
            continue
        seen.add(cand)
        # Windows 的 py 启动器需要 -3.12 参数；python3.12 等直接调用即可
        if cand.lower() == "py":
            try:
                p = subprocess.run(
                    [cand, "-3.12", "-c", "import sys;print('%d.%d' % sys.version_info[:2])"],
                    capture_output=True, text=True, timeout=15)
                if p.returncode == 0 and p.stdout.strip() == "3.12":
                    info("探测到 Python 3.12: py -3.12")
                    return cand
            except Exception:
                pass
            continue
        ver = _python_version(cand)
        if ver == "3.12":
            info(f"探测到 Python 3.12: {cand}")
            return cand
    return None


def _read_cfg() -> dict[str, str]:
    result: dict[str, str] = {}
    if not PYVENV_CFG.exists():
        return result
    for line in PYVENV_CFG.read_text(encoding="utf-8", errors="replace").splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            result[k.strip()] = v.strip()
    return result


def _write_cfg(cfg: dict[str, str]) -> None:
    # 保留原顺序：先写已有键，再补缺失键
    lines = [f"{k} = {cfg[k]}" for k in cfg if k != "command"]
    if "command" in cfg:
        lines.append(f"command = {cfg['command']}")
    PYVENV_CFG.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _venv_python_ok() -> bool:
    if not VENV_PY.exists():
        return False
    try:
        p = subprocess.run([str(VENV_PY), "-c",
                            "import sys;assert sys.version_info[:2]==(3,12)"],
                           capture_output=True, timeout=20)
        return p.returncode == 0
    except Exception:
        return False


def ensure_venv(py312: str) -> Path:
    """新建或修复虚拟环境，返回可用的 venv python 路径。"""
    if _venv_python_ok():
        info("虚拟环境已就绪")
        return VENV_PY

    cfg = _read_cfg()
    home = cfg.get("home", "")
    # 判据：home 不存在 或 home 里的 python 不存在
    home_ok = bool(home) and Path(home).exists() and (Path(home) / VENV_PY.name).exists()
    if VENV.exists() and home_ok:
        warn(f"虚拟环境存在但无法运行: {VENV_PY}，尝试重建")
        shutil.rmtree(VENV, ignore_errors=True)

    if not VENV.exists():
        info(f"创建虚拟环境: {VENV}")
        # py 启动器必须显式 -3.12，否则建出的是默认版本的 venv
        venv_cmd = ([py312, "-3.12"] if py312 == "py" else [py312]) + ["-m", "venv", str(VENV)]
        p = _run(venv_cmd)
        if p.returncode != 0:
            raise RuntimeError("创建虚拟环境失败")
    else:
        # 便携副本：pyvenv.cfg 指向旧机器 → 重写 home/executable。
        # py312 可能是 'py' 启动器（没有 resolve()），必须问解释器拿真实路径。
        info("修复从其它机器拷贝的 pyvenv.cfg 路径")
        real_exe = py312
        if py312 in ('py', 'python3', 'python'):
            probe = subprocess.run(
                [py312, '-3.12', '-c', 'import sys;print(sys.executable)']
                if py312 == 'py' else [py312, '-c', 'import sys;print(sys.executable)'],
                capture_output=True, text=True)
            if probe.returncode == 0 and probe.stdout.strip():
                real_exe = probe.stdout.strip()
        real_path = Path(real_exe).resolve()
        cfg["home"] = str(real_path.parent)
        cfg["executable"] = str(real_path)
        cfg["version"] = cfg.get("version", "3.12.10")
        _write_cfg(cfg)

    # 清理打包残留：指向不存在的 _distutils_hack
    stale = VENV / "Lib" / "site-packages" / "distutils-precedence.pth"
    if stale.exists():
        stale.unlink()
        info("已删除残留 distutils-precedence.pth")

    if not _venv_python_ok():
        raise RuntimeError(f"虚拟环境修复后仍不可用: {VENV_PY}")
    info(f"虚拟环境就绪: {VENV_PY}")
    return VENV_PY


def _deps_missing(venv_py: Path) -> list[str]:
    code = ("import importlib.util;"
            "mods=['mitmproxy','playwright','google.protobuf','numpy','PIL',"
            "'onnxruntime','riichi'];"
            "print(','.join(m for m in mods if not importlib.util.find_spec(m)))")
    p = subprocess.run([str(venv_py), "-c", code], capture_output=True, text=True)
    if p.returncode != 0:
        return ["(import 探测失败)"]
    return [x for x in p.stdout.strip().split(",") if x]


def ensure_deps(venv_py: Path) -> None:
    missing = _deps_missing(venv_py)
    if not missing:
        info("依赖完整")
        return
    info(f"缺少依赖: {', '.join(missing)}，开始安装 ...")
    if not REQ.exists():
        raise RuntimeError(f"找不到 {REQ}")
    p = _run([str(venv_py), "-m", "pip", "install", "-r", str(REQ)])
    if p.returncode != 0:
        raise RuntimeError(r"pip install 失败，请手动执行: .venv\Scripts\python.exe -m pip install -r requirements.txt")
    info("依赖安装完成")


# 一次性迁移标记文件：老版本 settings.json 里 enable_skin_unlock 默认是 false，
# 直接沿用会让老用户/旧 clone 看不到全皮肤。首次自举时按新模板把总开关升级为
# 开启，并写独立标记文件；之后完全尊重用户自己在设置界面做的选择。
# 用独立文件（而非 settings.json 内的键）是因为 GUI 的 save_json() 会重写 settings.json，
# 只保留 Settings 实例的属性，会丢掉任何未知键 —— 标记必须独立于它。
MIGRATION_FILE = ROOT / "skin_unlock_migrated.flag"


def _load_json(path: Path) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def ensure_settings() -> None:
    if not SETTINGS.exists():
        if not TEMPLATE.exists():
            warn("找不到 settings.template.json，跳过（程序会按默认值运行）")
            return
        shutil.copy2(TEMPLATE, SETTINGS)
        info("已从模板生成 settings.json")
        return

    # 已存在：做一次性默认迁移（不覆盖用户的其它自定义项）
    if MIGRATION_FILE.exists():
        info("settings.json 已存在，全皮肤迁移已完成，不覆盖用户选择")
        return
    if not TEMPLATE.exists():
        info("settings.json 已存在，无模板可比对，跳过迁移")
        return
    template = _load_json(TEMPLATE)
    cfg = _load_json(SETTINGS)
    changed = False
    # 仅迁移"总开关"：新模板为 true 时，把旧值升级为 true（老用户之前是 false）
    if template.get("enable_skin_unlock") is True and cfg.get("enable_skin_unlock") is not True:
        cfg["enable_skin_unlock"] = True
        changed = True
        try:
            with open(SETTINGS, "w", encoding="utf-8") as f:
                json.dump(cfg, f, ensure_ascii=False, indent=2)
        except Exception as e:
            warn(f"settings.json 迁移写入失败（不影响启动）: {e}")
    try:
        MIGRATION_FILE.write_text("skin unlock default v2\n", encoding="utf-8")
    except Exception:
        pass
    info("settings.json 已升级全皮肤默认开启（一次性迁移）" if changed
         else "settings.json 已存在，写入迁移标记，不覆盖用户选择")


def ensure_models(venv_py: Path) -> None:
    """缺 onnx 但有 pth 时自动导出；两者都缺则给出清晰提示。"""
    pairs = [("mortal_official", EXPORT_4P),
             ("mortal_sanma", EXPORT_3P)]
    missing_all = True
    for stem, script in pairs:
        onnx = MODELS / (stem + ".onnx")
        pth = MODELS / (stem + ".pth")
        if onnx.exists():
            info(f"模型就绪: {onnx.name}")
            missing_all = False
            continue
        if pth.exists():
            # 有 .pth 但缺 .onnx：需要 torch/onnx 导出环境（requirements.txt 不含它们，体积巨大）
            warn(f"发现 {pth.name} 但缺 {onnx.name}，自动导出需额外安装 torch + onnx")
            # 无 TTY（被脚本/一键运行调用）时 input() 会抛 EOFError，
            # 直接跳过导出而不是中断整个自举。
            if sys.stdin.isatty():
                answer = input(f"是否现在尝试导出 {onnx.name}？[y/N]: ").strip().lower()
            else:
                warn("当前无交互式终端，跳过自动导出；可稍后手动运行 scripts/export_onnx.py")
                answer = 'n'
            if answer == 'y':
                if not script.exists():
                    warn(f"找不到导出脚本: {script}")
                    continue
                info(f"安装导出依赖（torch + onnx==1.16.2 + protobuf<5）...")
                p = _run([str(venv_py), "-m", "pip", "install", "-r",
                          str(ROOT / "requirements-dev.txt")])
                if p.returncode != 0:
                    warn("导出依赖安装失败，跳过自动导出")
                    continue
                p = _run([str(venv_py), str(script), str(pth)])
                if p.returncode == 0 and onnx.exists():
                    info(f"导出成功: {onnx.name}")
                    missing_all = False
                else:
                    warn(f"自动导出失败，请按 docs/BUILD.md 手动导出")
            continue
        warn(f"缺少模型文件: {pth.name} 和 {onnx.name}")
    if missing_all:
        warn("未发现可用模型，程序可启动但 AI 推荐/自动打不可用")
        warn("请将 mortal_official.onnx / mortal_sanma.onnx 放入 models/ 目录")


def ensure_cert(venv_py: Path) -> None:
    """以用户级权限安装 MITM 根证书（具体如下：程序启动后由 mitm 生成）。"""
    # 证书文件由 mitmproxy 首次启动时生成，此处只保证 mitm_config 目录可写。
    cert_dir = ROOT / "mitm_config"
    cert_dir.mkdir(exist_ok=True)
    info("MITM 证书将在首次启动时自动生成并尝试用户级安装（无需管理员）")


def check_only() -> None:
    info(f"项目根目录: {ROOT}")
    py = find_python312()
    info(f"Python 3.12: {py or '未找到'}")
    info(f"venv python 可用: {_venv_python_ok()}")
    if VENV_PY.exists():
        info(f"缺失依赖: {', '.join(_deps_missing(VENV_PY)) or '无'}")
    info(f"settings.json: {'存在' if SETTINGS.exists() else '缺失'}")
    for name in ("mortal_official.onnx", "mortal_sanma.onnx"):
        info(f"models/{name}: {'存在' if (MODELS / name).exists() else '缺失'}")


def main() -> int:
    args = sys.argv[1:]
    check = "--check" in args
    setup_only = "--setup-only" in args
    if check:
        check_only()
        return 0
    try:
        py312 = find_python312()
        if not py312:
            fail("未找到 Python 3.12。请安装 Python 3.12 后重试，或设置环境变量 PYTHON。")
            return 2
        venv_py = ensure_venv(py312)
        ensure_deps(venv_py)
        ensure_settings()
        ensure_models(venv_py)
        ensure_cert(venv_py)
        if setup_only:
            info("自举完成（仅环境准备，由启动器负责启动主程序）")
            return 0
        info("自举完成，启动主程序 ...")
        # 使用系统 Edge/Chrome，免下载 Chromium
        os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "0")
        return _run([str(venv_py), str(ROOT / "main.py")]).returncode
    except Exception as e:
        fail(f"自举失败: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
