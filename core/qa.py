
# core/qa.py
from typing import List, Dict, Tuple
from langchain_core.documents import Document
from langchain_community.vectorstores import FAISS

class MockLLM:
    def predict(self, prompt: str) -> str:
        return "• This is a mock response for demonstration purposes\n• The actual implementation would use Vertex AI\n• Please configure Google Cloud credentials for full functionality"

LLM = MockLLM()

_PROMPT = """You are a financial analyst.
Answer the user's question using ONLY the context below.
If missing, say you cannot answer from the document.

Question:
{question}

Context (selected snippets):
{context}

Answer in plain English with 3–5 concise bullet points when relevant."""

def answer_question(question: str, index: FAISS, k: int = 6) -> Tuple[str, List[Dict]]:
    hits: List[Document] = index.similarity_search(question, k=k)
    context = "\n\n---\n\n".join([h.page_content for h in hits])
    ans = LLM.predict(_PROMPT.format(question=question, context=context)).strip()
    sources = [{"source_file": h.metadata.get("source_file"), "page": h.metadata.get("page")} for h in hits]
    return ans, sources
