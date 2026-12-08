# MahjongCopilotLite

雀魂（Mahjong Soul）AI 辅助程序的**轻量版**：ONNX 推理 + 系统浏览器，包体从 922 MB 降到约 150 MB。

> 这是独立子项目，与上级 `MahjongCopilot` 目录**代码同源但不共享 git**。
> 上级目录用于实验与三麻训练；本目录是整理后的干净开发主线。

---

## 快速开始

> **重要：模型权重（`models/*.onnx`、`*.pth`）未入库**（gitignore）。
> 全新 clone 后第一次运行**能启动程序界面，但 AI 推荐/自动打不可用**，除非：
> 1) 把已导出的 `mortal_official.onnx` / `mortal_sanma.onnx` 放进 `models/`；或
> 2) 有 `mortal_official.pth` 时同意 bootstrap 自动下载 torch+onnx 并导出（约 1.2GB）。
> 模型文件请从项目发布页/作者处获取。

**最简单：双击 `一键运行.bat`（Windows）—— 零前置，无需手动装任何东西。**

只要能联网，首次运行会自动完成（约 3-10 分钟，取决于网速）：
- **自动探测本机 Python 3.12；若没有，自动通过 winget / 官网安装包静默安装**（仅当前用户，无需管理员）
- 新建 `.venv`（或从别的机器拷来的便携包自动修复 `pyvenv.cfg` 路径）
- 删除残留的 `distutils-precedence.pth`（消除 `_distutils_hack` 报错）
- 安装 `requirements.txt` 依赖
- 从 `settings.template.json` 生成 `settings.json`（不覆盖已有配置）
- 检测 ONNX 模型：缺失时给出明确提示；仅有 `.pth` 时询问是否下载 torch+onnx 并导出（需用户确认，体积巨大）
- 设置 `PLAYWRIGHT_BROWSERS_PATH=0`，用系统 Edge/Chrome 免下载浏览器内核

> 也就是说：别人从 git 上 clone / 下载本项目后，**双击 `一键运行.bat` 即可运行**，不需要预先安装 Python 或手动配置环境。
> 前提仅有：Windows 10/11 + 能联网（首次装 Python 和依赖）+ 已装 Microsoft Edge（Win10/11 一般自带）或 Chrome。

MITM 根证书会在程序首次启动时**以当前用户权限**安装，无需管理员/UAC。
若用户级安装失败，程序会提示手动执行 `certutil -user -addstore Root mitm_config\mitmproxy-ca-cert.cer`。

手动方式（等价）：
```bash
python bootstrap.py        # 自举并直接启动 main.py
python bootstrap.py --check # 只自检环境，不写文件
```

## 目录结构

```
MahjongCopilotLite/
├── main.py                 程序入口
├── bot_manager.py          编排层（主循环/消息分发/线程协调）
├── liqi.py                 雀魂协议解析
├── mitm.py                 MITM 抓包/改包
├── version                 版本号
│
├── bot/                    模型层
│   ├── bot.py              Bot 抽象基类
│   ├── factory.py          按设置创建 Bot
│   ├── local/              本地 Mortal 模型
│   │   ├── engine.py       torch 推理后端
│   │   ├── onnx_engine.py  ONNX 推理后端（轻量，推荐）
│   │   ├── model.py        Brain/DQN 网络结构（4 麻）
│   │   └── model3p.py      网络结构（3 麻）
│   ├── mjapi/              在线 MJAPI 服务客户端
│   └── akagiot/            AkagiOT 在线服务
│
├── game/                   游戏逻辑
│   ├── game_state.py       liqi → mjai 状态机
│   ├── browser.py          Playwright 浏览器 + HUD
│   ├── automation.py       自动打牌（点击/拖拽）
│   ├── hud_style.py        HUD 绘制（生成 JS）
│   ├── warning_rules.py    规则预警引擎
│   ├── analyzer.py         牌效分析
│   ├── winrate.py          胜率估计
│   ├── replay.py           牌谱记录
│   ├── skin_unlock.py      全解锁（MITM 改包）
│   └── img_proc.py         截图识别
│
├── common/                 公共层
│   ├── settings.py         设置项定义与校验
│   ├── lan_str.py          中英文文案
│   ├── mj_helper.py        麻将工具函数
│   ├── utils.py            路径/进程/DPI 等工具
│   └── log_helper.py       日志配置
│
├── gui/                    tkinter 桌面界面
│   ├── main_gui.py         主窗口
│   ├── settings_window.py  设置窗口
│   ├── replay_window.py    牌谱统计窗口
│   ├── help_window.py      帮助/更新窗口
│   ├── widgets.py          自定义控件
│   ├── utils.py            GUI 工具
│   └── theme.py            配色主题
│
├── liqi_proto/             由 .proto 生成的 protobuf 绑定（勿手改）
├── libriichi/              Rust 扩展（4 麻规则内核）
├── libriichi3p/            Rust 扩展（3 麻规则内核）
├── resources/              图标、帮助图、全解锁 ID 表
├── models/                 模型权重（已内置）
├── scripts/                导出/构建脚本
├── tools/                  评测与调试脚本（非运行时）
├── tests/                  pytest 测试（135 项）
├── docs/                   架构/调试/配置文档
├── build/                  打包产物与打包脚本输出目录
└── assets/                 README 截图
```

