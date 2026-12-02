# 一键启动（轻量版）
# 用法: 右键「使用 PowerShell 运行」，或双击 一键运行.bat

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

function Ok($m){ Write-Host "[ ok ] $m" -ForegroundColor Green }
function Info($m){ Write-Host "[run ] $m" -ForegroundColor Cyan }
function Fail($m){ Write-Host "[ERR ] $m" -ForegroundColor Red; Read-Host "按回车退出"; exit 1 }

# 1) 检查 Python 环境
$py = Join-Path $Root '.venv\Scripts\python.exe'
if (-not (Test-Path $py)) {
    Fail "未找到 .venv\Scripts\python.exe。请先按 README 建虚拟环境并装依赖。"
}
Info "Python: $py"
$ver = & $py --version 2>&1
Ok $ver

# 2) 依赖自检
Info "检查依赖..."
& $py -c "import mitmproxy, playwright, google.protobuf, numpy, PIL, onnxruntime" 2>&1 | Out-Null
if ($LASTEXITCODE -ne 0) { Fail "依赖不完整，请运行: .venv\Scripts\python.exe -m pip install -r requirements.txt" }
Ok "依赖完整"

# 3) 模型自检
$model4 = Join-Path $Root 'models\mortal_official.onnx'
$model3 = Join-Path $Root 'models\mortal_sanma.onnx'
if (Test-Path $model4) { Ok "4麻 ONNX: mortal_official.onnx" } else { Write-Host "[warn] 缺 4麻 ONNX（4麻不可用）" -ForegroundColor Yellow }
if (Test-Path $model3) { Ok "3麻 ONNX: mortal_sanma.onnx" } else { Write-Host "[warn] 缺 3麻 ONNX（3麻不可用）" -ForegroundColor Yellow }

# 4) 设置文件
if (-not (Test-Path (Join-Path $Root 'settings.json'))) {
    if (Test-Path (Join-Path $Root 'settings.template.json')) {
        Copy-Item (Join-Path $Root 'settings.template.json') (Join-Path $Root 'settings.json')
        Ok "已从模板创建 settings.json"
    }
}

# 5) 浏览器内核（可选）
$env:PLAYWRIGHT_BROWSERS_PATH = '0'

# 6) 启动（需要管理员权限安装 MITM 证书）
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    Info "需要管理员权限安装 MITM 证书，正在提权..."
    Start-Process -FilePath (Join-Path $Root '一键运行.bat') -Verb RunAs -WorkingDirectory $Root
    exit 0
}

Info "启动 MahjongCopilot Lite..."
& $py main.py
