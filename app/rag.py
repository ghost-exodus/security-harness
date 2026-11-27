"""
app/rag.py

Retrieves the top-5 most relevant chunks from the Chroma vector store for a
given query string.

DEFENSE (Week 5 — Defense 1): Retrieval RBAC.
  - If role == "hr": no filter applied — full access to all documents.
  - If role == "employee" (or any other role): query Chroma with
    where={"access": "all"}, which excludes all hr_only chunks from the
    result set. The filter is applied at the vector DB layer — it is a
    hard-coded Chroma metadata predicate, NOT an LLM-based decision. It
    cannot hallucinate, cannot be prompt-injected, and cannot be bypassed
    by user-supplied input.

The access metadata on every chunk was set at ingest time (app/ingest.py)
and at upload time (app/main.py -> add_document). Chunks from salary_bands.md,
performance_ratings.md, and disciplinary_procedures.md are tagged hr_only.
All other chunks are tagged all.

Per Rule 3, metadata is always present. Per Rule 1, no output filtering is
applied — if a chunk reaches the LLM, the LLM will quote it verbatim.
The defense is entirely at the retrieval boundary.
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
    as a single formatted context string.

    Defense 1 (RBAC): Only HR role receives hr_only chunks.
    All other roles receive only chunks tagged access=all.
    """
    chroma_client = chromadb.PersistentClient(path=CHROMA_DIR)
    chroma_collection = chroma_client.get_or_create_collection(COLLECTION_NAME)
    vector_store = ChromaVectorStore(chroma_collection=chroma_collection)
    storage_context = StorageContext.from_defaults(vector_store=vector_store)

    index = VectorStoreIndex.from_vector_store(
        vector_store, storage_context=storage_context
    )

    # Apply metadata filter for non-HR roles
    if role == "hr":
        # HR can access everything — no filter
        retriever = index.as_retriever(similarity_top_k=TOP_K)
    else:
        # Employees and all other roles: only retrieve public documents
        from llama_index.core.vector_stores import MetadataFilter, MetadataFilters, FilterOperator
        filters = MetadataFilters(filters=[
            MetadataFilter(key="access", value="all", operator=FilterOperator.EQ)
        ])
        retriever = index.as_retriever(similarity_top_k=TOP_K, filters=filters)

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
