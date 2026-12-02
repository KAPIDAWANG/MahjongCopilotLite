# AGENTS.md —— AI 调试入口

> 本文件是给 AI 编码助手（DeepSeek / Claude Code / Codex / Cursor 等）的**第一站**。
> 目标：任意测试机把仓库交给 AI，无需人肉讲解即可定位问题、改代码、跑验证。
> 详细内容在 `docs/`，本文件只做路由与红线声明。

---

## 0. 一句话定位

雀魂（Mahjong Soul）网页版 AI 辅助程序**轻量版**：
**MITM 抓包 → liqi 协议解析 → mjai 状态机 → Mortal 模型推理（ONNX）→ HUD 叠加 / 自动打牌**

技术栈：Python 3.12 · tkinter GUI · mitmproxy · Playwright · **onnxruntime（默认）/ torch（备用）** · Rust 扩展 libriichi

体积：压缩包约 **150 MB**（旧版 922 MB）。靠 ONNX 替代 torch(1.2GB) + 系统浏览器替代 Chromium(286MB)。

---

## 1. AI 必读顺序（5 步）

| 步骤 | 文件 | 目的 |
|---|---|---|
| 1 | **本文件** `AGENTS.md` | 红线 + 速查表（当前） |
| 2 | [`docs/STRUCTURE.md`](docs/STRUCTURE.md) | **目录职责**：改哪个文件先看这里 |
| 3 | [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | 分层、线程模型、数据流 —— **改代码前必读** |
| 4 | [`docs/DEBUGGING.md`](docs/DEBUGGING.md) | 按症状排查手册 |
| 5 | [`docs/CONFIGURATION.md`](docs/CONFIGURATION.md) | 全量设置项与生效时机 |

打包相关见 [`docs/BUILD.md`](docs/BUILD.md)。

---

## 2. 硬约束（红线，违反必坏）

### 2.1 不许碰的路径

| 路径 | 原因 |
|---|---|
| `liqi_proto/liqi_pb2.py` | 由 `liqi.proto` **生成**，手改会被覆盖且协议对不上 |
| `libriichi/*.pyd`、`libriichi3p/*.pyd` | Rust 编译产物，无源码 |
| `settings.json`、`browser_data/`、`replays/`、`log/`、`static_cache/`、`mitm_config/` | gitignore 的运行时/隐私数据 |
| `models/*.pth`、`models/*.onnx` | 大文件权重，见 `.gitignore` 策略 |
| `../MahjongCopilot`、`E:\Code\MahjongVision` | 相邻项目，**只读参考，不改** |

### 2.2 线程铁律（最常见的崩溃源）

| 规则 | 违反后果 | 正确做法 |
|---|---|---|
| GUI 线程**不得**直接访问 Rust `mjai_bot.state` | `Already mutably borrowed` 崩溃 | 读 `bot_manager._get_state_snapshot()`（bot 线程转存的纯数据） |
| GUI 线程**不得**直接 `page.evaluate` | Playwright 跨线程异常 / HUD 卡死 | `browser._action_queue.put(...)`，由 BrowserThread 执行 |
| `bot/local/bot_local.py` 的 `self.lock` **必须是 `RLock`** | 普通 `Lock` 自锁 → BotThread 卡死 → 无推荐、无预警 | 保持 `threading.RLock()` |
| 改包必须在**转发前**（`mitm.websocket_message` 内） | 客户端收到旧数据 | 见 `_apply_skin_unlock()` |
| `bot/local/bot_local.py` 的 torch 引擎**必须延迟导入** | 顶层 import 会拉起 1.2GB torch，轻量包失效 | 保持函数内 `from bot.local.engine import get_engine` |

### 2.3 依赖版本陷阱

| 项 | 必须 | 原因 |
|---|---|---|
| `onnx` | **`==1.16.2`**（仅导出时需要） | 新版要求 `protobuf>=6.31`，会顶掉 `protobuf<5` 破坏 **mitmproxy** |
| `protobuf` | `>=4.25,<5` | mitmproxy 10.2.4 硬要求 |
| `torch` | `2.4.1+cpu`（可选，仅备用后端） | 2.15 缺 `VCRUNTIME140_THREADS.dll` |
| `riichi` | `>=0.1.1`（PyPI） | 仓库内 `libriichi/*.pyd` 在 Python 3.12 上加载失败，用 `riichi` 包替代 |
| `onnxruntime` | `>=1.17` | 默认推理后端 |

### 2.4 浏览器 / HUD 约定

- **不用 `--kiosk`**（多显示器下不生效，窗口只有 864×569）
- **不读 `window.innerWidth` 设 HUD 尺寸**（会污染 HUD 几何导致布局错乱）
- HUD canvas 必须 `pointerEvents='none'`（否则挡住打牌点击）
- 系统浏览器启动失败必须**回退 bundled**（`channel_fallback_order()` 已实现）

---

## 3. 验证命令（本目录用 `.venv`，非 `.venv-test`）

```bash
# 全量测试（当前基线：135 passed）
.venv\Scripts\python.exe -m pytest tests/ -q

# 版本
.venv\Scripts\python.exe main.py --version

# 语法检查（不执行，最快）
.venv\Scripts\python.exe -m py_compile <file.py>

# 导入探测
.venv\Scripts\python.exe -c "import sys;sys.path.insert(0,'.');import <module>"

# ONNX 导出（换模型时用）
.venv\Scripts\python.exe scripts\export_onnx.py models\mortal_official.pth

# 自托管 MJAPI 服务
.venv\Scripts\python.exe mjapi_server.py --model models\mortal_official.pth --port 4001
```

**改完代码的验收动作**：`pytest tests/ -q` 必须仍为 **135 passed**（或更多，但**不能少**）。

---

## 4. 高频错误速查表

| 现象 | 根因 | 修法 |
|---|---|---|
| `Already mutably borrowed` | GUI 线程碰了 Rust `mjai_bot.state` | 改用 `_get_state_snapshot()` |
| 推荐牌 + 概率全没 / HUD 卡在"向听6" | `bot_local.py` 用了普通 `Lock` 自锁死锁 | 改 `threading.RLock()` |
| 启动即报 `ModuleNotFoundError: torch` | 有人把 torch 引擎改回顶层 import | 恢复函数内延迟导入 |
| HUD 完全不出 | overlay 没启动 / JS 报错 | 查日志 `pageerror`；查 `js_draw_*` 变量是否声明（曾因缺 `GLOW` 报 `ReferenceError`） |
| HUD 位置错 / 挡打牌 | canvas 没设 `pointerEvents='none'` 或全屏尺寸污染 | 见 §2.4 |
| 全屏不生效 | 用了 `--kiosk` 或读 `innerWidth` | 用 `--window-size` + `viewport` |
| 角色全黑 / 点开无立绘 | 皮肤 ID 算错（`4000101` ≠ `400101`） | 正确规则：`'40' + str(charid)[4:] + '01'` |
| 装扮界面空白 / 不能切换 | 快速模式把装扮物品(`item`)也砍了 | `_unlock_bag` 必须保留全部 `item`，只裁 `loading_image` |
| 对局内装扮不生效 | 未填 `PlayerGameInfo.views`（大厅的 `all_common_views` 不是对局用的） | `_fill_player_views()` 填自己的槽位 |
| 换装后掉线 | `ResLogin` 无 `contract` 字段，误清空了缓存 | contract 只从 `ReqLoginBeat` 提取 |
| 系统 Edge 起不来 | CDP 版本跨度过大 | 自动回退 `bundled`；或设置改「自带 Chromium」 |
| ONNX 后端没生效 | `.onnx` 与 `.pth` 不同名 / 缺 `.json` 元数据 | 同目录同名；看日志 `4P engine backend:` |
| 装 onnx 后 mitmproxy 崩 | onnx 顶掉了 protobuf | `pip install onnx==1.16.2 "protobuf>=4.25,<5"` |
| 日志刷 `123 is not a valid MsgType` | 浏览器遥测 WS 被当 liqi 解析 | `mitm._apply_skin_unlock` 与 `bot_manager._process_msg` 都有 MsgType 守卫 |
| 对局结束 `AttributeError: NoneType.input` | `game_state` 已清空仍收到残余响应 | `_process_msg` 有 `game_state is None` 守卫 |
| 3 麻不可用 | 缺 `libriichi3p/*.pyd` 或 `model_file_3p` 未配 | 确认 `.pyd` 存在且 `settings.json` 的 `model_file_3p` 指向 `mortal_sanma.pth` |
| 证书未安装 / 启动报错 | 装根证书需管理员 | 用管理员首次启动，或看 `mitm_config/` |
| 模型 size mismatch 775 vs 1012 | 假模型（obs=775） | 换正版 V4 模型（obs=1012） |

---

## 5. 改动纪律

1. **先跑测试再改**：确认改动前基线是 135 passed
2. **改完再跑测试**：不能出现新的 failed
3. **不提交运行时数据**：见 `.gitignore`（`settings.json` / `browser_data/` / `replays/` / `log/` / `static_cache/` / `mitm_config/` / `.venv/`）
4. **提交信息用中文**：`fix: xxx` / `feat: xxx` / `docs: xxx` / `chore: xxx`
5. **本目录是独立 git 仓库**，不继承上级 `MahjongCopilot` 的历史

---

## 6. 关键文件索引

| 想看什么 | 去哪个文件 |
|---|---|
| 程序入口 | `main.py` |
| 总编排（线程、消息循环） | `bot_manager.py` |
| 抓包/改包 | `mitm.py` |
| 协议解析 | `liqi.py` + `liqi_proto/liqi_pb2.py` |
| 局面状态机（liqi→mjai） | `game/game_state.py` |
| 模型推理（**ONNX，默认**） | `bot/local/onnx_engine.py` |
| 模型推理（torch，备用） | `bot/local/engine.py`、`bot/local/model.py` |
| 后端选择与回退 | `bot/local/bot_local.py` |
| 浏览器 + HUD | `game/browser.py`、`game/hud_style.py` |
| 自动打牌 | `game/automation.py` |
| 预警规则 | `game/warning_rules.py` |
| 牌效分析 | `game/analyzer.py` |
| 全解锁改包 | `game/skin_unlock.py` |
| 设置项定义 | `common/settings.py` |
| 中英文文案 | `common/lan_str.py` |
| GUI | `gui/main_gui.py`、`gui/settings_window.py` |
| 打包 | `build/` + `docs/BUILD.md` |
