# Satellite-To-Ground Link Budget（PySide6 + AI）

一个用于星地链路预算计算的桌面工具：计算**遥控上行 / 上注上行 / 遥测下行 / 数传下行**四条链路的
C/N0、Eb/N0、P/N0 与链路余量，并以绿/黄/红三色指示灯直观展示链路状态；同时集成 DeepSeek 在线
AI 分析，可对当前计算结果给出专业、量化的优化建议。

> 本版本已从 `customtkinter` 完全重构为 **PySide6**（原生现代控件 + QSS 样式表 + 深/浅主题）。

---

## 当前版本：Web 前端 + Qt 外壳（推荐）

2026-12 起主线版本把界面重写为单页 Web 应用（`web/` 目录），由 PySide6 QtWebEngine
外壳承载，打包为 `LinkBudget.exe`：

- **逐链路调制 / 编码**：四条链路各自选调制（BPSK / QPSK / 8PSK / 16APSK）、
  编码（15 种，含 LDPC 7/8、Turbo 1/6、RS+卷积 1/2 等）与目标 BER，
  门限按本链路配置实时计算。
- **余量 vs 仰角**：右上角切换链路，18 个仰角点（5°→90°）扫描，保留 3 dB 参考线。
- **导出 Excel**：4 个工作表，依次为 遥控上行 / 遥测下行 / 上注上行 / 数传下行，
  行结构对齐链路预算模板，单元格全部居中，文件直接写到 exe 同目录。
- **AI 分析**：抽屉内配置服务商（DeepSeek / 阿里云百炼 / Kimi / 智谱 / OpenAI /
  自定义）、Base URL、模型与 API Key；请求经本机 HTTP 服务转发，绕开跨域限制。
- **启动动画**：Pad 侧 Hermes CN 前端那套五步授权流程，品牌字样替换为本项目名。

运行与打包：

```bash
cd web
python launcher_qt_http.py                            # 开发态直接运行
python -m PyInstaller LinkBudget.spec --noconfirm     # 产物在 dist/LinkBudget/
```

体积约 485 MB（内置 Chromium 渲染内核，不依赖系统 Edge，解压即用）。

> 下面两个章节描述的是早期的 PySide6 原生控件版本，保留作参考与对照。

---

## 一、项目结构

```
AI Link Budget/
├── main.py                      # 程序入口（QApplication + 主题 QSS + 登录框 → 主窗口）
├── ui_main.py                   # PySide6 主窗口（参数卡片 / 结果卡片 / 历史表格 / AI 入口）
├── ui_dialogs.py                # 登录对话框 LoginDialog + AI 对话对话框 AIChatDialog
├── link_budget_calculator.py    # 14 个链路预算计算函数（公式与规格书完全一致，基于 numpy）
├── ai_chat.py                   # DeepSeek API 调用 / 上下文构建 / 错误处理
├── config_manager.py            # 配置与 API Key 管理（Fernet 加密 + PBKDF2 机器绑定派生）
├── history_manager.py           # AI 聊天历史 SQLite 存储与加载
├── config/
│   └── system_params.yaml       # 默认参数配置
├── database/
│   ├── __init__.py
│   └── db_manager.py            # 链路预算历史记录 SQLite 操作
├── legacy/                      # 历史留档（不参与运行）
│   ├── ui_main.py.bak           # 原始备份
│   └── ui_main_ctk_legacy.py.bak # 旧 customtkinter 版 ui_main.py 备份
├── requirements.txt             # 依赖清单（固定版本）
├── SatLinkBudget.spec            # PyInstaller 打包配方（等价于 build_exe.bat）
├── build_exe.bat                # PyInstaller 一键打包脚本（Windows，GBK 编码）
├── README.md                    # 本文件
└── .gitignore
```

> 运行时自动生成、不入库：`history.db` / `chat_history.db`、`config/user_config.json`、
> `build/`、`dist/`、`.venv/`、`__pycache__/`。

---

## 二、功能列表

### 1. 链路预算计算（核心）
- 四条链路：**遥控上行 TTC / 上注上行 Data_Uplink / 遥测下行 Telemetry / 数传下行 Data_Downlink**
- 计算量：C/N0（dBHz）、Eb/N0（dB）、P/N0_Real / P/N0_Need（dBHz）、链路余量（dB）
- 状态阈值：**余量 > 3 dB → ✅ 良好（绿）；> 0 dB → ⚠️ 临界（黄）；否则 → ❌ 中断（红）**
- 算法、参数、默认值与旧版 `customtkinter` 版**完全等价**；结果写入 SQLite 历史表（每次 4 条记录）

