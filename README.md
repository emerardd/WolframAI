# WolframAI

一个面向中文用户的可追溯计算问答工具：Wolfram Alpha 提供计算与知识结果，DeepSeek 负责翻译、解释和有依据的答案整合。每次查询都能查看原始结果与子问题记录。

适合数学计算、单位换算、科学量和具体事实查询。复杂问题的拆解不保证成功；AI 解释也可能误读结果，需要核对原始数字、单位和日期。

## 快速运行

支持 Python 3.11 / 3.12。推荐使用项目虚拟环境。Windows PowerShell：

```powershell
git clone https://github.com/emerardd/WolframAI.git
cd WolframAI
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py --demo
```

访问 <http://127.0.0.1:7860>。演示模式只支持页面中的固定示例（`2 + 2`、`derivative of x^2`、`mass of the sun`、`太阳的质量`），不调用外部 API；所有结果会标注为“固定演示数据”。它用于检查界面和记录展示，不能证明真实 API 可用，也不模拟复杂问题拆解。

Linux / macOS 可以用 `python3 -m venv .venv`、`.venv/bin/python` 替代上面的 Windows 命令。

## 使用真实 API

```powershell
Copy-Item .env.example .env
# 在 .env 中填写密钥
.\.venv\Scripts\python.exe main.py
```

| 配置 | 用途 / 默认值 |
| --- | --- |
| `WOLFRAM_ALPHA_APPID` | 真实查询必需：[申请 AppID](https://developer.wolframalpha.com/portal/myapps/) |
| `DEEPSEEK_API_KEY` | 中文翻译、AI 解释和问题拆解：[申请密钥](https://platform.deepseek.com/) |
| `DEEPSEEK_BASE_URL` | `https://api.deepseek.com/v1` |
| `DEEPSEEK_MODEL` | `deepseek-flash`，可按账户可用模型修改 |
| `API_TIMEOUT` | 每次 HTTP 请求的超时，默认 30 秒；不是整个查询的总时限 |
| `MAX_SUBQUESTIONS` | 拆解上限，默认 5，范围 1–5 |
| `SERVER_HOST` / `SERVER_PORT` | `127.0.0.1` / `7860` |
| `SHARE_GRADIO` | 默认 `false` |

系统环境变量优先于项目根目录的 `.env`。无密钥也能打开界面查看配置状态。只有 Wolfram AppID 时，可以使用英文或公式查询；中文问题需要 DeepSeek 翻译。

DeepSeek 默认模型名按照 [当前官方模型文档](https://api-docs.deepseek.com/quick_start/pricing/) 使用 `deepseek-flash`。翻译和解释请求显式关闭思考模式，参见 [思考模式接口](https://api-docs.deepseek.com/guides/thinking_mode/)。这些请求采用 DeepSeek 的 Chat Completions 协议，修改到其他服务地址前应确认其支持对应参数。

## 查询行为

**原始结果**：输入验证 → 必要时翻译 → Wolfram 查询 → 可选中文翻译。英文和纯公式不需要输入翻译。保留所有可用文本结果，主结果优先作为回答，其他结果仍保留在查询依据中。

**增强查询**：先查询 Wolfram；直接成功时解释结果，只有明确无结果时才拆解。子问题去重并限制在最多 5 个，依次查询。只有成功子问题进入整合，失败项作为提示和查询记录保留；部分成功会明确提示回答可能不完整。

**AI 直接回答**：默认关闭。用户明确勾选后，增强模式在拆解失败或所有子问题均无答案时才使用，标记为“未经 Wolfram 验证”。网络、鉴权、配额等直接请求失败不会被掩盖为 AI 答案。

关闭“中文输入与中文回答”后，模型收到英文输出要求；这仍取决于模型遵循指令。解释、翻译或整合失败时保留已有计算结果并提示。AI 生成的引用 `[1]`、`[2]` 对应查询依据中的成功结果编号，并非独立事实核验。

页面提供回答、结果来源、处理提示、原始结果和完整 JSON 记录。隐藏原始结果只影响展示，JSON 仍包含查询依据。应用不写入查询历史文件；真实模式会把问题发送给 Wolfram，启用翻译或增强时也会把相关问题和结果发送给 DeepSeek。

## 开发与验证

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
```

测试使用假服务和 HTTP MockTransport，无需真实密钥，覆盖请求格式、超时与错误、原始结果提取、输入验证、混合语言、拆解数量与格式、部分成功、AI 兜底权限、语言控制和界面回调。CI 在 Windows / Ubuntu、Python 3.11 / 3.12 上执行相同检查。

## 结构与边界

```text
main.py                  启动、日志、HTTP 客户端生命周期
config.py                显式加载环境变量与配置验证
services/
  engine.py              统一查询流程、来源、提示、记录
  wolfram.py             Full Results API 与结构化计算依据
  llm.py                 DeepSeek 请求与安全错误处理
  translation.py         必要时翻译
  decomposer.py          有界拆解、解释与依据整合
  validator.py           输入校验
  demo.py                独立固定演示数据
ui/interface.py          Gradio 展示、交互和队列
tests/                   无密钥离线回归测试
```

业务流程与 Gradio 分离；服务通过构造参数注入，导入模块不创建客户端、不加载密钥、不写日志文件。Wolfram 统一使用 [Full Results API](https://products.wolframalpha.com/api/documentation/) 的 JSON 文本结果，移除了 LangChain、OpenAI SDK 和 wolframalpha SDK。界面已按照 [Gradio 6 迁移指南](https://gradio.app/guides/gradio-6-migration-guide) 更新。

当前是本地应用，没有账户系统、历史数据库、图片结果或流式输出。默认仅监听本机，两个查询入口共享最多 2 个并发任务、20 个排队任务。每次 HTTP 请求独立超时，增强查询可能经历多次请求。不自动重试，以免隐藏配额问题和额外调用成本。

## 许可证

[Apache License 2.0](LICENSE)，与仓库已有 LICENSE 一致。
