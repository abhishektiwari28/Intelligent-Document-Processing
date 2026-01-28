
# core/transform.py
"""
Rewrite section summaries into a specific tone and reading level
using mock implementation for demo purposes.
"""

from typing import Dict

class MockLLM:
    def predict(self, prompt: str) -> str:
        if "Professional" in prompt:
            return "• This section has been rewritten in a professional tone\n• Mock implementation for demonstration\n• Configure Google Cloud for full functionality"
        elif "Friendly" in prompt:
            return "• Hey there! This is a friendly rewrite\n• We're using a mock version right now\n• Set up Google Cloud to get the real deal!"
        elif "Simple" in prompt:
            return "• Easy words here\n• This is fake text\n• Need Google Cloud to work"
        else:
            return "• Rewritten content would appear here\n• This is a demonstration version\n• Please configure authentication for full features"

LLM = MockLLM()

_REWRITE_PROMPT = """You are an expert editor.
Rewrite the given section so that:
- Tone = {tone} (examples: Professional, Friendly, Simple, Legal, Marketing)
- Reading level ≈ Grade {grade} (lower grade = simpler)
- Keep facts; don't invent numbers. Use short sentences and clear bullets if helpful.

SECTION NAME: {name}
ORIGINAL:
{text}

REWRITTEN:
"""

def rewrite_sections(
    sections: Dict[str, str],
    tone: str = "Professional",
    grade: int = 8
) -> Dict[str, str]:
    out = {}
    for name, text in sections.items():
        prompt = _REWRITE_PROMPT.format(tone=tone, grade=grade, name=name.replace("_", " ").title(), text=text)
        out[name] = LLM.predict(prompt).strip()
    return out
