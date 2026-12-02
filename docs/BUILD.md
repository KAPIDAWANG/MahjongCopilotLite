# 打包说明（BUILD）

> 轻量包制作流程。产物输出到 `build/`。
> 目标体积：**压缩后约 150 MB**（旧版 922 MB）。

---

## 一、体积从哪来 / 砍掉了什么

| 项 | 原体积 | 轻量版处理 | 结果 |
|---|---|---|---|
| `torch` | 1.2 GB | 删（改用 onnxruntime） | 0 |
| `sympy` / `networkx` | 91 MB | 删（torch 的依赖） | 0 |
| `onnx` | 54 MB | 删（**仅导出时需要**，运行不需要） | 0 |
| Chromium（playwright） | 286 MB | 删（改用系统 Edge/Chrome） | 0 |
| `onnxruntime` | — | **保留** | 54 MB |
| Playwright 驱动 `node.exe` | 67 MB | **保留**（Playwright 必须） | 67 MB |
| 模型（4麻 onnx + json） | — | **保留** | 42 MB |
| 模型（4麻 pth） | 125 MB | **可选删**（仅 torch 后端需要） | 0 或 125 MB |
| 模型（3麻 pth） | 29 MB | **保留**（3麻必需） | 29 MB |
| `libriichi3p/*.pyd` | 24 MB | **保留**（3麻必需） | 24 MB |

**最小配置**（只保留 4麻 onnx + 3麻）：约 150 MB
**完整配置**（含 4麻 pth）：约 270 MB

---

## 二、打包前置

```bash
# 1) 建虚拟环境并装依赖（完整版，含 torch 用于导出）
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2) 导出 ONNX（若 models/ 里已有 .onnx 可跳过）
.venv\Scripts\python.exe scripts\export_onnx.py models\mortal_official.pth

# 3) （可选）导出 3 麻 ONNX —— 目前 3 麻仍走 torch 后端，暂不支持 ONNX
#    因此 3 麻保留 .pth + torch 才能用；若只要 4 麻可跳过
```

> ⚠️ **重要**：3 麻目前只支持 **torch 后端**（`engine3p.py`）。
> 所以"全含 3 麻"的包**必须保留 torch**（+1.2GB），或接受 3 麻不可用。
> 若要真正轻量，建议发布纯 4 麻包；三麻需求请单独出包。

---

## 三、打包方式（两种）

### 方式 A：绿色便携包（源码 + 裁剪后的 venv）

```powershell
powershell -ExecutionPolicy Bypass -File build\make_portable.ps1
```

产物：`build\dist\MahjongCopilotLite_portable.zip`

脚本做的事：
1. 复制源码（排除 `__pycache__` / 运行时目录 / `build`）
2. 复制 `.venv` 但**排除** `torch` / `sympy` / `networkx` / `onnx` / `.local-browsers`
3. 写入干净 `settings.json`（`model_backend=onnx`、`browser_channel=msedge`）
4. 复制模型与 `libriichi3p/*.pyd`
5. 压缩并校验（确认无 torch/Chromium 残留）

### 方式 B：仅打包模型与补丁（对方已有源码）

```powershell
powershell -ExecutionPolicy Bypass -File build\make_model_pack.ps1
```

产物：`build\dist\MahjongCopilotLite_models.zip`（约 70 MB，只含模型 + pyd）

---

## 四、验证清单（发包前必做）

```bash
# 1) 测试全绿
.venv\Scripts\python.exe -m pytest tests/ -q      # 期望 135 passed

# 2) 解压到全新目录，用包内 venv 跑
cd <解压目录>
.venv\Scripts\python.exe main.py --version

# 3) 启动实测
双击 一键运行.bat
# 检查日志：
#   - browser launched with channel=msedge
#   - 4P engine backend: onnx
#   - 无 Traceback
```

**必须确认无以下内容**（脚本会自动检查）：
- `.venv/Lib/site-packages/torch/`
- `.venv/Lib/site-packages/playwright/driver/package/.local-browsers/`
- `*.pth`（若走纯 4 麻轻量配置）

---

## 五、常见打包问题

| 现象 | 原因 | 修法 |
|---|---|---|
| 打包后启动报 `ModuleNotFoundError: torch` | 用了 torch 后端但 torch 被裁 | 设置 `model_backend=onnx`；或保留 torch |
| 启动报 `ModuleNotFoundError: onnxruntime` | 裁剪时误删 | 确认 `onnxruntime` 未在排除列表 |
| 包体仍然很大 | 排除规则路径写错（少了 `Lib\site-packages\` 前缀） | 检查脚本 `$excludeDirs` |
| 中文文件名乱码 | PowerShell 输出编码 | 仅显示问题，zip 内正确 |
| `Compress-Archive` 报路径过长 | Windows 260 字符限制 | 缩短解压路径，或用 7z |
| 对方机器没装 Edge/Chrome | 系统浏览器不存在，且轻量包不带 Chromium | 程序会在状态栏显示**可操作提示**（安装 Edge/Chrome，或 `playwright install chromium` 并改回「自带 Chromium」）。详见下节。 |

---

## 五之二、浏览器依赖与降级行为

轻量包**不带** Chromium（省 286 MB），因此依赖系统浏览器。启动时的行为：

```
browser_channel = msedge  →  尝试 msedge → 失败 → 尝试 bundled(内置 Chromium)
                                        ↘ 都失败 → 状态栏红色提示 + 日志写明解决方法
```

**给测试者的前置要求**（务必写进发放说明）：

> 需要 Windows 10/11，且已安装 **Microsoft Edge**（系统一般自带）**或 Google Chrome**。

**如果对方既没有 Edge 也没有 Chrome**，程序不会静默失败，而是：

1. GUI 状态栏（最后一列）显示红色：`无法启动浏览器。本轻量版不带内置 Chromium，需要系统安装 Microsoft Edge 或 Google Chrome。`
2. 日志 `log/*.log` 记录完整提示与最后一次失败原因
3. 解决方法写在提示里：
   - 装 Edge / Chrome，或
   - 装内置内核：`.venv\Scripts\python.exe -m playwright install chromium`，
     再把设置「浏览器内核」改回「自带 Chromium」

> 实现位置：`game/browser.py` 的 `browser_unavailable_hint()` + `GameBrowser.get_browser_error()`；
> GUI 展示：`gui/main_gui.py` 的 `_get_status_text_icon()`（跟在 game_error 之后、zoom 检查之前）。

---

## 六、发布前隐私检查

必须确认不包含：

- `settings.json` 里的账号 / token / apikey
- `browser_data/`（含登录态）
- `mitm_config/`（证书私钥）
- `replays/`（牌谱）
- `log/`（日志可能含账号信息）
- `skin_unlock_config.json`（个人选择）

脚本已默认排除。**发版前请再人工 `unzip -l` 核对一遍。**
