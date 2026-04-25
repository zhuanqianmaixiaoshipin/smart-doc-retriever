import html
import time
import streamlit as st
from config.config import Config
from core.database import DatabaseManager
from core.document_processor import DocumentProcessor
from core.vector_store import VectorStore
from core.rag_system import RAGSystem

# 页面配置
st.set_page_config(
    page_title="智能文档检索助手",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# 自定义CSS样式（仅视觉：深色玻璃拟态 + 霓虹点缀，功能与结构不变）
st.markdown(
    """
<style>
    :root {
        --rag-bg0: #0b1020;
        --rag-bg1: #12182e;
        --rag-accent: #6366f1;
        --rag-accent2: #22d3ee;
        --rag-glass: rgba(255, 255, 255, 0.06);
        --rag-glass2: rgba(255, 255, 255, 0.1);
        --rag-text: #e2e8f0;
        --rag-muted: #94a3b8;
    }

    /* 整页锁在视口内，避免侧栏/主区把页面撑出屏幕 */
    html, body {
        height: 100%;
        margin: 0;
        overflow: hidden;
    }

    .stApp {
        background: linear-gradient(145deg, var(--rag-bg0) 0%, #151032 40%, var(--rag-bg1) 100%) !important;
        background-attachment: fixed !important;
        height: 100vh !important;
        max-height: 100dvh !important;
        overflow: hidden !important;
    }

    .stApp::before {
        content: "";
        position: fixed;
        inset: 0;
        background:
            radial-gradient(ellipse 80% 50% at 20% -10%, rgba(99, 102, 241, 0.35), transparent 55%),
            radial-gradient(ellipse 60% 40% at 90% 10%, rgba(34, 211, 238, 0.2), transparent 50%),
            radial-gradient(ellipse 50% 30% at 50% 100%, rgba(139, 92, 246, 0.15), transparent 45%);
        pointer-events: none;
        z-index: 0;
    }

    [data-testid="stAppViewContainer"] {
        position: relative;
        z-index: 1;
        height: 100vh !important;
        max-height: 100dvh !important;
        min-height: 0 !important;
        overflow: hidden !important;
        display: flex !important;
        flex-direction: row !important;
        align-items: stretch !important;
    }

    /* 主列占满剩余高度，仅中间内容区滚动，底部留给输入条 */
    [data-testid="stMain"] {
        flex: 1 1 auto !important;
        min-width: 0 !important;
        min-height: 0 !important;
        height: 100% !important;
        max-height: 100vh !important;
        max-height: 100dvh !important;
        overflow: hidden !important;
        display: flex !important;
        flex-direction: column !important;
    }

    [data-testid="stMain"] > div {
        flex: 1 1 auto !important;
        min-height: 0 !important;
        overflow: hidden !important;
        display: flex !important;
        flex-direction: column !important;
    }

    [data-testid="stAppViewContainer"] > .main .block-container {
        padding-top: 0.75rem;
        max-width: 960px;
        flex: 1 1 auto !important;
        min-height: 0 !important;
        overflow-y: auto !important;
        overflow-x: hidden !important;
        /* 为底部固定输入条留出空间，避免最后一条消息被挡住 */
        padding-bottom: 6.5rem !important;
    }

    /* 侧边栏：玻璃面板 + 自身滚动，不把整页顶高 */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, rgba(15, 23, 42, 0.92) 0%, rgba(15, 23, 42, 0.88) 100%) !important;
        border-right: 1px solid rgba(148, 163, 184, 0.15) !important;
        box-shadow: 4px 0 32px rgba(0, 0, 0, 0.25);
        max-height: 100vh !important;
        max-height: 100dvh !important;
        height: 100% !important;
        overflow-y: auto !important;
        overflow-x: hidden !important;
        align-self: stretch !important;
        z-index: 100050 !important;
    }

    section[data-testid="stSidebar"] .block-container {
        color: var(--rag-text);
    }

    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] [data-baseweb="typo"] {
        color: var(--rag-muted) !important;
    }

    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
        color: var(--rag-text);
    }

    section[data-testid="stSidebar"] [data-testid="stMetricValue"] {
        color: #f8fafc !important;
        font-weight: 700;
    }

    section[data-testid="stSidebar"] [data-testid="stMetricLabel"] {
        color: var(--rag-muted) !important;
    }

    section[data-testid="stSidebar"] .stAlert {
        background: rgba(99, 102, 241, 0.12) !important;
        border: 1px solid rgba(99, 102, 241, 0.35) !important;
        color: var(--rag-text) !important;
    }

    .sidebar-section-title {
        font-size: 1.05rem;
        font-weight: 700;
        letter-spacing: 0.02em;
        color: #f8fafc;
        margin: 0 0 0.25rem 0;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }

    .sidebar-section-emoji {
        font-size: 1.2rem;
        filter: drop-shadow(0 0 8px rgba(34, 211, 238, 0.5));
    }

    .sidebar-section-desc {
        font-size: 0.78rem;
        color: var(--rag-muted);
        margin: 0 0 1rem 0;
        line-height: 1.45;
    }

    .sidebar-divider {
        height: 1px;
        margin: 1rem 0;
        background: linear-gradient(90deg, transparent, rgba(99, 102, 241, 0.5), rgba(34, 211, 238, 0.4), transparent);
        border-radius: 1px;
    }

    /* 主区：上传与选择器 */
    [data-testid="stFileUploader"] section {
        background: var(--rag-glass) !important;
        border: 1px solid rgba(148, 163, 184, 0.2) !important;
        border-radius: 12px !important;
    }

    [data-testid="stChatInput"] textarea {
        border-radius: 14px !important;
        border: 1px solid rgba(99, 102, 241, 0.35) !important;
        background: rgba(15, 23, 42, 0.75) !important;
        color: #f1f5f9 !important;
        box-shadow: 0 0 0 1px rgba(0, 0, 0, 0.2), 0 8px 24px rgba(0, 0, 0, 0.2) !important;
    }

    [data-testid="stChatInput"] textarea:focus {
        border-color: rgba(34, 211, 238, 0.55) !important;
        box-shadow: 0 0 0 2px rgba(34, 211, 238, 0.15), 0 8px 28px rgba(99, 102, 241, 0.2) !important;
    }

    /* 底部聊天条：固定在视口底部，与侧栏/主区滚动无关 */
    [data-testid="stBottom"] {
        position: fixed !important;
        left: 0 !important;
        right: 0 !important;
        bottom: 0 !important;
        z-index: 100020 !important;
        padding: 0.45rem 0.75rem calc(0.55rem + env(safe-area-inset-bottom, 0px)) !important;
        background: linear-gradient(
            180deg,
            transparent 0%,
            rgba(11, 16, 32, 0.65) 30%,
            rgba(11, 16, 32, 0.98) 100%
        ) !important;
        backdrop-filter: blur(14px) !important;
        -webkit-backdrop-filter: blur(14px) !important;
        border-top: 1px solid rgba(99, 102, 241, 0.3) !important;
        box-sizing: border-box !important;
        max-width: 100vw !important;
        visibility: visible !important;
    }

    [data-testid="stBottom"] > div {
        max-width: min(960px, calc(100vw - 1.25rem)) !important;
        margin-left: auto !important;
        margin-right: auto !important;
    }

    /* 部分版本将 chat 放在 footer 内 */
    footer:has([data-testid="stChatInput"]) {
        position: fixed !important;
        left: 0 !important;
        right: 0 !important;
        bottom: 0 !important;
        z-index: 100020 !important;
        visibility: visible !important;
    }

    /* 顶部英雄区 */
    .chat-container {
        background: linear-gradient(135deg, rgba(255, 255, 255, 0.08) 0%, rgba(255, 255, 255, 0.03) 100%);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 16px;
        box-shadow:
            0 4px 24px rgba(0, 0, 0, 0.35),
            0 0 0 1px rgba(99, 102, 241, 0.12) inset,
            0 1px 0 rgba(255, 255, 255, 0.06) inset;
        margin: 12px auto 20px auto;
        max-width: 800px;
        display: flex;
        flex-direction: column;
        overflow: hidden;
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
    }

    .chat-header {
        position: relative;
        background: linear-gradient(120deg, #3730a3 0%, #4f46e5 35%, #0e7490 100%);
        color: white;
        padding: 22px 20px 24px 20px;
        text-align: center;
        border-radius: 15px 15px 0 0;
        overflow: hidden;
    }

    .chat-header::after {
        content: "";
        position: absolute;
        bottom: 0;
        left: 0;
        right: 0;
        height: 3px;
        background: linear-gradient(90deg, var(--rag-accent2), var(--rag-accent), #a78bfa);
        opacity: 0.95;
    }

    .chat-header-badge {
        display: inline-block;
        font-size: 0.7rem;
        font-weight: 600;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        padding: 4px 10px;
        margin-bottom: 10px;
        border-radius: 999px;
        background: rgba(0, 0, 0, 0.25);
        border: 1px solid rgba(255, 255, 255, 0.2);
        color: rgba(255, 255, 255, 0.95);
    }

    .chat-title {
        font-size: 1.55rem;
        font-weight: 700;
        margin: 0;
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 10px;
        text-shadow: 0 2px 20px rgba(0, 0, 0, 0.35);
        letter-spacing: -0.02em;
    }

    .chat-subtitle {
        font-size: 0.9rem;
        opacity: 0.92;
        margin-top: 8px;
        font-weight: 400;
        color: rgba(255, 255, 255, 0.88);
    }

    .chat-messages {
        flex: 1;
        overflow-y: auto;
        padding: 20px;
        background: rgba(15, 23, 42, 0.35);
    }

    .message {
        margin-bottom: 18px;
        display: flex;
        align-items: flex-start;
        gap: 12px;
        animation: msg-in 0.45s ease-out;
    }

    @keyframes msg-in {
        from { opacity: 0; transform: translateY(8px); }
        to { opacity: 1; transform: translateY(0); }
    }

    .message.user {
        flex-direction: row-reverse;
    }

    .message-avatar {
        width: 40px;
        height: 40px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 18px;
        flex-shrink: 0;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.35);
        border: 2px solid rgba(255, 255, 255, 0.15);
    }

    .user-avatar {
        background: linear-gradient(135deg, #6366f1 0%, #7c3aed 100%);
        color: white;
    }

    .assistant-avatar {
        background: linear-gradient(135deg, #06b6d4 0%, #3b82f6 100%);
        color: white;
    }

    .message-content {
        max-width: 72%;
        padding: 14px 18px;
        border-radius: 18px;
        font-size: 14px;
        line-height: 1.55;
        font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
    }

    .user-message {
        background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 55%, #6366f1 100%);
        color: #fff;
        border-bottom-right-radius: 6px;
        box-shadow: 0 8px 24px rgba(79, 70, 229, 0.35);
    }

    .assistant-message {
        background: rgba(30, 41, 59, 0.85);
        color: #e2e8f0;
        border: 1px solid rgba(148, 163, 184, 0.2);
        border-bottom-left-radius: 6px;
        box-shadow: 0 8px 28px rgba(0, 0, 0, 0.25);
        backdrop-filter: blur(8px);
    }

    .assistant-message strong {
        color: #f8fafc;
    }

    .streaming-cursor::after {
        content: "▎";
        animation: blink 0.85s infinite;
        color: var(--rag-accent2);
        margin-left: 2px;
    }

    @keyframes blink {
        0%, 50% { opacity: 1; }
        51%, 100% { opacity: 0; }
    }

    .doc-card {
        background: linear-gradient(145deg, rgba(30, 41, 59, 0.95) 0%, rgba(15, 23, 42, 0.98) 100%);
        border: 1px solid rgba(99, 102, 241, 0.25);
        border-radius: 12px;
        padding: 12px 14px;
        margin: 8px 0;
        color: #e2e8f0;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.2);
        transition: border-color 0.2s ease, box-shadow 0.2s ease, transform 0.2s ease;
    }

    .doc-card strong {
        color: #f8fafc;
        font-weight: 600;
    }

    .doc-card small {
        color: var(--rag-muted);
    }

    .doc-card:hover {
        border-color: rgba(34, 211, 238, 0.45);
        box-shadow: 0 6px 24px rgba(99, 102, 241, 0.2);
        transform: translateY(-1px);
    }

    .status-indicator {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        padding: 8px 16px;
        border-radius: 999px;
        font-size: 13px;
        font-weight: 600;
        letter-spacing: 0.02em;
        border: 1px solid transparent;
    }

    .status-rag {
        background: linear-gradient(90deg, rgba(99, 102, 241, 0.25), rgba(34, 211, 238, 0.15));
        color: #c7d2fe;
        border-color: rgba(129, 140, 248, 0.45);
        box-shadow: 0 0 24px rgba(99, 102, 241, 0.15);
        animation: pulse-glow 3s ease-in-out infinite;
    }

    .status-normal {
        background: rgba(148, 163, 184, 0.12);
        color: #cbd5e1;
        border-color: rgba(148, 163, 184, 0.25);
    }

    @keyframes pulse-glow {
        0%, 100% { box-shadow: 0 0 20px rgba(99, 102, 241, 0.12); }
        50% { box-shadow: 0 0 28px rgba(34, 211, 238, 0.18); }
    }

    .welcome-tip {
        border-left: 3px solid var(--rag-accent2);
        padding-left: 12px;
        margin-top: 8px;
        color: #cbd5e1;
        font-size: 0.92rem;
    }

    #MainMenu { visibility: hidden; }
    /* 勿隐藏整块 footer：st.chat_input 固定在底部 footer 内，隐藏后输入框会消失 */
    [data-testid="stHeader"] {
        display: none !important;
    }
    [data-testid="stChatInput"] {
        visibility: visible !important;
    }

    .stButton > button {
        background: linear-gradient(90deg, #4f46e5 0%, #6366f1 50%, #0891b2 100%) !important;
        color: white !important;
        border: none !important;
        border-radius: 10px !important;
        padding: 0.5rem 1rem !important;
        font-weight: 600 !important;
        transition: transform 0.18s ease, box-shadow 0.18s ease !important;
        box-shadow: 0 4px 16px rgba(79, 70, 229, 0.35) !important;
    }

    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 24px rgba(34, 211, 238, 0.25) !important;
    }

    [data-testid="stExpander"] details {
        background: rgba(15, 23, 42, 0.5) !important;
        border: 1px solid rgba(99, 102, 241, 0.25) !important;
        border-radius: 12px !important;
    }

    [data-testid="stExpander"] summary {
        font-weight: 600 !important;
        color: #a5b4fc !important;
    }

    @media (max-width: 768px) {
        .chat-container { margin: 8px; }
        .message-content { max-width: 88%; }
    }
</style>
""",
    unsafe_allow_html=True,
)


# 初始化组件
# @st.cache_resource 做热启动 多用户访问时不需要重复去执行代码(类似单例)
@st.cache_resource
def init_system():
    config = Config()
    #数据库处理对象
    db_manager = DatabaseManager(config)
    try:
        db_manager.init_schema()
    except Exception:
        pass
    #文档处理对象
    doc_processor = DocumentProcessor(config)
    #向量数据库存储对象
    vector_store = VectorStore(config)
    #RAG处理对象
    rag_system = RAGSystem(config, db_manager, vector_store)
    return config, db_manager, doc_processor, vector_store, rag_system


def upload_and_process_document(
    uploaded_file, doc_processor, vector_store, db_manager
) -> bool:
    with st.spinner(f"正在处理文档 {uploaded_file.name}..."):
        try:
            documents = doc_processor.load_document(uploaded_file)
            parent_docs, child_docs = doc_processor.create_parent_child_chunks(
                documents, uploaded_file.name
            )
            parent_vector_ids, child_vector_ids = vector_store.add_documents(
                parent_docs, child_docs, 0
            )
            content = "\n".join(doc.page_content for doc in documents)
            doc_id = db_manager.save_document_with_chunks(
                filename=uploaded_file.name,
                file_path="",
                content=content,
                parent_docs=parent_docs,
                child_docs=child_docs,
                parent_vector_ids=parent_vector_ids,
                child_vector_ids=child_vector_ids,
            )
            for doc in parent_docs + child_docs:
                doc.metadata["document_id"] = str(doc_id)
            vector_store.apply_document_id(
                parent_vector_ids, child_vector_ids, doc_id
            )
            st.success(f"✅ 文档 '{uploaded_file.name}' 上传成功！")
            return True
        except Exception as e:
            st.error(f"❌ 文档处理失败: {str(e)}")
            return False


def display_message(role, content, docs=None) -> None:
    """显示静态消息"""
    safe = html.escape(str(content))
    message_class = "message user" if role == "user" else "message"
    avatar_class = "user-avatar" if role == "user" else "assistant-avatar"
    content_class = "user-message" if role == "user" else "assistant-message"
    avatar_icon = "👤" if role == "user" else "🤖"

    st.markdown(
        f"""
    <div class="{message_class}">
        <div class="message-avatar {avatar_class}">
            {avatar_icon}
        </div>
        <div class="message-content {content_class}">
            {safe}
        </div>
    </div>
    """,
        unsafe_allow_html=True,
    )

    if docs and role == "assistant":
        with st.expander("📚 参考来源", expanded=False):
            for i, doc in enumerate(docs, 1):
                text = (doc.page_content or "")[:200] + (
                    "..." if len(doc.page_content or "") > 200 else ""
                )
                st.markdown(
                    f"""
                <div class="doc-card">
                    <strong>📄 片段 {i}</strong><br>
                    {html.escape(text)}
                </div>
                """,
                    unsafe_allow_html=True,
                )


def stream_response_generator(
    rag_system,
    message: str,
    selected_doc_ids: list,
    session_id: str,
    is_rag_mode: bool = True,
):
    """生成流式响应的生成器函数"""
    if is_rag_mode:
        response, retrieved_docs = rag_system.chat_with_documents(
            message, selected_doc_ids, session_id
        )
        words = response.split()
        current = ""
        if not words:
            yield response.strip(), retrieved_docs
            return
        for i, word in enumerate(words):
            current = (current + " " + word).strip() if current else word
            yield current, (
                retrieved_docs
                if i == len(words) - 1
                else None
            )
            time.sleep(0.05)
    else:
        response = rag_system.normal_chat(message, session_id)
        words = response.split()
        current = ""
        if not words:
            yield response.strip(), None
            return
        for i, word in enumerate(words):
            current = (current + " " + word).strip() if current else word
            yield current, None
            time.sleep(0.05)


def display_streaming_message(role, generator, docs_placeholder=None) -> tuple:
    """显示流式消息，返回 (最终文本, 参考文档列表)"""
    message_class = "message user" if role == "user" else "message"
    avatar_class = "user-avatar" if role == "user" else "assistant-avatar"
    content_class = "user-message" if role == "user" else "assistant-message"
    avatar_icon = "👤" if role == "user" else "🤖"

    message_placeholder = st.empty()
    final_content = ""
    retrieved_docs = None

    for content, docs in generator:
        final_content = content
        if docs is not None:
            retrieved_docs = docs
        display_content = (
            content.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )
        display_content = display_content + " <span class='streaming-cursor'></span>"
        message_placeholder.markdown(
            f"""
        <div class="{message_class}">
            <div class="message-avatar {avatar_class}">
                {avatar_icon}
            </div>
            <div class="message-content {content_class}">
                {display_content}
            </div>
        </div>
        """,
            unsafe_allow_html=True,
        )

    safe_final = (
        str(final_content)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
    message_placeholder.markdown(
        f"""
<div class="{message_class}">
    <div class="message-avatar {avatar_class}">
        {avatar_icon}
    </div>
    <div class="message-content {content_class}">
        {safe_final}
    </div>
</div>
""",
        unsafe_allow_html=True,
    )

    if retrieved_docs and role == "assistant" and docs_placeholder is not None:
        with docs_placeholder:
            with st.expander("📚 参考来源", expanded=False):
                for i, doc in enumerate(retrieved_docs, 1):
                    text = (doc.page_content or "")[:200] + (
                        "..." if len(doc.page_content or "") > 200 else ""
                    )
                    st.markdown(
                        f"""
                        <div class="doc-card">
                            <strong>📄 片段 {i}</strong><br>
                            {html.escape(text)}
                        </div>
                    """,
                        unsafe_allow_html=True,
                    )

    return final_content, retrieved_docs


def main() -> None:
    # 初始化系统
    _config, db_manager, doc_processor, vector_store, rag_system = init_system()

    selected_doc_ids: list = []

    # 侧边栏
    with st.sidebar:
        st.markdown(
            '<p class="sidebar-section-title"><span class="sidebar-section-emoji">📁</span> 文档管理</p>'
            '<p class="sidebar-section-desc">选择文件后，点击下方「处理」将文档写入知识库。</p>',
            unsafe_allow_html=True,
        )

        uploaded_files = st.file_uploader(
            "上传知识库文档",
            type=["pdf", "docx", "txt"],
            accept_multiple_files=True,
            help="支持 PDF、Word 和txt文件",
        )

        if uploaded_files:
            for i, uploaded_file in enumerate(uploaded_files):
                if st.button(
                    f"🚢 处理 {uploaded_file.name}",
                    key=f"process_{uploaded_file.name}_{i}",
                ):
                    if upload_and_process_document(
                        uploaded_file, doc_processor, vector_store, db_manager
                    ):
                        st.rerun()

        st.markdown(
            '<div class="sidebar-divider" aria-hidden="true"></div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            '<p class="sidebar-section-title"><span class="sidebar-section-emoji">📚</span> 知识库</p>'
            '<p class="sidebar-section-desc">勾选要作为依据的文档；不勾选时对话为普通模式。</p>',
            unsafe_allow_html=True,
        )
        documents = db_manager.get_all_documents()

        if documents:
            doc_options = {f"{d.filename}": d.id for d in documents}
            selected_docs = st.multiselect(
                "选择知识源",
                options=list(doc_options.keys()),
                help="选择后将基于文档内容回答问题",
            )
            selected_doc_ids = [doc_options[name] for name in selected_docs]

            for d in documents:
                ca = d.created_at
                ts = (
                    ca.strftime("%Y-%m-%d %H:%M")
                    if hasattr(ca, "strftime")
                    else str(ca)
                )
                st.markdown(
                    f"""
            <div class="doc-card">
                <strong>📄 {html.escape(d.filename)}</strong><br>
                <small>📅 {ts}</small><br>
                <small>📊 {d.chunk_count} 个文档块</small>
            </div>
            """,
                    unsafe_allow_html=True,
                )
        else:
            st.info("暂无文档，请先上传")
            selected_doc_ids = []

        total_docs = len(documents) if documents else 0
        st.metric("📊 文档数", total_docs)

        if st.button("🗑️ 清空对话"):
            st.session_state.messages = []
            st.session_state.session_id = None
            st.rerun()

    # 主聊天界面
    st.markdown(
        """
<div class="chat-container">
    <div class="chat-header">
        <div class="chat-header-badge">Knowledge · Chat</div>
        <div class="chat-title">🤖 智能文档检索助手</div>
        <div class="chat-subtitle">上传文档 → 勾选知识源 → 在下方输入问题，即可获得基于资料的回复</div>
    </div>
</div>
        """,
        unsafe_allow_html=True,
    )

    # 状态显示
    col1, _col2 = st.columns([2, 1])
    with col1:
        if selected_doc_ids:
            st.markdown(
                f"""
        <div class="status-indicator status-rag">
            🔍 知识库模式 ({len(selected_doc_ids)} 个文档)
        </div>
        """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                """
        <div class="status-indicator status-normal">
            ⚪ 普通对话模式
        </div>
        """,
                unsafe_allow_html=True,
            )

    # 初始化会话状态
    if (
        "session_id" not in st.session_state
        or st.session_state.session_id is None
    ):
        st.session_state.session_id = rag_system.generate_session_id()
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # 聊天消息显示区域
    chat_container = st.container()

    with chat_container:
        if not st.session_state.messages:
            # 欢迎消息
            st.markdown(
                """
<div class="message">
    <div class="message-avatar assistant-avatar">🤖</div>
    <div class="message-content assistant-message">
        👋 你好！我是你的 <strong>智能文档助手</strong>。<br><br>
        <div class="welcome-tip">
            <strong>三步上手</strong><br>
            ① 左侧上传 PDF / Word / 文本 → 点「处理」<br>
            ② 在「知识库」里勾选要参考的文档（可选）<br>
            ③ 在底部输入框提问；未勾选文档时为日常对话<br><br>
            <strong>我能做什么</strong><br>
            • 📚 按选中知识库回答专业问题<br>
            • 💬 未选文档时自由闲聊<br>
            • 🔍 回答可展开「参考来源」查看依据片段
        </div>
        <br><span style="color:#94a3b8;font-size:0.9em;">随时可在左侧清空对话以开始新话题。</span>
    </div>
</div>
""",
                unsafe_allow_html=True,
            )
        else:
            # 显示历史消息
            for message in st.session_state.messages:
                display_message(
                    message["role"],
                    message["content"],
                    message.get("docs"),
                )

    # 用户输入
    if prompt := st.chat_input("🗨️ 输入你的问题..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        display_message("user", prompt)
        docs_placeholder = st.empty()

        # 生成助手回复 (流式)
        with st.spinner("🧐 思考中..."):
            if selected_doc_ids:
                # RAG模式流式输出
                generator = stream_response_generator(
                    rag_system,
                    prompt,
                    selected_doc_ids,
                    st.session_state.session_id,
                    is_rag_mode=True,
                )

                final_content, retrieved_docs = display_streaming_message(
                    "assistant", generator, docs_placeholder
                )

                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": final_content,
                        "docs": retrieved_docs,
                    }
                )
            else:
                # 普通对话模式流式输出
                generator = stream_response_generator(
                    rag_system,
                    prompt,
                    [],
                    st.session_state.session_id,
                    is_rag_mode=False,
                )

                final_content, _ = display_streaming_message("assistant", generator)

                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": final_content,
                    }
                )


if __name__ == "__main__":
    main()