### 2. 参数输入（共 24 个输入项 + 地面站下拉选择 + 仰角/EIRP/G-T）
| 分组 | 输入项 |
| --- | --- |
| 卫星与轨道 | 遥测EIRP、数传EIRP、卫星G/T、轨道高度、轨道倾角 |
| 链路频率与速率 | 遥控/遥测/上注/数传 频率与速率（共 8 项） |
| 地面站 | 站点下拉（13m/12m/7.5m/4.5m/1.8m，自动带出 EIRP/G-T）、仰角、EIRP、G/T |
| 链路损耗 | 大气衰减、极化损耗、解码损失、编码增益 |
| 高级参数（可折叠） | BPSK/QPSK 理论EbN0、三路功率分配损耗、地球半径、玻尔兹曼常量（后两项只读） |

- 默认值来自 `config/system_params.yaml`，采用 `_deep_merge` 合并内置默认配置；
- YAML 读取失败时回退默认值并打印告警（`⚠️ YAML加载失败，使用默认配置: ...`）。

### 3. 历史记录
- 底部表格：ID / 链路 / 时间 / 高度 / 频率 / EIRP / 余量 / 状态，最多显示 30 行；
- **双击任意行回填参数**（回填规则与旧版 `load_history_to_input` 一致）；
- 「计算并保存」「清空历史（二次确认）」按钮。

### 4. 主题与外观
- 深色主题（深灰/藏蓝底 + 亮色强调）+ 浅色主题，一键切换并**持久化**到用户配置；
- 圆角卡片分组、微软雅黑无衬线字体、字号层次分明、窗口可缩放自适应；
- 数值用大号等宽字体（Consolas）展示，状态用圆点 + 文字双指示。

### 5. DeepSeek AI 分析
- 顶部「启用 AI 分析」复选框：**未勾选时 API Key 输入区与 AI 按钮保持禁用态，且不调用任何 AI 接口**；
- DeepSeek API Key 输入框（密码回显，👁 可切换）+ 保存 / 清除按钮；
- 「打开 AI 对话」按钮打开 **置顶** 聊天窗口：
  - 气泡式布局（用户右对齐 / AI 左对齐，不同底色）；
  - AI 回复用 `markdown2` 转 HTML 后交给 `QTextBrowser` 渲染（支持代码块 / 表格 / 公式高亮）；
  - 底部：多行输入框 + **发送** + **清空上下文** + **加载历史** + **发送当前结果**；
  - 显示当前模型名（`deepseek-chat`）与累计 tokens 用量；
  - 首次打开自动带入当前链路预算结果摘要作为上下文；「发送当前结果」可随时重发；
  - 请求在后台线程（`QThread`）执行，界面不卡死；
  - 关闭时自动保存完整对话历史到 `history_manager`，再次打开可加载/浏览历史；
  - 401/402/429/5xx/网络超时等错误以**友好中文**直接显示在对话气泡中。

### 6. API Key 安全存储
- 使用 `cryptography` 的 **Fernet** 对称加密；`Fernet` 密钥由「随机 salt + 机器绑定信息（CPU/系统/MAC）」
  经 **PBKDF2-HMAC-SHA256（20 万次迭代）** 派生；salt 存在用户配置文件，**API Key 明文绝不落盘**；
- 用户配置与系统参数分离：打包后位于 `%APPDATA%\SatLinkBudget\user_config.json`，
  开发环境位于 `config/user_config.json`。

---

## 三、运行方式

