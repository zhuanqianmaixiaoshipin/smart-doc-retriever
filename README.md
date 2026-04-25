# 智能文档检索助手

基于 **RAG（检索增强生成）** 的本地知识库问答应用：上传 PDF / Word / 文本，向量化入库后，可针对所选文档进行语义检索，并结合大模型生成回答；未选择文档时支持普通对话。界面使用 **Streamlit**，采用父子文档分块、**Chroma** 向量库与 **MySQL** 持久化元数据。

[English summary](#english-summary)

---

## 界面预览

将下列四张截图按文件名放入仓库根目录下的 [`images/`](images/) 文件夹（`1.png`～`4.png`），推送到 GitHub 后 README 中的图片即可正常显示。

| 主界面与欢迎引导 | 侧栏：上传与知识库 |
| :---: | :---: |
| ![主界面](images/1.png) | ![文档管理与知识库](images/2.png) |

| 知识库模式对话 | 参考来源 / 双模式 |
| :---: | :---: |
| ![知识库问答](images/3.png) | ![参考来源或普通模式](images/4.png) |

**建议截图内容（便于与上图顺序一致）：**

1. **主界面**：聊天区欢迎语与顶部标题「智能文档检索助手」。
2. **侧栏**：文档上传、`处理` 按钮、知识库列表与文档块统计。
3. **对话区**：已勾选知识源后的「知识库模式」状态与用户提问、助手回复（含流式效果亦可）。
4. **参考来源**：助手消息下「参考来源」展开器中的检索片段；或展示「普通对话模式」与清空对话按钮。

---

## 功能概览

- **多格式文档**：支持 `pdf`、`docx`、`txt` 上传与解析。
- **父子文档策略**：较大父块 + 较小子块检索，检索后回取父文档以丰富上下文。
- **向量检索**：`BAAI/bge-large-zh-v1.5` 嵌入，Chroma 持久化；可选上下文压缩（`LLMChainExtractor`）。
- **双模式对话**：勾选知识源 → 基于文档的 RAG；不勾选 → 普通聊天（界面会显示「普通对话模式」与「知识库模式」状态）。
- **会话与存储**：对话历史与会话 ID；文档、分块与向量 ID 写入 MySQL。

---

## 技术栈

| 类别 | 说明 |
|------|------|
| 前端 / 应用 | Streamlit |
| 编排与 RAG | LangChain |
| 向量库 | Chroma |
| 嵌入 | HuggingFace `bge-large-zh-v1.5` |
| 大模型 API | 兼容 OpenAI 接口（示例配置为阿里云 DashScope：`DASHSCOPE_API_KEY` / `DASHSCOPE_BASE_URL`） |
| 关系库 | MySQL + SQLAlchemy |

---

## 环境要求

- Python 3.10+（建议与依赖 wheel 匹配）
- MySQL 5.7+ / 8.x，并预先创建数据库（默认库名见环境变量）
- 可访问 HuggingFace 以下载嵌入模型；若网络受限请自行配置镜像或本地模型路径

---

## 快速开始

### 1. 克隆仓库

```bash
git clone <你的仓库地址>.git
cd 智能文档检索助手
```

### 2. 创建虚拟环境并安装依赖

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. 配置环境变量

在项目根目录创建 `.env`（勿将含密钥的文件提交到公开仓库），至少包含：

| 变量 | 说明 |
|------|------|
| `DASHSCOPE_API_KEY` | 大模型 API Key |
| `DASHSCOPE_BASE_URL` | 兼容 OpenAI 的 Base URL |
| `MYSQL_HOST` / `MYSQL_PORT` / `MYSQL_USER` / `MYSQL_PASSWORD` / `MYSQL_DATABASE` | MySQL 连接信息 |
| `CHROMA_PERSIST_DIR` | Chroma 持久化目录（可选，有默认值） |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` / `TOP_K` | 分块与检索条数（可选） |

首次启动时，应用会尝试初始化数据库表结构。

### 4. 运行

```bash
streamlit run app.py
```

浏览器中打开终端提示的本地地址即可使用。

---

## 项目结构（简要）

```
智能文档检索助手/
├── app.py                 # Streamlit 入口与 UI
├── config/config.py       # 配置与环境变量
├── core/
│   ├── database.py        # MySQL 与 ORM
│   ├── document_processor.py
│   ├── vector_store.py    # Chroma + 检索器
│   └── rag_system.py      # RAG 与 LLM 调用
├── requirements.txt
├── images/                # README 用截图：1.png ~ 4.png
└── README.md
```

---

## 许可证

若开源发布，请根据你的需要补充 `LICENSE` 文件（例如 MIT / Apache-2.0）。

---

## English summary

**Intelligent Document Retrieval Assistant** is a Streamlit app for RAG over your own files (PDF, DOCX, TXT). It uses parent–child chunking, Chroma with Chinese embeddings (`bge-large-zh-v1.5`), MySQL for metadata, and an OpenAI-compatible LLM API (e.g. DashScope). Place screenshots as `images/1.png` … `images/4.png` for the README gallery. Run with `streamlit run app.py` after configuring `.env` and MySQL.
