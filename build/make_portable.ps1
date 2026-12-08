# 生成轻量便携包（MahjongCopilotLite）
#
# 产出: build\dist\MahjongCopilotLite_portable.zip
# 策略: 源码 + 裁剪后的 .venv（无 torch / onnx / Chromium）+ 双模型（4麻3麻 ONNX）+ 3麻 pyd
#
# 前置:
#   1) .venv 已建好并装完 requirements.txt
#   2) models\ 下已有 mortal_official.onnx/.json 与 mortal_sanma.onnx/.json
#      （没有就先跑 scripts\export_onnx*.py）
#
# 用法: powershell -ExecutionPolicy Bypass -File build\make_portable.ps1
$ErrorActionPreference = 'Stop'
$Root  = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$Build = Join-Path $Root 'build'
$Dist  = Join-Path $Build 'dist'
$Stage = Join-Path $Build 'stage\MahjongCopilotLite'
$Zip   = Join-Path $Dist 'MahjongCopilotLite_portable.zip'

function Ok($m){ Write-Host "[ ok ] $m" -ForegroundColor Green }
function Info($m){ Write-Host "[run ] $m" -ForegroundColor Cyan }
function Warn($m){ Write-Host "[warn] $m" -ForegroundColor Yellow }

Info "Preparing LIGHT portable package..."
if (Test-Path $Stage) { Remove-Item $Stage -Recurse -Force }
New-Item -ItemType Directory -Path $Stage -Force | Out-Null
New-Item -ItemType Directory -Path $Dist  -Force | Out-Null

# ---------- 1. 复制源码 ----------
Info "Copying source..."
$excludeNames = @('.git','.venv','__pycache__','log','replays','browser_data','mitm_config',
                  'static_cache','build','dist','dist_release','temp','tmp','.pytest_cache',
                  '_sanma_work','.agent-teams','proxinject','models')
# 额外排除：pytest 临时目录（跑测试后可能在项目内生成）
$excludePatterns = @('pytest-of-*', '.pytest_tmp*')
$excludeFiles = @('*.pyc','*.log','*.bak','*.gz','settings.json','skin_unlock_config.json')
Get-ChildItem $Root -Force | Where-Object {
    $n = $_.Name
    if ($excludeNames -contains $n) { return $false }
    if ($_.Extension -in @('.pyc','.log','.bak','.gz')) { return $false }
    if ($n -in @('settings.json','skin_unlock_config.json')) { return $false }
    foreach ($pat in $excludePatterns) { if ($n -like $pat) { return $false } }
    return $true
} | ForEach-Object { Copy-Item $_.FullName -Destination $Stage -Recurse -Force }
Ok "source copied"

# ---------- 2. 复制并裁剪 .venv ----------
Info "Copying .venv (prune torch/onnx/sympy/networkx/Chromium)..."
$venvSrc = Join-Path $Root '.venv'
if (-not (Test-Path $venvSrc)) { throw ".venv not found: $venvSrc" }
$venvDst = Join-Path $Stage '.venv'

$sp = 'Lib\site-packages'
$excludeDirs = @(
    "$sp\torch", "$sp\torchgen", "$sp\functorch", "$sp\sympy", "$sp\networkx",
    "$sp\onnx", "$sp\torchaudio", "$sp\torchvision",
    "$sp\hf_xet", "$sp\tokenizers", "$sp\triton",
    "$sp\playwright\driver\package\.local-browsers"
)
$rcArgs = @($venvSrc, $venvDst, '/E', '/NFL', '/NDL', '/NJH', '/NJS', '/nc', '/ns', '/np')
foreach ($d in $excludeDirs) { $rcArgs += @('/XD', (Join-Path $venvSrc $d)) }
& robocopy @rcArgs | Out-Null
if ($LASTEXITCODE -ge 8) { throw "robocopy failed: $LASTEXITCODE" }
Ok "venv copied"

# 二次兜底（robocopy 排除失败也不至于包巨大）
Info "Secondary prune..."
foreach ($big in @('torch','torchgen','functorch','sympy','networkx','onnx',
                   'torchaudio','torchvision','hf_xet','tokenizers','triton')) {
    $p = Join-Path $venvDst "Lib\site-packages\$big"
    if (Test-Path $p) { Remove-Item $p -Recurse -Force -ErrorAction SilentlyContinue; Write-Host "  [prune] $big" }
}
$lb = Join-Path $venvDst 'Lib\site-packages\playwright\driver\package\.local-browsers'
if (Test-Path $lb) { Remove-Item $lb -Recurse -Force -ErrorAction SilentlyContinue; Write-Host "  [prune] local-browsers" }
Get-ChildItem $venvDst -Recurse -Directory -Filter '__pycache__' -ErrorAction SilentlyContinue |
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
foreach ($junk in @('pip','setuptools','wheel','pkg_resources','_distutils_hack')) {
    $p = Join-Path $venvDst "Lib\site-packages\$junk"
    if (Test-Path $p) { Remove-Item $p -Recurse -Force -ErrorAction SilentlyContinue }
}
Ok "prune done"