详见 [`docs/STRUCTURE.md`](docs/STRUCTURE.md)。

---

## 文档

| 文档 | 内容 |
|---|---|
| [`AGENTS.md`](AGENTS.md) | **AI 调试入口**：硬约束、错误速查表、验证命令 |
| [`docs/STRUCTURE.md`](docs/STRUCTURE.md) | 目录职责与文件归属说明 |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | 分层、线程模型、数据流、协议 |
| [`docs/DEBUGGING.md`](docs/DEBUGGING.md) | 按症状排查手册 |
| [`docs/CONFIGURATION.md`](docs/CONFIGURATION.md) | 全量设置项与生效时机 |
| [`docs/BUILD.md`](docs/BUILD.md) | 打包说明（轻量包制作流程） |

---

## 内置模型

| 文件 | 用途 | 大小 |
|---|---|---|
| `models/mortal_official.onnx` + `.json` | **4 麻推理（默认，ONNX）** | 42 MB |
| `models/mortal_official.pth` | 4 麻（torch 后端备用） | 125 MB |
| `models/mortal_sanma.pth` | **3 麻推理** | 29 MB |

> 3 麻依赖 `libriichi3p/*.pyd`（24 MB，已内置）。
> 若想减小体积，可删除 `mortal_official.pth`（仅在切回 torch 后端时需要）。

---

## 体积对比

| 方案 | 压缩后 | 说明 |
|---|---|---|
| 旧版（torch + 自带 Chromium） | 922 MB | 需要 1.2 GB torch 依赖 |
| **本轻量版（ONNX + 系统浏览器）** | **~150 MB** | 依赖 onnxruntime(54MB) |

---

## 测试

```bash
.venv\Scripts\python.exe -m pytest tests/ -q    # 135 passed
```

---

## 要求

- Windows 10/11 x64
- **已安装 Microsoft Edge（Win10/11 一般自带）或 Google Chrome**
  - 本轻量版**不带内置 Chromium**（省 286 MB）
  - 两者都没有时：程序会在状态栏提示解决方法，不会静默失败
  - 也可自行安装内置内核：`.venv\Scripts\python.exe -m playwright install chromium`，
    再把设置「浏览器内核」改回「自带 Chromium」

## 注意

- 第三方辅助可能违反游戏服务条款，风险自负
- 首次运行需管理员权限（安装 MITM 证书）
- 全解锁（全皮肤/角色/装扮）默认开启，开箱即用；仅本地视觉生效，**可能封号**，如需关闭可在设置中取消勾选

---

## 许可

GPLv3，见 [LICENSE](LICENSE)。
设计与功能实现参考 [Akagi](https://github.com/shinkuan/Akagi)。
