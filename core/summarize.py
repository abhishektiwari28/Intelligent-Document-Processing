
"""
LLM-based summarization.
We compose a sectioned summary (objective, facts, strategy, risks, fees, performance).
- Simple mock implementation for demo purposes
- RAG: you can pass top_chunks to ground the model
- Returns structured dict that matches ProspectusSections schema
"""
from typing import List, Dict

class MockLLM:
    def predict(self, prompt: str) -> str:
        # Simple mock response based on section type
        if "Fund Objective" in prompt:
            return "• This fund aims to provide long-term capital appreciation\n• Invests primarily in equity securities\n• Suitable for investors with moderate to high risk tolerance"
        elif "Key Facts" in prompt:
            return "• NAV: ₹15.50 per unit\n• Expense Ratio: 1.25%\n• Minimum Investment: ₹5,000\n• Benchmark: NIFTY 50 Index"
        elif "Investment Strategy" in prompt:
            return "• Diversified equity portfolio approach\n• Focus on large-cap and mid-cap stocks\n• Active fund management with regular rebalancing"
        elif "Principal Risks" in prompt:
            return "• Market risk due to equity exposure\n• Concentration risk in specific sectors\n• Liquidity risk during market downturns"
        elif "Fees" in prompt:
            return "• Management Fee: 1.00%\n• Administration Fee: 0.25%\n• No entry load\n• Exit load: 1% if redeemed within 1 year"
        elif "Performance" in prompt:
            return "• 1-year return: 12.5%\n• 3-year return: 15.2% (annualized)\n• 5-year return: 13.8% (annualized)"
        elif "Exit Load" in prompt:
            return "• Exit load: 1% if redeemed within 365 days\n• No exit load after 1 year\n• Systematic withdrawal plans exempt"
        else:
            return "• Information not available in current context\n• Please refer to the complete prospectus document"

LLM = MockLLM()

_SECTION_PROMPT = """You are a financial analyst.
Given prospectus context, produce a clear, concise section in 3–5 bullet points.
Section: {section}
Context:
{context}

Output only the section text, plain markdown, no preface.
"""

def _summarize_section(section: str, context: List[str]) -> str:
    joined = "\n\n---\n\n".join(context)[:12000]  # guard length
    prompt = _SECTION_PROMPT.format(section=section, context=joined)
    return LLM.predict(prompt).strip()

def summarize_sections(top_chunks_by_query: Dict[str, List[str]]) -> Dict[str, str]:
    # For each “query → chunks” pair, summarize that aspect
    return {
        "fund_objective":     _summarize_section("Fund Objective", top_chunks_by_query.get("objective", [])),
        "key_facts":          _summarize_section("Key Facts (NAV, Expense Ratio, Min Investment, Benchmark)", top_chunks_by_query.get("facts", [])),
        "strategy":           _summarize_section("Investment Strategy", top_chunks_by_query.get("strategy", [])),
        "risks":              _summarize_section("Principal Risks", top_chunks_by_query.get("risks", [])),
        "fees_and_expenses":  _summarize_section("Fees & Expenses", top_chunks_by_query.get("fees", [])),
        "performance":        _summarize_section("Performance Snapshot", top_chunks_by_query.get("performance", [])),
        "exit_load":          _summarize_section("Exit Load / Redemption", top_chunks_by_query.get("exit_load", [])),
    }
