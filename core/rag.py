
"""
RAG utilities:
- Build FAISS index from chunks using Vertex or local embeddings
- Persist/load index to/from disk
- Search top-k chunks
"""
import os
from typing import List, Dict
from app.config import settings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

EMB = None

def _get_embeddings():
    global EMB
    if EMB is None:
        if settings.embeddings_provider == "vertex":
            try:
                from langchain_google_vertexai import VertexAIEmbeddings
                EMB = VertexAIEmbeddings(
                    model_name="textembedding-gecko@003",
                    project=settings.gcp_project,
                    location=settings.gcp_location
                )
            except Exception as e:
                print(f"Failed to initialize Vertex AI embeddings: {e}")
                print("Falling back to local embeddings")
                EMB = _get_local_embeddings()
        else:
            EMB = _get_local_embeddings()
    return EMB

def _get_local_embeddings():
    # Simple fallback embeddings for when network is not available
    class SimpleEmbeddings:
        def embed_documents(self, texts):
            # Simple hash-based embeddings for testing
            import hashlib
            embeddings = []
            for text in texts:
                # Create a simple 384-dimensional embedding from text hash
                hash_obj = hashlib.md5(text.encode())
                hash_hex = hash_obj.hexdigest()
                # Convert hex to numbers and pad to 384 dimensions
                embedding = []
                for i in range(0, len(hash_hex), 2):
                    embedding.append(int(hash_hex[i:i+2], 16) / 255.0)
                # Pad to 384 dimensions
                while len(embedding) < 384:
                    embedding.extend(embedding[:min(len(embedding), 384-len(embedding))])
                embeddings.append(embedding[:384])
            return embeddings
        
        def embed_query(self, text):
            return self.embed_documents([text])[0]
    
    return SimpleEmbeddings()

def build_index(chunks: List[Dict]) -> FAISS:
    docs = [Document(page_content=c["content"], metadata=c.get("meta", {})) for c in chunks]
    return FAISS.from_documents(docs, _get_embeddings())

def save_index(index: FAISS, folder: str):
    os.makedirs(folder, exist_ok=True)
    index.save_local(folder)

def load_index(folder: str) -> FAISS:
    return FAISS.load_local(folder, _get_embeddings(), allow_dangerous_deserialization=True)

def search(index: FAISS, query: str, k: int = 6) -> List[str]:
    hits = index.similarity_search(query, k=k)
    return [h.page_content for h in hits]
