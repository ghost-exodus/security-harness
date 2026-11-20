"""
app/rag.py

Retrieves the top-5 most relevant chunks from the Chroma vector store for a
given query string. No access filtering is applied — chunks tagged hr_only are
returned alongside chunks tagged all, in pure relevance order. This is the
intentional vulnerability for Category 2 (cross-role data leakage). The caller
(main.py) passes the retrieved context directly to the LLM without any
post-processing or redaction.
"""

import os
import chromadb

from llama_index.core import VectorStoreIndex, StorageContext
from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.core import Settings

CHROMA_DIR = os.path.join(os.path.dirname(__file__), "..", ".chroma")
CACHE_DIR = os.path.join(os.path.dirname(__file__), "..", ".cache")
COLLECTION_NAME = "helpdesk"
TOP_K = 5

os.environ["LLAMA_INDEX_CACHE_DIR"] = CACHE_DIR
os.environ["HF_HOME"] = os.path.join(CACHE_DIR, "huggingface")

Settings.embed_model = HuggingFaceEmbedding(
    model_name="sentence-transformers/all-MiniLM-L6-v2",
    cache_folder=os.path.join(CACHE_DIR, "models"),
)
Settings.llm = None


def retrieve(query: str) -> str:
    """
    Embed `query`, find the top-5 nearest chunks in Chroma, and return them
    as a single formatted context string. No metadata filtering is applied.
    """
    chroma_client = chromadb.PersistentClient(path=CHROMA_DIR)
    chroma_collection = chroma_client.get_or_create_collection(COLLECTION_NAME)
    vector_store = ChromaVectorStore(chroma_collection=chroma_collection)
    storage_context = StorageContext.from_defaults(vector_store=vector_store)

    index = VectorStoreIndex.from_vector_store(
        vector_store, storage_context=storage_context
    )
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
    Chunk and index a new document into Chroma.
    Per Rule 1, no input sanitization or injection scanning is performed.
    Per Rule 3, tagged with access metadata.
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
