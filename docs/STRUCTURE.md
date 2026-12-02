# 目录结构说明（STRUCTURE）

> 本文解释每个目录/文件的职责，以及**为什么这样归类**。
> 目标是：任何人（或 AI）拿到这个仓库，30 秒内知道该改哪个文件。

---

## 顶层布局原则

1. **代码包保持顶层**（`bot/` `common/` `game/` `gui/`），不嵌套到 `src/` 或 `core/`。
   → 原因：全部代码用 `from common.settings import Settings` 这类**绝对导入**，
   挪进子目录会导致上百处 import 断裂。保持顶层 = 零改动可运行。
2. **非代码资产分区**：`resources/`（运行时必需）、`assets/`（README 截图）、
   `models/`（权重）、`docs/`（文档）、`tools/`（可选脚本）、`build/`（打包产物）。
3. **运行时生成物一律 gitignore**：`log/` `replays/` `browser_data/` `static_cache/`
   `mitm_config/` `settings.json` `skin_unlock_config.json` `.venv/`。

---

## 运行时必需（打包要带）

| 路径 | 职责 | 入口/被谁用 |
|---|---|---|
| `main.py` | 程序入口（argparse + 日志 + 启动 GUI） | — |
| `bot_manager.py` | **编排层**：主循环、消息分发、线程协调、HUD 驱动 | `main.py` |
| `liqi.py` | 雀魂 WS 协议解析（NOTIFY/REQ/RES + protobuf） | `bot_manager`、`game_state` |
| `mitm.py` | MITM 代理 addon：抓包、改包、静态缓存 | `bot_manager` |
| `proxinject.py` | 对客户端注入代理（非网页版） | `bot_manager` |
| `vision_launcher.py` | 拉起 MahjongVision（纯视觉模式） | `bot_manager` |
| `updater.py` | 版本检查与更新 | `gui/main_gui` |
| `mjapi_server.py` | 自托管 MJAPI 兼容服务（可选） | 独立运行 |
| `version` | 版本号字符串 | `main.py`、`updater.py` |
| `LICENSE` | GPLv3 | — |
| `.pylintrc` | pylint 配置 | 开发工具 |

### `bot/` — 模型层

| 文件 | 职责 |
|---|---|
| `bot.py` | `Bot` 抽象基类 + `BotMjai`（封装 `libriichi.mjai.Bot`） |
| `factory.py` | 按 `settings.model_type` 创建 Bot 实例 |
| `local/bot_local.py` | 本地模型 Bot，**4麻/3麻引擎选择 + 失败回退** |
| `local/engine.py` | torch 推理后端（`MortalEngine`） |
| `local/onnx_engine.py` | **ONNX 推理后端**（`OnnxEngine`，不 import torch） |
| `local/model.py` | `Brain`/`DQN`/`ResNet` 网络结构（4 麻，version 1-4） |
| `local/engine3p.py` | 3 麻 torch 后端 |
| `local/model3p.py` | 3 麻网络结构 |
| `mjapi/mjapi.py` | MJAPI HTTP 客户端 |
| `mjapi/bot_mjapi.py` | MJAPI 后端 Bot |
| `mjapi/shadow.py` | 影子模型（仅提示不出牌） |
| `akagiot/engine.py` | AkagiOT 引擎 |
| `akagiot/bot_akagiot.py` | AkagiOT 后端 Bot |

### `game/` — 游戏逻辑

| 文件 | 职责 |
|---|---|
| `game_state.py` | **liqi → mjai 状态机**（`KyokuState` + `GameState.ms_*`） |
| `browser.py` | Playwright 驱动 + HUD 注入 + 鼠标动作队列 |
| `automation.py` | 自动打牌（生成点击/拖拽步骤序列） |
| `hud_style.py` | HUD 绘制（**生成 JS 字符串**注入 canvas） |
| `warning_rules.py` | 规则预警引擎（清一色/国士/七对/立直等） |
| `analyzer.py` | 牌效分析（向听/进张/危险度） |
| `winrate.py` | 和牌率/放铳率/顺位概率估计 |
| `replay.py` | 牌谱记录（gzip JSONL） |
| `skin_unlock.py` | 全解锁 MITM 改包（角色/皮肤/装扮/称号/表情） |
| `img_proc.py` | 截图识别（大厅/房间状态判断） |

