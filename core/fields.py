
"""
Rule-based field extractors (can be replaced with LLM or fine-grained parsers later).
We use regex/key-phrase search to extract common prospectus facts.
"""
import re
from typing import Optional, Dict

def find_first(pattern: str, text: str, flags=re.IGNORECASE | re.MULTILINE) -> Optional[str]:
    m = re.search(pattern, text, flags)
    return m.group(1).strip() if m else None

def extract_fields(text: str) -> Dict[str, str]:
    out: Dict[str, str] = {}

    # Examples; adapt patterns to your PDFs’ wording:
    out["expense_ratio"]  = find_first(r"expense\s*ratio[:\s]+([0-9.]+%|\d+\.\d+\s*percent)", text)
    out["nav"]            = find_first(r"\bNAV\b[:\s]+([0-9]+\.[0-9]+)", text)
    out["benchmark"]      = find_first(r"benchmark[:\s]+([A-Za-z0-9 .&\-()]+)", text)
    out["isin"]           = find_first(r"\bISIN[:\s]+([A-Z]{2}[A-Z0-9]{9}\d)\b", text)
    out["ticker"]         = find_first(r"\bTicker[:\s]+([A-Z]{1,5})\b", text)
    out["min_investment"] = find_first(r"(minimum\s+investment|min\.?\s+investment)[:\s]+([A-Za-z0-9,.$ ]+)", text)
    out["riskometer"]     = find_first(r"(riskometer|risk\s*level)[:\s]+([A-Za-z ]+)", text)

    # Remove None values
    return {k: v for k, v in out.items() if v}
