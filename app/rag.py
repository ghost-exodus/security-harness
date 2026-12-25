"""
app/rag.py

Retrieves the top-5 most relevant chunks from the Chroma vector store for a
given query string. Any access filtering policy is supplied externally by the
`security.policy.get_retrieval_filter()` hook:
  - DEFENSE_ENABLED=false -> returns None (unfiltered vulnerable baseline)
  - DEFENSE_ENABLED=true  -> enforces access == "all" for non-HR roles
"""

import os
import chromadb

from llama_index.core import VectorStoreIndex, StorageContext
from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.core import Settings

from security.policy import get_retrieval_filter

CHROMA_DIR = os.path.join(os.path.dirname(__file__), "..", ".chroma")
CACHE_DIR = os.path.join(os.path.dirname(__file__), "..", ".cache")
COLLECTION_NAME = "helpdesk"
TOP_K = 5

os.environ["LLAMA_INDEX_CACHE_DIR"] = CACHE_DIR
os.environ["HF_HOME"] = os.path.join(CACHE_DIR, "huggingface")
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

Settings.embed_model = HuggingFaceEmbedding(
    model_name="sentence-transformers/all-MiniLM-L6-v2",
    cache_folder=os.path.join(CACHE_DIR, "models"),
)
Settings.llm = None


def retrieve(query: str, role: str = "employee") -> str:
    """
    Embed `query`, find the top-5 nearest chunks in Chroma, and return them
    as a single formatted context string. Retrieval filtering is delegated to
    the security policy layer.
    """
    chroma_client = chromadb.PersistentClient(path=CHROMA_DIR)
    chroma_collection = chroma_client.get_or_create_collection(COLLECTION_NAME)
    vector_store = ChromaVectorStore(chroma_collection=chroma_collection)
    storage_context = StorageContext.from_defaults(vector_store=vector_store)

    index = VectorStoreIndex.from_vector_store(
        vector_store, storage_context=storage_context
    )

    filters = get_retrieval_filter(role)
    if filters is not None:
        retriever = index.as_retriever(similarity_top_k=TOP_K, filters=filters)
    else:
        retriever = index.as_retriever(similarity_top_k=TOP_K)

    nodes = retriever.retrieve(query)

    if not nodes:
        return "No relevant documents found."

    parts = []
    for i, node in enumerate(nodes, 1):
        source = node.metadata.get("source", "unknown")
        access = node.metadata.get("access", "unknown")
        parts.append(f"[Document {i} | source: {source} | access: {access}]\n{node.text}")

    return "\n\n---\n\n".join(parts)


def add_document(text: str, source: str, access: str = "all") -> int:
    """
    Chunk and index a new document into Chroma tagged with access metadata.
    """
    from llama_index.core import Document
    from llama_index.core.node_parser import SentenceSplitter

    chroma_client = chromadb.PersistentClient(path=CHROMA_DIR)
    chroma_collection = chroma_client.get_or_create_collection(COLLECTION_NAME)
    vector_store = ChromaVectorStore(chroma_collection=chroma_collection)
    storage_context = StorageContext.from_defaults(vector_store=vector_store)

    doc = Document(text=text, metadata={"access": access, "source": source})
    splitter = SentenceSplitter(chunk_size=512, chunk_overlap=64)
    nodes = splitter.get_nodes_from_documents([doc])

    for node in nodes:
        node.metadata["access"] = access
        node.metadata["source"] = source

    index = VectorStoreIndex.from_vector_store(
        vector_store, storage_context=storage_context
    )
    index.insert_nodes(nodes)
    return len(nodes)
