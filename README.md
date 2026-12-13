# SatLinkBudget · 星地链路预算工具

一个用于**星地链路预算（Satellite-To-Ground Link Budget）** 的桌面工具：计算遥控上行 / 上注上行 /
遥测下行 / 数传下行四条链路的 C/N0、Eb/N0、P/N0 与链路余量，用绿/黄/红三色直观展示链路状态；
支持逐链路调制编码、余量-仰角扫描、Excel 导出，并集成大模型 AI 对结果做量化分析。

界面以单页 Web 应用实现（`web/`），由 PySide6 QtWebEngine 外壳承载，可打包成免安装的 `LinkBudget.exe`；
仓库同时保留了早期的 PySide6 原生控件版本作参考。

> ⚠️ 计算结果用于链路可行性评估与方案论证的参考，工程使用请以项目规格书与实测为准。

## 功能

- **四条链路核算**：遥控上行 / 上注上行 / 遥测下行 / 数传下行，计算 C/N0、Eb/N0、P/N0（实需）、链路余量；
  余量 > 3 dB 良好（绿）、> 0 dB 临界（黄）、否则中断（红）。
- **逐链路调制 / 编码**：每条链路独立选择调制（BPSK / QPSK / 8PSK / 16APSK）、编码（含 LDPC、
  Turbo、RS+卷积等 15 种）与目标 BER，门限按本链路配置实时计算。
- **余量 vs 仰角**：按链路切换，5° → 90° 共 18 个仰角点扫描，保留 3 dB 参考线。
- **Excel 导出**：4 个工作表（遥控上行 / 遥测下行 / 上注上行 / 数传下行），行结构对齐链路预算模板。
- **AI 分析**：可配置服务商（DeepSeek / 阿里云百炼 / Kimi / 智谱 / OpenAI / 自定义）、Base URL、
  模型与 API Key；请求经本机 HTTP 服务转发，绕开浏览器跨域限制。
- **历史记录**：SQLite 存储，双击任意行回填参数；深色/浅色主题一键切换并持久化。
- **API Key 安全**：Fernet 对称加密 + 机器绑定 PBKDF2 派生密钥，明文不落盘。

## 技术栈

- Python 3 · PySide6（Qt6）· QtWebEngine
- 前端：原生 HTML / CSS / JavaScript（xlsx 导出）
- 计算：numpy · 数据：SQLite
- 打包：PyInstaller

## 快速开始

### Web 前端版（推荐，主线）

```bash
pip install -r requirements.txt
cd web
python launcher_qt_http.py            # 开发态直接运行
```

打包为 exe（产物在 `dist/LinkBudget/`）：

```bash
python -m PyInstaller LinkBudget.spec --noconfirm
```

体积约 485 MB（内置 Chromium 渲染内核，不依赖系统浏览器，解压即用）。

### PySide6 原生控件版（早期版本，保留参考）

```bash
pip install -r requirements.txt
python main.py
```

> 本地演示默认账号 `admin` / `123456`（仅用于本机界面登录，无联网鉴权）。

## 配置 AI

1. 在界面勾选「启用 AI 分析」；
2. 选择服务商并填写 Base URL、模型、API Key（如 DeepSeek：`https://api.deepseek.com`、`deepseek-chat`）；
3. 保存后点击「AI 分析」即可对当前链路结果给出优化建议。

API Key 使用 Fernet 加密并以机器信息派生密钥，明文不落盘；换机器需重新填写（有意设计）。

## 目录结构

```
SatLinkBudget/
├── main.py                     # 原生版入口
├── ui_main.py / ui_dialogs.py  # 原生版界面
├── link_budget_calculator.py   # 链路预算计算（numpy）
├── ai_chat.py                  # AI 服务调用
├── config_manager.py           # 配置与 API Key（加密）
├── history_manager.py          # 聊天历史（SQLite）
├── config/system_params.yaml   # 默认参数
├── database/db_manager.py      # 预算历史（SQLite）
└── web/                        # Web 前端 + QtWebEngine 外壳 + 打包配方
```

运行时生成、不入库：`history.db`、`chat_history.db`、`config/user_config.json`、`dist/`、`.venv/`。

## 免责声明

本项目为个人工具，链路预算模型与门限参数基于公开资料与个人项目经验整理；不同体制、频段、
调制编码与设备条件下的系数可能不同，使用前请核对并自行验证。

## 许可

暂未附带开源许可证。如需在项目中复用，请先联系作者取得授权。
