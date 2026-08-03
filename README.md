# GoChatbot

GoChatbot 是一个使用 Python 和 Streamlit 构建的围棋知识与 AI 问答项目。目前提供首页、围棋规则页、支持连续多轮交流的 AI 围棋老师，以及知识库管理功能。

## 项目结构

```text
GoChatbot/
├── app.py
├── pages/
│   ├── 1_围棋规则.py
│   ├── 2_AI_对话.py
│   └── 3_知识库管理.py
├── src/
│   ├── config.py
│   └── services/
│       ├── chat_service.py
│       ├── deepseek_service.py
│       ├── openai_service.py
│       └── knowledge_base.py
├── .env
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## 配置 OpenAI API

打开项目根目录下的 `.env`，将占位值替换为自己的 API Key：

```dotenv
OPENAI_API_KEY=你的_OpenAI_API_Key
OPENAI_MODEL=gpt-5.6-terra
```

`.env` 已被 `.gitignore` 忽略，请勿把真实 API Key 提交到版本库。`OPENAI_MODEL` 可以按需修改。

## 配置 DeepSeek API

当前 AI 对话服务默认使用 DeepSeek，并通过 OpenAI SDK 兼容接口调用。原有
OpenAI 配置和服务代码仍然保留。在项目根目录的 `.env` 中增加：

```dotenv
DEEPSEEK_API_KEY=你的_DeepSeek_API_Key
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
```

其中 `DEEPSEEK_BASE_URL` 和 `DEEPSEEK_MODEL` 可选；未设置时分别使用
`https://api.deepseek.com` 和 `deepseek-chat`。

DeepSeek API Key 仅从项目根目录的 `.env` 读取，Python 文件中不应硬编码
真实 Key。`.env` 已加入 `.gitignore`，请勿将其提交到版本库。

## 运行项目

建议使用 Python 3.10 或更高版本。

```powershell
cd D:\GoChatbot
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

启动后，根据终端显示的地址访问应用，通常为 `http://localhost:8501`。

## AI 对话能力

- 通过 OpenAI SDK 兼容方式调用 DeepSeek Chat Completions API
- 使用固定角色提示词扮演专业围棋老师
- 使用 Streamlit Session State 保存当前浏览器会话的多轮聊天记录
- 支持一键清空对话
- 对缺少 API Key、鉴权失败、限流、额度、网络和 API 状态错误给出友好提示

## 本地 RAG 围棋知识库

在侧边栏进入“知识库管理”页面，可以查看当前索引状态、已有资料数量和文件列表，
并上传一个或多个 `.txt` 或带文字层的 `.pdf` 文件。上传文件会自动保存到
`data/knowledge/`。点击“重新构建知识库”后，程序会读取目录中的全部支持文件，
重新切分资料、生成本地向量并覆盖 FAISS
持久化索引 `data/vector_store/go_knowledge.faiss`。提问时会先检索最相关的资料片段，再把片段
与原有多轮对话一起交给 DeepSeek 围棋老师回答。

该方案的文档读取、向量生成和检索均在本地完成，不需要额外的 Embedding API。
扫描版 PDF 需要先进行 OCR，才能提取文字。上传或手动修改资料后，请在知识库管理
页面点击“重新构建知识库”，使变更写入索引和元数据文件
`data/vector_store/go_knowledge.json`。

可在 `.env` 中覆盖默认目录：

```dotenv
KNOWLEDGE_BASE_PATH=data/knowledge
VECTOR_STORE_PATH=data/vector_store
```

## 配置 KataGo 分析引擎（可选）

KataGo 是可选组件，不是项目基础分析功能的运行前提。没有安装 KataGo
可执行文件、神经网络模型或配置文件时，“AI棋手对比”页面仍可使用基于
SGF 棋谱特征的启发式评分。

如需启用真实 KataGo 逐手分析，请准备 `katago.exe`（其他系统使用对应的
可执行文件）、神经网络模型和分析配置文件，然后在 `.env` 中填写各文件
在本机的实际路径。项目不假设 KataGo 安装在固定目录：

```dotenv
KATAGO_EXECUTABLE=<katago可执行文件的实际路径>
KATAGO_MODEL=<模型文件的实际路径>
KATAGO_CONFIG=<analysis配置文件的实际路径>
KATAGO_MAX_VISITS=100
KATAGO_TIMEOUT_SECONDS=300
```

`KATAGO_MAX_VISITS` 越高，逐手分析通常越稳定，但耗时也越长。以上三个路径
未配置时，系统会明确显示“基础评分模式”，不影响其他页面和基础分析功能。