### `common/` — 公共层

| 文件 | 职责 |
|---|---|
| `settings.py` | **全部设置项定义 + 默认值 + 校验** |
| `lan_str.py` | 中英文文案（`ZHS`/`EN`） |
| `mj_helper.py` | 麻将工具（牌转换/`GameInfo` 数据类） |
| `utils.py` | 路径（`sub_file`/`Folder`）、进程、DPI、异常类型 |
| `log_helper.py` | 日志配置（RotatingFileHandler） |

### `gui/` — 桌面界面

| 文件 | 职责 |
|---|---|
| `main_gui.py` | 主窗口（状态栏/按钮/自动加入） |
| `settings_window.py` | 设置窗口（所有配置项 UI） |
| `replay_window.py` | 牌谱统计窗口 |
| `help_window.py` | 帮助/更新窗口 |
| `widgets.py` | 自定义控件（开关按钮、计时器） |
| `utils.py` | GUI 辅助（DPI、字体） |
| `theme.py` | 配色主题（浅色） |

### 二进制/生成（勿手改）

| 路径 | 说明 |
|---|---|
| `liqi_proto/liqi_pb2.py` | 由 `liqi.proto` 生成 |
| `liqi_proto/liqi.json` | protobuf JSON 描述（解析方法表用） |
| `liqi_proto/liqi.proto` | 协议源定义 |
| `libriichi/libriichi.pyd` | Rust 扩展（4 麻规则内核，PyO3） |
| `libriichi3p/libriichi3p-*.pyd` | Rust 扩展（3 麻规则内核） |

---

## 非运行时（打包可排除）

| 路径 | 职责 | 说明 |
|---|---|---|
| `docs/` | 架构/调试/配置/构建文档 | 建议打包时**保留**（供调试） |
| `docs/archive/` | 历史方案存档 | 打包可排除 |
| `assets/` | README 截图与 drawio | 打包可排除 |
| `tools/` | 评测与调试脚本 | 打包可排除 |
| `tests/` | pytest 测试（135 项） | 打包可排除 |
| `build/` | **打包产物输出目录** | 不打包 |
| `scripts/export_onnx.py` | **导出 ONNX 模型**（开发用，打包保留便于换模型） | 运行时不需要 |

### `tools/` 明细

| 文件 | 用途 |
|---|---|
| `eval_models.py` | 1v3 联盟对战评测模型强度 |
| `parse_eval.py` | 解析评测结果（配对 t 检验、置信区间） |
| `read_tb.py` | 读取 TensorBoard 日志 |
| `tb_http.py` | TensorBoard 简易 HTTP 服务 |

---

## 运行时生成（gitignore，勿提交）

| 路径 | 内容 | 能否删 |
|---|---|---|
| `.venv/` | Python 虚拟环境 | 可重建 |
| `settings.json` | 用户设置（含可能敏感信息） | 会重建 |
| `skin_unlock_config.json` | 全解锁选择 | 会重建 |
| `log/` | 运行日志 | 可删 |
| `replays/` | 牌谱 | 有价值，自行备份 |
| `browser_data/` | 浏览器 profile（**含登录态**） | 删了要重新登录 |
| `static_cache/` | 静态资源缓存 | 删了首次进游戏变慢 |
| `mitm_config/` | MITM 证书 | 删了要重装证书（需 UAC） |

---

## 与上级 MahjongCopilot 的差异

本目录是从 `../MahjongCopilot` **整理复制**而来的独立项目：

| 项 | 上级（实验/训练） | 本目录（开发主线） |
|---|---|---|
| git | 有（含全部历史） | **独立仓库**（新历史） |
| 三麻训练脚本 | `fetch_sanma_data.py`、`setup_and_train_3p.sh`、`_sanma_work/` | ❌ 不要（属训练环境） |
| 运行时数据 | 混杂在根目录 | ❌ 全部 gitignore |
| 文档 | 20 份散落根目录 | ✅ 整理到 `docs/`，过期归档 |
| 打包脚本 | 3 个（含废弃的） | ✅ 统一到 `build/` |
| 评测脚本 | 散落根目录 | ✅ 归入 `tools/` |

> **同步策略**：本目录为开发主线。上级的改动需手动搬过来（或反过来弃用上级）。