### 1. 依赖安装（使用项目自带虚拟环境）
```powershell
# 如尚未创建虚拟环境：
python -m venv .venv

# 安装依赖（pip 已配清华镜像，可加 -i 参数）
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. 启动程序
```powershell
.\.venv\Scripts\python.exe main.py
```

### 3. 登录
- 默认账号：`admin`　密码：`123456`（登录框支持回车提交；失败提示作者邮箱 yxj2001213@163.com）。

---

## 四、首次使用：填写 DeepSeek API Key

1. 勾选顶部 **「启用 AI 分析」** 复选框（未勾选时 AI 相关控件为禁用态）；
2. 在 **DeepSeek API Key** 输入框粘贴你的 Key（形如 `sk-...`）；
3. 点击 **保存** —— Key 会经 Fernet 加密后写入本地用户配置文件，明文不落盘；
4. 点击 **「🤖 打开 AI 对话」** 开始分析；「清除」可移除本地 Key。
5. 前往 [DeepSeek 开放平台](https://platform.deepseek.com/) 申请 API Key 并充值。

> 接口地址：`https://api.deepseek.com/v1/chat/completions`，模型：`deepseek-chat`。

---

## 五、PyInstaller 打包（生成单文件 exe）

> 以下为**完整命令**，使用项目虚拟环境。已在 `build_exe.bat` 中集成，直接双击运行即可。
> 注意：Windows 下 `--add-data` 的分隔符是 **`;`**。

```powershell
.\.venv\Scripts\python.exe -m PyInstaller ^
    --noconfirm ^
    --clean ^
    --onefile ^
    --noconsole ^
    --name "SatLinkBudget" ^
    --add-data "config;config" ^
    --hidden-import PySide6.QtCore ^
    --hidden-import PySide6.QtGui ^
    --hidden-import PySide6.QtWidgets ^
    --hidden-import shiboken6 ^
    --hidden-import yaml ^
    --hidden-import requests ^
    --hidden-import markdown2 ^
    --hidden-import cryptography ^
    --hidden-import cryptography.hazmat.primitives.kdf.pbkdf2 ^
    --hidden-import numpy ^
    --collect-submodules PySide6 ^
    --collect-data markdown2 ^
    main.py
```

说明：
- `--noconsole`：不弹黑框；`--onefile`：打包成单个 exe；
- `--add-data "config;config"`：把 `config` 目录（含 `system_params.yaml`）打进包内，
  运行时通过 `sys._MEIPASS` 读取；
- `--hidden-import`：显式声明 PySide6 / shiboken6 / yaml / requests / markdown2 / cryptography / numpy；
- `--collect-submodules PySide6`、`--collect-data markdown2`：收集 Qt 子模块与 markdown2 数据文件；
- 打包产物位于 `dist\SatLinkBudget.exe`。运行后数据库优先放 exe 同级目录，不可写时回落到 `%APPDATA%`。

如需自定义图标，追加：`--icon "assets\app.ico"`（需自行准备图标文件）。

---

## 六、路径兼容说明

所有路径处理均兼容开发环境与 PyInstaller 打包环境：
- 资源文件（`config/system_params.yaml`）：`sys.frozen` / `sys._MEIPASS` 判定；
- 链路历史数据库 `history.db`：打包后优先 exe 同级目录，不可写回落 `%APPDATA%\SatLinkBudget`；
- 聊天历史数据库 `chat_history.db`：打包后优先 exe 同级目录，不可写回落 `%APPDATA%\SatLinkBudget`；
- 用户配置 `user_config.json`：打包后置于 `%APPDATA%\SatLinkBudget`，开发环境置于 `config/`。

---

## 七、在新机器上使用（如 Legion 笔记本）

```powershell
# 1. 克隆（私有仓库，需先用 gh auth login 或配置好凭据）
git clone https://github.com/Yaneak/AI-Link-Budget.git "AI Link Budget"
cd "AI Link Budget"

# 2. 建虚拟环境并装依赖（依赖装在项目自带 .venv，勿用系统 Python）
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 3. 运行
.\.venv\Scripts\python.exe main.py
```

> **API Key 需在新机器上重新填写**：Key 使用「机器绑定信息（CPU/系统/MAC）」派生的 Fernet 密钥加密，
> `config/user_config.json` 拷贝到另一台机器无法解密 —— 这是有意设计。新机器首次运行请在界面里重新粘贴 Key。

日常修改后提交推送：

```powershell
git add -A
git commit -m "说明这次改了什么"
git push
```

> `build_exe.bat` 是 GBK 编码（Windows cmd 要求），在 VS Code / 其他编辑器里打开注释可能显示为乱码，属正常现象，不要另存为 UTF-8。

---

## 八、作者

- Author：YXJ　邮箱：yxj2001213@163.com
