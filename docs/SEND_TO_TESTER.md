# 给测试者的发放说明（模板）

> 你在把它发给朋友时，可直接复制下面「发给朋友的话」那一段。

---

## 一、要发的东西（1 个文件）

```
MahjongCopilotLite_portable.zip      143 MB
```

位置：`E:\Code\MahjongCopilot\MahjongCopilotLite\build\dist\MahjongCopilotLite_portable.zip`

**里面已经包含：**
- 完整 Python 环境（`.venv`，已裁剪）
- 4 麻模型 `models/mortal_official.onnx`（42 MB）
- 3 麻模型 `models/mortal_sanma.onnx`（9.8 MB）
- 3 麻规则内核 `libriichi3p/*.pyd`（24 MB）
- 全部源码 + 文档

**不需要单独发模型，也不需要对方装 Python / torch。**

---

## 二、发给朋友的话（可直接复制）

```
这是一个雀魂 AI 辅助程序（轻量版），麻烦帮我测试一下。

【怎么装】
1. 把 zip 解压到一个路径不含中文和空格的目录，比如 D:\MJLite
2. 双击 一键运行.bat
3. 首次会弹 UAC 提示，点「是」（安装 MITM 证书，只需一次）
4. 程序会自动打开浏览器，登录雀魂网页版就能用

【前提要求】
- Windows 10/11
- 必须已装 Microsoft Edge（Win10/11 一般自带）或 Google Chrome
  （这个轻量版不带内置浏览器内核，靠系统的）

【可能遇到的提示】
- 如果状态栏红色显示「无法启动浏览器」，说明既没装 Edge 也没装 Chrome，
  装任一个就行
- 如果提示证书问题，用管理员身份重新双击 一键运行.bat

【帮我看看这些】
1. AI 推荐牌和概率有没有出现？位置对不对？
2. 右上角的 HUD 面板能拖动吗？
3. 预警（四家威胁）有没有显示？
4. 三麻能正常用吗？
5. 有没有卡顿、报错、闪退？

【出问题请给我】
程序目录下的 log 文件夹里最新的那个 .log 文件

【说明】
- 第三方辅助可能违反游戏服务条款，用小号测试更稳妥
- 全解锁（全皮肤/角色/装扮）默认开启，开箱即用；不想要的话在设置里自己取消勾选（有封号风险，仅本地视觉）
```

---

## 三、发给之前自己要做的检查

- [ ] 解压后能双击 `一键运行.bat` 正常起来（本地先试一遍）
- [ ] 确认包里 `settings.json` 没有你自己的账号信息
  （打包脚本会自动写入干净模板，但仍建议 `unzip -l` 看一眼）
- [ ] 确认没有 `browser_data/`（含你的登录态）
- [ ] 确认没有 `replays/`（你的牌谱）

我已在打包时排除上述内容，但**发出去前建议再确认一次**。

---

## 四、对方目录结构（解压后长这样）

```
MJLite\
├── 一键运行.bat          ← 双击这个
├── run.ps1
├── main.py
├── settings.json
├── README.md             ← 对方看这个
├── AGENTS.md
├── docs\                 ← 架构/调试/配置文档
├── models\
│   ├── mortal_official.onnx   4麻
│   ├── mortal_sanma.onnx      3麻
│   └── *.json
├── .venv\                ← 内置 Python 环境（1.9G→裁剪后）
├── bot\ common\ game\ gui\
├── liqi_proto\ libriichi\ libriichi3p\
├── resources\ scripts\ tests\ tools\
└── log\                  ← 出问题看这里（首次运行后生成）
```

---

## 五、如果对方反馈「打不开」

按这个顺序查：

| 现象 | 原因 | 让对方做什么 |
|---|---|---|
| 双击 bat 一闪而过 | 路径含中文/空格，或没装 VC++ 运行库 | 换路径到 `D:\MJLite` 重试 |
| 状态栏红字「无法启动浏览器」 | 没装 Edge/Chrome | 装 Microsoft Edge |
| 提示证书错误 | 没点 UAC 的「是」 | 右键 bat → 以管理员身份运行 |
| 窗口打开但游戏连不上 | 证书没装成功 | 删 `mitm_config\` 目录重试 |
| 一直显示「未在游戏中」 | 浏览器代理没生效 | 检查设置里 `mitm_port` 是否 11018 |

让对方把 `log\` 下最新 `.log` 发给你，你按 `docs/DEBUGGING.md` 排查。
