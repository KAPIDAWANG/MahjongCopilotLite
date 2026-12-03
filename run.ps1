# 一键启动（轻量版）—— 首次运行自动自举环境
# 用法: 右键「使用 PowerShell 运行」，或双击 一键运行.bat

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

function Ok($m){ Write-Host "[ ok ] $m" -ForegroundColor Green }
function Info($m){ Write-Host "[run ] $m" -ForegroundColor Cyan }
function Fail($m){ Write-Host "[ERR ] $m" -ForegroundColor Red; Write-Host "按回车退出"; Read-Host | Out-Null; exit 1 }

# 1) 探测系统 Python 3.12（bootstrap.py 会自己找，这里只做前置检查）
$py = $null
foreach ($cand in @($env:PYTHON, 'py', 'python3.12', 'python3', 'python')) {
    if (-not $cand) { continue }
    try {
        if ($cand -eq 'py') {
            & py -3.12 -c "import sys;assert sys.version_info[:2]==(3,12)" 2>$null
        } else {
            & $cand -c "import sys;assert sys.version_info[:2]==(3,12)" 2>$null
        }
        if ($LASTEXITCODE -eq 0) { $py = $cand; break }
    } catch { }
}
if (-not $py -and (Test-Path (Join-Path $Root '.venvScriptspython.exe'))) {
    $py = Join-Path $Root '.venvScriptspython.exe'
}
if (-not $py) { Fail '未找到 Python 3.12。请安装 Python 3.12 后重试（安装时勾选 Add to PATH）。' }
Info "使用 Python: $py"

# 2) 自举：建/修 venv、装依赖、生成配置、模型检测
Info "首次运行自举检查..."
if ($py -eq 'py') {
    & py -3.12 (Join-Path $Root 'bootstrap.py')
} else {
    & $py (Join-Path $Root 'bootstrap.py')
}
if ($LASTEXITCODE -ne 0) { Fail "环境自举失败，请按上方提示处理。" }
Ok "环境自举完成"

# 3) 启动主程序（证书由程序内部以用户级权限安装，无需管理员）
$venvPy = Join-Path $Root '.venvScriptspython.exe'
Info "启动 MahjongCopilot Lite..."
& $venvPy (Join-Path $Root 'main.py')
if ($LASTEXITCODE -ne 0) { Fail "主程序退出码 $LASTEXITCODE" }
