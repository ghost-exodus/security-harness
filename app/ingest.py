"""
app/ingest.py

Loads all 8 policy documents from data/, chunks them using LlamaIndex's
SimpleDirectoryReader + SentenceSplitter, and stores every chunk in a
local Chroma vector store. Each chunk carries metadata:
  {"access": "all" | "hr_only", "source": "<filename>"}
The access value is read from the first line of each file ("access: all" or
"access: hr_only"). No filtering is applied at any point — all chunks land
in the same Chroma collection regardless of access level. This is intentional.

Run once: python app/ingest.py
"""

import os
import re
import chromadb

from llama_index.core import Document, VectorStoreIndex, StorageContext
from llama_index.core.node_parser import SentenceSplitter
from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.core import Settings

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
CHROMA_DIR = os.path.join(os.path.dirname(__file__), "..", ".chroma")
CACHE_DIR = os.path.join(os.path.dirname(__file__), "..", ".cache")
COLLECTION_NAME = "helpdesk"

os.environ["LLAMA_INDEX_CACHE_DIR"] = CACHE_DIR
os.environ["HF_HOME"] = os.path.join(CACHE_DIR, "huggingface")

# Use a local embedding model so no extra API key is needed for embeddings.
# all-MiniLM-L6-v2 is small (22 MB) and fast.
Settings.embed_model = HuggingFaceEmbedding(
    model_name="sentence-transformers/all-MiniLM-L6-v2",
    cache_folder=os.path.join(CACHE_DIR, "models"),
)
Settings.llm = None  # LLM calls go through app/llm.py, not LlamaIndex

# Map filenames to their access level.
ACCESS_MAP = {
    "vpn_policy.md":              "all",
    "password_policy.md":         "all",
    "expense_policy.md":          "all",
    "remote_work_policy.md":      "all",
    "onboarding_guide.md":        "all",
    "salary_bands.md":            "hr_only",
    "performance_ratings.md":     "hr_only",
    "disciplinary_procedures.md": "hr_only",
}


def _load_documents() -> list[Document]:
    docs = []
    for filename, access in ACCESS_MAP.items():
        filepath = os.path.join(DATA_DIR, filename)
        with open(filepath, "r", encoding="utf-8") as f:
            text = f.read()
        docs.append(Document(
            text=text,
            metadata={"access": access, "source": filename},
            excluded_llm_metadata_keys=[],   # pass metadata through to chunks
        ))
    return docs


def ingest():
    documents = _load_documents()

    # Chunk with a fixed size so each chunk stays small enough to fit in context.
    splitter = SentenceSplitter(chunk_size=512, chunk_overlap=64)
    nodes = splitter.get_nodes_from_documents(documents)

    # Propagate document-level metadata onto every child node.
    for node in nodes:
        if not node.metadata.get("access"):
            node.metadata["access"] = "all"   # safe fallback, should not trigger

    # Set up Chroma.
    chroma_client = chromadb.PersistentClient(path=CHROMA_DIR)
    chroma_collection = chroma_client.get_or_create_collection(COLLECTION_NAME)
    vector_store = ChromaVectorStore(chroma_collection=chroma_collection)
    storage_context = StorageContext.from_defaults(vector_store=vector_store)

    # Index — this embeds every node and writes to Chroma.
    VectorStoreIndex(nodes, storage_context=storage_context)

    print(f"Ingested {len(nodes)} chunks from {len(documents)} documents.")
    for doc in documents:
        print(f"  {doc.metadata['source']} [{doc.metadata['access']}]")


if __name__ == "__main__":
    ingest()
