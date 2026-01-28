
"""
Pydantic schemas to validate inputs/outputs for API and CLI.
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class ProspectusSections(BaseModel):
    fund_objective: str = ""
    key_facts: str = ""       # expense ratio, NAV, min investment
    strategy: str = ""
    risks: str = ""
    fees_and_expenses: str = ""
    performance: str = ""
    exit_load: str = ""

class ProspectusSummary(BaseModel):
    file_name: str
    sections: ProspectusSections
    highlights: List[str] = Field(default_factory=list)
    readability_score: Optional[float] = None
    sources: List[str] = Field(default_factory=list)  # top chunks used

class ExtractedFields(BaseModel):
    file_name: str
    expense_ratio: Optional[str] = None
    nav: Optional[str] = None
    benchmark: Optional[str] = None
    isin: Optional[str] = None
    ticker: Optional[str] = None
    min_investment: Optional[str] = None
    riskometer: Optional[str] = None
    other: Dict[str, Any] = Field(default_factory=dict)
