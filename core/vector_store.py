import chromadb
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain.retrievers import ContextualCompressionRetriever
from langchain.retrievers.document_compressors import LLMChainExtractor
from langchain_openai import ChatOpenAI


class VectorStore:
    def __init__(self, config):
        self.config = config

        # 初始化模型 (Initialize model)
        embed_path = r"BAAI/bge-large-zh-v1.5"
        self.embeddings = HuggingFaceEmbeddings(model_name=embed_path)

        # 初始化Chroma客户端 (Initialize Chroma client)
        self.chroma_client = chromadb.PersistentClient(
            path=config.CHROMA_PERSIST_DIR
        )

        # 父文档和子文档使用不同的集合 (Parent documents and child documents use different collections)
        self.parent_vectorstore = Chroma(
            client=self.chroma_client,
            collection_name="parent_documents",
            embedding_function=self.embeddings
        )

        self.child_vectorstore = Chroma(
            client=self.chroma_client,
            collection_name="child_documents",
            embedding_function=self.embeddings
        )

        # 初始化上下文压缩器
        self.llm = ChatOpenAI(
            api_key=config.OPENAI_API_KEY,
            base_url=config.OPENAI_BASE_URL,
            model="qwen-plus-2025-04-28",
            temperature=0
        )
        self.compressor = LLMChainExtractor.from_llm(self.llm)

    def add_documents(self, parent_docs, child_docs, document_id):
        """添加文档到向量存储"""
        # 为所有文档添加document_id元数据
        for doc in parent_docs + child_docs:
            doc.metadata['document_id'] = str(document_id)
        # 存储父文档和子文档
        parent_ids = self.parent_vectorstore.add_documents(parent_docs)
        child_ids = self.child_vectorstore.add_documents(child_docs)

        return parent_ids, child_ids

    def _apply_doc_id_to_collection(
        self, collection_name: str, vector_ids, doc_id: int
    ) -> None:
        """将 Chroma 中已存在条目的 document_id 元数据更新为真实数据库 ID。"""
        if not vector_ids:
            return
        doc_id_str = str(doc_id)
        id_list = [str(vid) for vid in vector_ids if vid is not None]
        if not id_list:
            return
        try:
            coll = self.chroma_client.get_collection(collection_name)
        except Exception as e:
            print(f"Chroma 集合 {collection_name} 不可用: {e}")
            return

        chunk_size = 128
        for i in range(0, len(id_list), chunk_size):
            batch = id_list[i : i + chunk_size]
            try:
                got = coll.get(ids=batch, include=["metadatas"])
            except Exception as e:
                print(f"Chroma get 失败 ({collection_name}): {e}")
                continue
            got_ids = got.get("ids") or []
            metas = got.get("metadatas") or []
            if not got_ids:
                continue
            new_metas = []
            for meta in metas:
                merged = dict(meta) if meta else {}
                merged["document_id"] = doc_id_str
                new_metas.append(merged)
            try:
                coll.update(ids=got_ids, metadatas=new_metas)
            except Exception as e:
                print(f"Chroma update 失败 ({collection_name}): {e}")

    def apply_document_id(self, parent_vector_ids, child_vector_ids, doc_id):
        """上传流程中先以临时 document_id 写入向量，落库后用真实 doc_id 回写 Chroma。"""
        self._apply_doc_id_to_collection(
            "parent_documents", parent_vector_ids, doc_id
        )
        self._apply_doc_id_to_collection(
            "child_documents", child_vector_ids, doc_id
        )

    def get_parent_documents_by_metadata(self, parent_ids):
        """根据parent_id列表获取父文档"""
        if not parent_ids:
            return []

        parent_docs = []
        for parent_id in parent_ids:
            try:
                # 使用相似度搜索并过滤parent_id
                results = self.parent_vectorstore.similarity_search(
                    "",
                    k=10,  # 获取更多结果进行过滤
                    filter={"parent_id": parent_id}
                )
                parent_docs.extend(results[:1])  # 每个parent_id只取一个结果
            except Exception as e:
                print(f"获取父文档时出错 (parent_id: {parent_id}): {e}")
                continue

        return parent_docs

    def create_retriever(self, use_compression=True):
        """创建检索器"""
        # 创建子文档检索器 (用于初始检索)
        child_retriever = self.child_vectorstore.as_retriever(
            search_kwargs={
                "k": self.config.TOP_K * 2,  # 获取更多子文档
            }
        )
        if use_compression:
            # 使用上下文压缩检索器
            compression_retriever = ContextualCompressionRetriever(
                base_compressor=self.compressor,
                base_retriever=child_retriever
            )
            return compression_retriever
        else:
            return child_retriever

    def get_parent_documents(self, child_docs):
        """根据子文档获取对应的父文档"""
        parent_ids = set()
        for doc in child_docs:
            if 'parent_id' in doc.metadata:
                parent_ids.add(doc.metadata['parent_id'])

        return self.get_parent_documents_by_metadata(list(parent_ids))

    def delete_document(self, document_id):
        """删除指定文档的所有向量"""
        filter_dict = {"document_id": str(document_id)}

        # 删除父文档和子文档
        try:
            self.parent_vectorstore.delete(filter=filter_dict)
            self.child_vectorstore.delete(filter=filter_dict)
        except Exception as e:
            print(f"删除向量时出错: {e}")
