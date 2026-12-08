# 一键启动（轻量版）—— 首次运行自动自举环境（零前置：无 Python 也能跑）
# 用法: 右键「使用 PowerShell 运行」，或双击 一键运行.bat
# 兼容 Windows PowerShell 5.1（一键运行.bat 调用的就是它）
#
# 设计目标: 从 git clone / 下载解压后，双击即可运行，无需手动安装任何东西。
#   - 找不到 Python 3.12 时，自动尝试 winget / 官网安装包静默安装（仅首次）
#   - 自举脚本建/修 .venv、装依赖、生成配置、检查模型
#   - 全程使用当前目录，不含硬编码绝对路径

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

function Ok($m){ Write-Host "[ ok ] $m" -ForegroundColor Green }
function Info($m){ Write-Host "[run ] $m" -ForegroundColor Cyan }
function Warn($m){ Write-Host "[warn] $m" -ForegroundColor Yellow }
function Fail($m){ Write-Host "[ERR ] $m" -ForegroundColor Red; Write-Host "按回车退出"; Read-Host | Out-Null; exit 1 }

# venv 解释器路径：用两段式 Join-Path，兼容 PS 5.1
$venvPy = Join-Path $Root '.venv\Scripts\python.exe'
$bootstrap = Join-Path $Root 'bootstrap.py'
$mainPy = Join-Path $Root 'main.py'

# ---- 探测系统 Python 3.12 ----
function Find-Python312 {
    $launchers = @('py', 'python3.12', 'python3', 'python')
    foreach ($cand in @($env:PYTHON, $env:PYTHON312) + $launchers) {
        if (-not $cand) { continue }
        try {
            if ($cand -eq 'py') {
                & py -3.12 -c "import sys;assert sys.version_info[:2]==(3,12)" 2>$null
            } else {
                & $cand -c "import sys;assert sys.version_info[:2]==(3,12)" 2>$null
            }
            if ($LASTEXITCODE -eq 0) { return $cand }
        } catch { }
    }
    return $null
}

# ---- 自动安装 Python 3.12（仅当本机没有时）----
function Install-Python312 {
    Info "本机未检测到 Python 3.12，尝试自动安装（仅首次，约 1-2 分钟）..."

    # 方案 A: winget（Win10 1709+ / Win11 自带 App Installer）
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        try {
            Info "通过 winget 安装 Python 3.12 ..."
            & winget install --id Python.Python.3.12 -e --scope User --accept-package-agreements --accept-source-agreements --silent 2>&1 | Out-Host
            if ($LASTEXITCODE -eq 0) {
                # 刷新 PATH：winget 安装后当前进程未必能立刻看到
                $env:Path = [System.Environment]::GetEnvironmentVariable('Path', 'User') + ';' + $env:Path
                $found = Find-Python312
                if ($found) { Ok "Python 3.12 安装成功 ($found)"; return $found }
            }
        } catch { Warn "winget 安装失败，尝试官网安装包..." }
    }

    # 方案 B: 官网 installer（用户级静默安装，无需管理员）
    try {
        $installer = Join-Path $env:TEMP 'python-3.12.10-amd64.exe'
        if (-not (Test-Path $installer)) {
            Info "从 python.org 下载 Python 3.12 安装包 ..."
            [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
            Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe' -OutFile $installer -UseBasicParsing
        }
        Info "静默安装 Python 3.12（仅当前用户，无需管理员）..."
        $p = Start-Process -FilePath $installer -ArgumentList '/quiet','InstallAllUsers=0','PrependPath=1','Include_test=0' -Wait -PassThru
        if ($p.ExitCode -eq 0 -or $p.ExitCode -eq 3010) {
            $env:Path = [System.Environment]::GetEnvironmentVariable('Path', 'User') + ';' +
                        [System.Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + $env:Path
            $found = Find-Python312
            if ($found) { Ok "Python 3.12 安装成功 ($found)"; return $found }
        }
        Warn "安装包退出码: $($p.ExitCode)"
    } catch { Warn "官网安装失败: $_" }

    return $null
}

# 1) 探测 Python 3.12；没有就尝试自动装
$py = Find-Python312
if (-not $py -and (Test-Path $venvPy)) {
    # 便携包里已有的 venv（从别的机器拷贝）也可能可用，先信任它
    & $venvPy -c "import sys;assert sys.version_info[:2]==(3,12)" 2>$null
    if ($LASTEXITCODE -eq 0) { $py = $venvPy }
}
if (-not $py) { $py = Install-Python312 }
if (-not $py) {
    Fail @"
未找到也无法自动安装 Python 3.12。
请手动安装一次: https://www.python.org/downloads/release/python-31210/
安装时务必勾选 "Add python.exe to PATH"，然后重新双击 一键运行.bat。
"@
}
Info "使用 Python: $py"

# 2) 自举：建/修 venv、装依赖、生成配置、模型检测
Info "首次运行自举检查（首次会安装依赖，约 3-10 分钟）..."
if ($py -eq 'py') {
    & py -3.12 $bootstrap --setup-only
} else {
    & $py $bootstrap --setup-only
}
if ($LASTEXITCODE -ne 0) { Fail "环境自举失败，请按上方提示处理。" }
Ok "环境自举完成"

# 3) 启动主程序（证书由程序内部以用户级权限安装，无需管理员）
if (-not (Test-Path $venvPy)) { Fail "未找到虚拟环境解释器: $venvPy" }
Info "启动 MahjongCopilot Lite..."
& $venvPy $mainPy
if ($LASTEXITCODE -ne 0) { Fail "主程序退出码 $LASTEXITCODE" }
