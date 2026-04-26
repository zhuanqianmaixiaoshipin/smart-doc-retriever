from langchain_openai import ChatOpenAI
from langchain.memory import ConversationBufferWindowMemory
from langchain.prompts import PromptTemplate
import uuid


class RAGSystem:
    def __init__(self, config, db_manager, vector_store):
        self.config = config
        self.db_manager = db_manager
        self.vector_store = vector_store

        # 初始化LLM (Initialize LLM)
        self.llm = ChatOpenAI(
            api_key=config.OPENAI_API_KEY,
            base_url=config.OPENAI_BASE_URL,
            model="qwen3.5-plus",
            temperature=0.7,
            streaming=True,
        )

        # 对话记忆 (Dialogue memory)
        self.memory = ConversationBufferWindowMemory(
            memory_key="chat_history",
            return_messages=True,
            k=5  # 保留最近5轮对话 (Keep the last 5 rounds of conversation)
        )

        # RAG提示模板
        self.rag_prompt = PromptTemplate(
            template="""你是一个智能助手。请基于以下上下文信息回答用户的问题。如果上下文中没有相关信息，请诚实地说明。
            
                上下文信息：
                {context}

                历史对话：
                {chat_history}

                用户问题：{question}

                请提供准确、有帮助的回答：""",
            input_variables=["context", "chat_history", "question"]
        )

        # 不启用知识库时的普通对话
        self.normal_prompt = PromptTemplate(
            template="""你是一个友好、专业的智能助手。请根据历史对话与当前问题作答。

                历史对话：
                {chat_history}

                用户问题：{question}

                请提供准确、有帮助的回答：""",
            input_variables=["chat_history", "question"],
        )

    def generate_session_id(self):
        """生成会话ID"""
        return str(uuid.uuid4())

    def _format_recent_history(self, session_id: str) -> str:
        chat_history = self.db_manager.get_chat_history(session_id)
        return "\n".join(
            [
                f"用户: {chat.user_message}\n助手: {chat.assistant_message}"
                for chat in chat_history[-3:]
            ]
        )

    def normal_chat(self, question: str, session_id: str) -> str:
        """不检索知识库时的普通对话（与 chat_with_documents 一样持久化到 DB）。"""
        try:
            history_text = self._format_recent_history(session_id)
            full_prompt = self.normal_prompt.format(
                chat_history=history_text, question=question
            )
            response = self.llm.invoke(full_prompt)
            answer = response.content
            self.db_manager.save_chat_history(
                session_id=session_id,
                user_message=question,
                assistant_message=answer,
                document_ids=None,
            )
            return answer
        except Exception as e:
            err = f"普通对话出错：{str(e)}"
            print(err)
            return err

    def chat_with_documents(self, question, document_ids, session_id):
        """基于文档的RAG对话"""
        try:
            # 创建检索器
            retriever = self.vector_store.create_retriever(
                use_compression=True
            )
            # 检索相关文档
            retrieved_docs = retriever.invoke(question)
            # 获取父文档以提供更完整的上下文
            parent_docs = self.vector_store.get_parent_documents(retrieved_docs)
            all_docs = retrieved_docs + parent_docs
            context_docs = all_docs[: self.config.TOP_K]

            # 构建上下文
            context = "\n\n".join([doc.page_content for doc in context_docs])
            print("最终检索的上下文：", context)

            history_text = self._format_recent_history(session_id)

            # 构建完整提示
            full_prompt = self.rag_prompt.format(
                context=context,
                chat_history=history_text,
                question=question
            )

            # 生成回答
            response = self.llm.invoke(full_prompt)
            answer = response.content

            # 保存对话历史
            self.db_manager.save_chat_history(
                session_id=session_id,
                user_message=question,
                assistant_message=answer,
                document_ids=",".join(map(str, document_ids))
            )

            return answer, context_docs

        except Exception as e:
            error_msg = f"普通对话出错：{str(e)}"
            print(error_msg)
            return error_msg, []