# ---------- 3. 模型 ----------
Info "Checking models..."
New-Item -ItemType Directory -Path (Join-Path $Stage 'models') -Force | Out-Null
$need = @(
    'models\mortal_official.onnx','models\mortal_official.json',
    'models\mortal_sanma.onnx','models\mortal_sanma.json'
)
foreach ($m in $need) {
    $p = Join-Path $Root $m
    if (Test-Path $p) {
        Copy-Item $p (Join-Path $Stage 'models') -Force
        Ok ("  {0} ({1:N1} MB)" -f $m, ((Get-Item $p).Length / 1MB))
    }
    else { Warn ("  MISSING: {0}  -> 跑 scripts\export_onnx*.py" -f $m) }
}
# .pth 可选：默认不打包（只在用 torch 后端时需要，会 +154MB）
$includePth = $false
if ($includePth) {
    Copy-Item (Join-Path $Root 'models\mortal_official.pth') (Join-Path $Stage 'models') -Force -ErrorAction SilentlyContinue
    Copy-Item (Join-Path $Root 'models\mortal_sanma.pth')    (Join-Path $Stage 'models') -Force -ErrorAction SilentlyContinue
    Ok "  .pth 已打包（torch 后端可用）"
} else {
    Ok "  .pth 未打包（省 154MB；如需 torch 后端请把 `$includePth 改为 `$true）"
}

# ---------- 4. 3麻 Rust 扩展（必需） ----------
Info "Checking libriichi3p..."
$pyd3 = Get-ChildItem (Join-Path $Stage 'libriichi3p') -Filter '*.pyd' -ErrorAction SilentlyContinue
if ($pyd3) { Ok ("  libriichi3p pyd present ({0:N1} MB)" -f ($pyd3[0].Length / 1MB)) }
else { Warn "  libriichi3p/*.pyd 缺失 -> 3麻不可用" }

# ---------- 5. settings ----------
Info "Writing clean settings.json..."
if (Test-Path (Join-Path $Root 'settings.template.json')) {
    Copy-Item (Join-Path $Root 'settings.template.json') (Join-Path $Stage 'settings.json') -Force
    Ok "settings.json from template"
} else { Warn "settings.template.json missing" }

# ---------- 6. 压缩 ----------
Info "Compressing..."
if (Test-Path $Zip) { Remove-Item $Zip -Force }
Compress-Archive -Path (Join-Path $Stage '*') -DestinationPath $Zip -CompressionLevel Optimal
$sizeMB = (Get-Item $Zip).Length / 1MB
Ok ("Package ready: {0} ({1:N0} MB)" -f $Zip, $sizeMB)

# ---------- 7. 校验 ----------
Info "Verifying..."
Add-Type -AssemblyName System.IO.Compression.FileSystem
$arc = [System.IO.Compression.ZipFile]::OpenRead($Zip)
$names = $arc.Entries | ForEach-Object { $_.FullName }
$arc.Dispose()

$required = @('main.py','run.ps1','一键运行.bat','.venv\Scripts\python.exe','settings.json',
              'AGENTS.md','docs\STRUCTURE.md','docs\ARCHITECTURE.md','docs\BUILD.md',
              'models\mortal_official.onnx','models\mortal_sanma.onnx')
foreach ($f in $required) {
    if (-not ($names -match ([regex]::Escape($f)))) { Warn "MISSING: $f" }
}

$forbidden = $names | Where-Object {
    $_ -match '\\site-packages\\(torch|sympy|networkx|onnx)\\' -or
    $_ -match 'local-browsers' -or
    $_ -match '\.pth$'
}
if ($forbidden) {
    $sample = ($forbidden | Select-Object -First 3) -join '; '
    Warn ("FORBIDDEN ({0}): {1}" -f $forbidden.Count, $sample)
} else { Ok "no torch/onnx/sympy/networkx/Chromium/.pth" }

$bad = $names | Where-Object { $_ -match '^(log|replays|browser_data|mitm_config)[\\/]' }
if ($bad) { Warn "SENSITIVE: $($bad -join ', ')" } else { Ok "no sensitive data" }

Write-Host ""
Write-Host ("FINAL SIZE: {0:N0} MB  ->  {1}" -f $sizeMB, $Zip) -ForegroundColor Green
