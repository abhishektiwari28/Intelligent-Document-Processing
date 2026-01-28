# ui/main.py
import sys, os, time
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json, tempfile, re
from typing import Dict, List, Tuple
import pandas as pd
import streamlit as st
from textstat import flesch_reading_ease
from streamlit_lottie import st_lottie

# Internal modules
from core.extract import extract_text_from_pdf
from core.rag import load_index, search
from core.summarize import summarize_sections
from core.fields import extract_fields
from core.qa import answer_question

INDEX_DIR = "data/index"
QUERIES = {
    "objective":  "fund objective goals returns investment mandate",
    "facts":      "expense ratio nav benchmark minimum investment key facts fund class",
    "strategy":   "investment strategy asset allocation sectors style methodology",
    "risks":      "principal risks risk factors volatility credit risk liquidity risk",
    "fees":       "fees charges expense ratio management fee administration",
    "performance":"historical performance return 1-year 3-year 5-year since inception",
    "exit_load":  "exit load redemption load pre-closure penalty"
}

# ---------- Page config ----------
st.set_page_config(page_title="Prospectus AI", page_icon="📄", layout="wide", initial_sidebar_state="expanded")

# ---------- Sidebar ----------

st.sidebar.header("📁 Upload & Settings")
uploaded_file = st.sidebar.file_uploader("Upload document", type=["pdf", "docx", "txt", "png", "jpg", "jpeg", "tiff", "bmp", "webp"])
compare_mode = st.sidebar.checkbox("Compare two documents", value=False)
uploaded_file_2 = st.sidebar.file_uploader("Upload second document", type=["pdf", "docx", "txt", "png", "jpg", "jpeg", "tiff", "bmp", "webp"]) if compare_mode else None



st.sidebar.subheader("🎨 Enterprise Theme")
dark_mode = st.sidebar.toggle("Dark Mode", value=False)
accent_color = st.sidebar.color_picker("Accent color", value="#3B82F6")
bg_style = "Solid"  # Fixed background style
spotlight_on = False  # Initialize spotlight feature
st.sidebar.info("Run `python scripts/ingest.py` after changing PDFs to rebuild FAISS index.")
st.sidebar.caption("Embeddings configured via `.env` (Vertex or local HF).")

# ---------- Theme CSS ----------
def inject_theme_css(dark: bool, accent: str, bg: str):
    if dark:
        # Enterprise-grade dark theme
        page_bg, text, card_bg, muted, shadow = "#0f172a", "#e2e8f0", "rgba(51,65,85,0.9)", "rgba(30,41,59,0.8)", "rgba(0,0,0,0.3)"
        background_css = f"""background: 
            radial-gradient(circle at 20% 80%, rgba(59, 130, 246, 0.15) 0%, transparent 50%),
            radial-gradient(circle at 80% 20%, rgba(139, 92, 246, 0.12) 0%, transparent 50%),
            radial-gradient(circle at 40% 40%, rgba(16, 185, 129, 0.08) 0%, transparent 50%),
            linear-gradient(135deg, {page_bg} 0%, #1e293b 25%, #334155 75%, #475569 100%);"""
    else:
        # Enterprise-grade professional light theme
        page_bg, text, card_bg, muted, shadow = "#f8fafc", "#1e293b", "rgba(255,255,255,0.98)", "#f1f5f9", "rgba(0,0,0,0.12)"
        if bg == "Solid":
            background_css = f"""background: 
                radial-gradient(circle at 20% 80%, rgba(120, 119, 198, 0.15) 0%, transparent 50%),
                radial-gradient(circle at 80% 20%, rgba(255, 119, 198, 0.08) 0%, transparent 50%),
                radial-gradient(circle at 40% 40%, rgba(120, 219, 255, 0.05) 0%, transparent 50%),
                linear-gradient(135deg, {page_bg} 0%, #f1f5f9 25%, #e2e8f0 75%, #cbd5e1 100%);"""
        elif bg == "Gradient":
            background_css = f"background: linear-gradient(135deg, {page_bg} 0%, {accent}22 100%);"
        else:
            background_css = (
                f"background:{page_bg};"
                "background-image: radial-gradient(#00000008 1px, transparent 1px), radial-gradient(#00000005 1px, transparent 1px);"
                "background-position: 0 0, 25px 25px; background-size: 50px 50px;"
            )
    
    if dark:
        css = f"""
        <style>
          html, body, .stApp {{ {background_css} color:{text}; }}
          :root {{ --accent:{accent}; --muted:{muted}; --text:{text}; }}
          .toolbar {{display:flex; gap:12px; align-items:center; margin-bottom:12px;}}
          .chip {{display:inline-block; background:linear-gradient(135deg, rgba(51,65,85,0.9), rgba(71,85,105,0.8)); color:#cbd5e1; padding:10px 20px; border-radius:25px; margin:6px 10px; font-size:0.875rem; font-weight:600; border:1px solid rgba(71,85,105,0.6); box-shadow: 0 4px 12px rgba(0,0,0,0.2), 0 1px 0px rgba(255,255,255,0.1) inset; backdrop-filter: blur(10px); transition: all 0.3s cubic-bezier(0.4,0,0.2,1);}}
          .chip:hover {{background:linear-gradient(135deg, rgba(59,130,246,0.2), rgba(139,92,246,0.15)); transform: translateY(-2px) scale(1.02); box-shadow: 0 8px 25px rgba(59,130,246,0.3); border-color: rgba(59,130,246,0.5); color: #f1f5f9;}}
          .card {{background:linear-gradient(135deg, {card_bg}, rgba(71,85,105,0.8)); color:{text}; border-radius:20px; padding:24px 28px; box-shadow: 0 12px 40px {shadow}, 0 1px 0px rgba(255,255,255,0.1) inset; margin-bottom:20px; border:1px solid rgba(71,85,105,0.6); backdrop-filter: blur(20px); position: relative; overflow: hidden;}}
          .card::before {{content: ''; position: absolute; top: 0; left: 0; width: 100%; height: 100%; background: linear-gradient(135deg, rgba(59,130,246,0.05) 0%, transparent 50%); opacity: 0; transition: opacity 0.3s ease;}}
          .card:hover::before {{opacity: 1;}}
          .card:hover {{transform: translateY(-3px) scale(1.01); box-shadow: 0 20px 50px rgba(0,0,0,0.4), 0 1px 0px rgba(255,255,255,0.15) inset;}}
          .accent-border {{ border-left:6px solid transparent; border-image: linear-gradient(135deg, {accent}, #8b5cf6) 1; padding-left:16px; }}
          .diff-ok {{ color:#10b981; font-weight:700; }} .diff-bad {{ color:#ef4444; font-weight:700; }}
          .highlight {{ background:linear-gradient(135deg, {accent}44, {accent}33); padding:0.15rem 0.4rem; border-radius:8px; font-weight:600; box-shadow: 0 2px 4px rgba(59,130,246,0.3); }}
          mark {{ background:linear-gradient(135deg, #fbbf24, #f59e0b); color:#92400e; padding:4px 8px; border-radius:6px; font-weight:700; box-shadow: 0 2px 4px rgba(251,191,36,0.3); }}
          .stDownloadButton button, .stButton > button {{ background: linear-gradient(135deg, {accent} 0%, #2563eb 50%, #1d4ed8 100%); color:white; border-radius:12px; border:none; font-weight:700; box-shadow: 0 8px 25px rgba(59,130,246,0.4), 0 1px 0px rgba(255,255,255,0.2) inset; transition: all 0.3s cubic-bezier(0.4,0,0.2,1); padding: 12px 24px; }}
          .stDownloadButton button:hover, .stButton > button:hover {{ transform: translateY(-2px) scale(1.02); box-shadow: 0 12px 35px rgba(59,130,246,0.5), 0 1px 0px rgba(255,255,255,0.3) inset; }}
        </style>
        """
    else:
        css = f"""
        <style>
          html, body, .stApp {{ {background_css} color:{text}; }}
          :root {{ --accent:{accent}; --muted:{muted}; --text:{text}; }}
          .toolbar {{display:flex; gap:12px; align-items:center; margin-bottom:12px;}}
          .chip {{display:inline-block; background:linear-gradient(135deg, rgba(255,255,255,0.9), rgba(248,250,252,0.8)); color:#475569; padding:10px 20px; border-radius:25px; margin:6px 10px; font-size:0.875rem; font-weight:600; border:1px solid rgba(203,213,225,0.6); box-shadow: 0 4px 12px rgba(0,0,0,0.08), 0 1px 0px rgba(255,255,255,0.8) inset; backdrop-filter: blur(10px); transition: all 0.3s cubic-bezier(0.4,0,0.2,1);}}
          .chip:hover {{background:linear-gradient(135deg, rgba(59,130,246,0.1), rgba(147,197,253,0.1)); transform: translateY(-2px) scale(1.02); box-shadow: 0 8px 25px rgba(59,130,246,0.15); border-color: rgba(59,130,246,0.3);}}
          .card {{background:linear-gradient(135deg, {card_bg}, rgba(248,250,252,0.95)); color:{text}; border-radius:20px; padding:24px 28px; box-shadow: 0 12px 40px {shadow}, 0 1px 0px rgba(255,255,255,0.8) inset; margin-bottom:20px; border:1px solid rgba(226,232,240,0.6); backdrop-filter: blur(20px); position: relative; overflow: hidden;}}
          .card::before {{content: ''; position: absolute; top: 0; left: 0; width: 100%; height: 100%; background: linear-gradient(135deg, rgba(59,130,246,0.02) 0%, transparent 50%); opacity: 0; transition: opacity 0.3s ease;}}
          .card:hover::before {{opacity: 1;}}
          .card:hover {{transform: translateY(-3px) scale(1.01); box-shadow: 0 20px 50px rgba(0,0,0,0.15), 0 1px 0px rgba(255,255,255,0.9) inset;}}
          .accent-border {{ border-left:6px solid transparent; border-image: linear-gradient(135deg, {accent}, #8b5cf6) 1; padding-left:16px; }}
          .diff-ok {{ color:#059669; font-weight:700; }} .diff-bad {{ color:#dc2626; font-weight:700; }}
          .highlight {{ background:linear-gradient(135deg, {accent}33, {accent}22); padding:0.15rem 0.4rem; border-radius:8px; font-weight:600; box-shadow: 0 2px 4px rgba(59,130,246,0.2); }}
          mark {{ background:linear-gradient(135deg, #fef3c7, #fde68a); color:#92400e; padding:4px 8px; border-radius:6px; font-weight:700; box-shadow: 0 2px 4px rgba(146,64,14,0.2); }}
          .stDownloadButton button, .stButton > button {{ background: linear-gradient(135deg, {accent} 0%, #2563eb 50%, #1d4ed8 100%); color:white; border-radius:12px; border:none; font-weight:700; box-shadow: 0 8px 25px rgba(59,130,246,0.4), 0 1px 0px rgba(255,255,255,0.2) inset; transition: all 0.3s cubic-bezier(0.4,0,0.2,1); padding: 12px 24px; }}
          .stDownloadButton button:hover, .stButton > button:hover {{ transform: translateY(-2px) scale(1.02); box-shadow: 0 12px 35px rgba(59,130,246,0.5), 0 1px 0px rgba(255,255,255,0.3) inset; }}
        </style>
        """
    st.markdown(css, unsafe_allow_html=True)

inject_theme_css(dark_mode, accent_color, bg_style)

# ---------- Header ----------
st.title("📄 Prospectus AI — Summarize • Extract • Compare • Ask")
st.markdown(
    '<div class="toolbar">'
    '<span class="chip">LLM: Gemini (Vertex AI)</span>'
    '<span class="chip">RAG: FAISS Index</span>'
    '<span class="chip">Sections: Objective • Strategy • Risks • Fees • Performance • Exit Load</span>'
    "</div>",
    unsafe_allow_html=True
)
st.divider()

# ---------- Cache helpers ----------
@st.cache_data(show_spinner=False)
def _load_faiss_index(index_dir: str):
    return load_index(index_dir)

@st.cache_data(show_spinner=False)
def _extract_text(tmp_path: str) -> str:
    return extract_text_from_pdf(tmp_path)

def _persist_to_tmp(upload) -> str:
    # Get file extension from uploaded file
    file_ext = os.path.splitext(upload.name)[1] if upload.name else ".pdf"
    with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as tmp_file:
        tmp_file.write(upload.read())
        return tmp_file.name

def _process_pdf(path: str):
    try:
        text = _extract_text(path)
    except Exception as e:
        st.error(f"Failed to extract text from file: {str(e)}")
        st.info("This might be due to a corrupted or invalid file. Please try uploading a different file.")
        text = "Error: Could not extract text from file"
    
    try:
        faiss = _load_faiss_index(INDEX_DIR)
    except Exception:
        faiss = None
    
    if faiss is None:
        # Fallback: use extracted text directly
        sections = {
            "objective": text[:500] if text else "No text extracted",
            "facts": text[500:1000] if len(text) > 500 else "No additional text",
            "strategy": text[1000:1500] if len(text) > 1000 else "No additional text",
            "risks": text[1500:2000] if len(text) > 1500 else "No additional text",
            "fees": text[2000:2500] if len(text) > 2000 else "No additional text",
            "performance": text[2500:3000] if len(text) > 2500 else "No additional text",
            "exit_load": text[3000:3500] if len(text) > 3000 else "No additional text"
        }
    else:
        top_chunks_by_query = {k: search(faiss, v, k=3) for k, v in QUERIES.items()}
        sections = summarize_sections(top_chunks_by_query)
    
    fields = extract_fields(text)
    readability = flesch_reading_ease("\n".join(sections.values()))
    grade = "N/A"  # Initialize grade variable
    tone = "neutral"  # Initialize tone variable
    
    # Build sources from any context that has metadata
    srcs = []
    if faiss:
        for k in QUERIES:
            try:
                results = search(faiss, QUERIES[k], k=2)
                for s in results[:2]:
                    srcs.append(s)
            except:
                pass
    
    return sections, fields, readability, srcs, faiss

def _card(title: str, content: str):
    st.markdown(f"<div class='card accent-border'><h4>{title}</h4><div>{content}</div></div>", unsafe_allow_html=True)

def _clipboard(text_to_copy: str, label: str = "📋 Copy summary"):
    with st.expander(label, expanded=False):
        st.text_area("", value=text_to_copy, height=220)

def _search_highlight(text: str, q: str) -> str:
    return text if not q else text.replace(q, f"<span class='highlight'>{q}</span>")

# ---------- New Analysis Features ----------
def detect_fund_category(sections: Dict[str, str], fields: Dict[str, str]) -> str:
    """Detect fund category based on content analysis"""
    text = " ".join(sections.values()).lower()
    
    equity_keywords = ['equity', 'stock', 'shares', 'large cap', 'mid cap', 'small cap', 'growth', 'value']
    debt_keywords = ['debt', 'bond', 'fixed income', 'government securities', 'corporate bonds', 'duration']
    hybrid_keywords = ['hybrid', 'balanced', 'asset allocation', 'equity and debt', 'dynamic']
    
    equity_score = sum(1 for word in equity_keywords if word in text)
    debt_score = sum(1 for word in debt_keywords if word in text)
    hybrid_score = sum(1 for word in hybrid_keywords if word in text)
    
    if hybrid_score > 0 or (equity_score > 0 and debt_score > 0):
        return "Hybrid"
    elif equity_score > debt_score:
        return "Equity"
    elif debt_score > 0:
        return "Debt"
    else:
        return "Other"



def get_category_benchmarks() -> Dict[str, Dict]:
    """Mock market data - in real implementation, fetch from API"""
    return {
        "Equity": {
            "avg_expense_ratio": 1.8,
            "avg_return_1y": 12.5,
            "avg_return_3y": 15.2,
            "benchmark": "NIFTY 50",
            "risk_level": "High"
        },
        "Debt": {
            "avg_expense_ratio": 0.8,
            "avg_return_1y": 6.2,
            "avg_return_3y": 7.1,
            "benchmark": "CRISIL Composite Bond Fund Index",
            "risk_level": "Low"
        },
        "Hybrid": {
            "avg_expense_ratio": 1.5,
            "avg_return_1y": 9.8,
            "avg_return_3y": 11.4,
            "benchmark": "CRISIL Hybrid 35+65 Index",
            "risk_level": "Moderate"
        }
    }



def get_live_market_data() -> Dict[str, str]:
    """Mock live market data - in real implementation, fetch from market API"""
    return {
        "nifty_50": "24,850.60 (+0.85%)",
        "sensex": "81,455.40 (+0.92%)",
        "nifty_bank": "52,180.25 (+1.20%)",
        "10y_gsec": "6.85% (+0.02%)",
        "usd_inr": "84.25 (+0.15%)",
        "market_status": "Open",
        "last_updated": "15:30 IST"
    }

# ---------- UI Enhancement Features ----------
def show_progress_bar(label: str, value: float, max_value: float, color: str = "#3b82f6"):
    """Show progress bar with enterprise styling"""
    percentage = min(value / max_value * 100, 100)
    st.markdown(f"""
    <div style="margin: 16px 0; padding: 16px; background: linear-gradient(135deg, rgba(255,255,255,0.9), rgba(248,250,252,0.8)); border-radius: 16px; border: 1px solid rgba(226,232,240,0.6); box-shadow: 0 4px 12px rgba(0,0,0,0.05);">
        <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
            <span style="font-weight: 700; color: #1e293b; font-size: 0.95rem;">{label}</span>
            <span style="font-weight: 700; color: {color}; font-size: 0.95rem;">{value:.1f}%</span>
        </div>
        <div style="background: linear-gradient(135deg, #f1f5f9, #e2e8f0); border-radius: 16px; height: 28px; overflow: hidden; box-shadow: inset 0 2px 4px rgba(0,0,0,0.08); position: relative;">
            <div style="background: linear-gradient(135deg, {color}, #2563eb, #1d4ed8); width: {percentage}%; height: 100%; border-radius: 16px; transition: width 0.8s cubic-bezier(0.4,0,0.2,1); box-shadow: 0 2px 8px rgba(59,130,246,0.4); position: relative; overflow: hidden;">
                <div style="position: absolute; top: 0; left: -100%; width: 100%; height: 100%; background: linear-gradient(90deg, transparent, rgba(255,255,255,0.3), transparent); animation: shimmer 2s infinite;"></div>
            </div>
        </div>
    </div>
    <style>
        @keyframes shimmer {{
            0% {{ left: -100%; }}
            100% {{ left: 100%; }}
        }}
    </style>
    """, unsafe_allow_html=True)

def create_gauge_chart(value: float, title: str, max_val: float = 100):
    """Create a simple gauge chart using HTML/CSS"""
    percentage = min(value / max_val * 100, 100)
    color = "#dc2626" if percentage < 30 else "#f59e0b" if percentage < 70 else "#059669"
    
    st.markdown(f"""
    <div style="text-align: center; margin: 24px 0; padding: 20px; background: linear-gradient(135deg, #fafbfc, #f8fafc); border-radius: 16px; border: 1px solid #e2e8f0; box-shadow: 0 4px 12px rgba(0,0,0,0.05);">
        <h4 style="color: #1e293b; margin-bottom: 16px; font-weight: 600;">{title}</h4>
        <div style="width: 160px; height: 80px; border: 10px solid #f1f5f9; border-bottom: none; border-radius: 160px 160px 0 0; position: relative; margin: 0 auto;">
            <div style="width: 140px; height: 70px; border: 10px solid {color}; border-bottom: none; border-radius: 140px 140px 0 0; position: absolute; top: -10px; left: -10px; transform: rotate({percentage * 1.8 - 90}deg); transform-origin: 50% 100%; transition: transform 0.8s ease;"></div>
        </div>
        <div style="font-size: 28px; font-weight: 700; color: {color}; margin-top: 8px;">{value:.1f}</div>
    </div>
    """, unsafe_allow_html=True)

def show_success_message(message: str):
    """Show animated success message"""
    st.markdown(f"""
    <div style="
        background: linear-gradient(135deg, #059669, #047857);
        color: white;
        padding: 16px 20px;
        border-radius: 12px;
        margin: 12px 0;
        animation: slideIn 0.5s ease-out;
        box-shadow: 0 8px 25px rgba(5, 150, 105, 0.3);
        border: 1px solid rgba(255, 255, 255, 0.1);
    ">
        <div style="display: flex; align-items: center;">
            <span style="font-size: 22px; margin-right: 12px;">✅</span>
            <span style="font-weight: 600; font-size: 15px;">{message}</span>
        </div>
    </div>
    <style>
        @keyframes slideIn {{
            from {{ transform: translateX(-100%); opacity: 0; }}
            to {{ transform: translateX(0); opacity: 1; }}
        }}
    </style>
    """, unsafe_allow_html=True)

def show_error_message(message: str):
    """Show animated error message"""
    st.markdown(f"""
    <div style="
        background: linear-gradient(135deg, #dc2626, #b91c1c);
        color: white;
        padding: 16px 20px;
        border-radius: 12px;
        margin: 12px 0;
        animation: shake 0.5s ease-out;
        box-shadow: 0 8px 25px rgba(220, 38, 38, 0.3);
        border: 1px solid rgba(255, 255, 255, 0.1);
    ">
        <div style="display: flex; align-items: center;">
            <span style="font-size: 22px; margin-right: 12px;">❌</span>
            <span style="font-weight: 600; font-size: 15px;">{message}</span>
        </div>
    </div>
    <style>
        @keyframes shake {{
            0%, 100% {{ transform: translateX(0); }}
            25% {{ transform: translateX(-5px); }}
            75% {{ transform: translateX(5px); }}
        }}
    </style>
    """, unsafe_allow_html=True)

def create_pie_chart_data(fields: Dict[str, str]):
    """Create mock pie chart data for asset allocation"""
    return {
        "Equity": 65,
        "Debt": 25,
        "Cash": 10
    }

def create_fund_quality_chart(reasons: List[str], fund_name: str):
    """Create a visual quality assessment chart"""
    good_count = sum(1 for r in reasons if "✅" in r)
    warning_count = sum(1 for r in reasons if "⚠️" in r)
    bad_count = sum(1 for r in reasons if "❌" in r)
    total = good_count + warning_count + bad_count
    
    if total == 0:
        return
    
    good_pct = (good_count / total) * 100
    warning_pct = (warning_count / total) * 100
    bad_pct = (bad_count / total) * 100
    
    st.markdown(f"""
    <div style="text-align: center; margin: 20px 0;">
        <h4>📊 {fund_name} Quality Score</h4>
        <div style="display: flex; justify-content: center; align-items: center; margin: 20px 0;">
            <div style="width: 200px; height: 200px; border-radius: 50%; background: conic-gradient(
                #4CAF50 0deg {good_pct * 3.6}deg,
                #FF9800 {good_pct * 3.6}deg {(good_pct + warning_pct) * 3.6}deg,
                #f44336 {(good_pct + warning_pct) * 3.6}deg 360deg
            ); display: flex; align-items: center; justify-content: center; position: relative;">
                <div style="width: 120px; height: 120px; background: white; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 24px; font-weight: bold;">
                    {good_count}/{total}
                </div>
            </div>
        </div>
        <div style="display: flex; justify-content: center; gap: 20px; margin-top: 10px;">
            <div style="display: flex; align-items: center; gap: 5px;">
                <div style="width: 15px; height: 15px; background: #4CAF50; border-radius: 50%;"></div>
                <span>Good ({good_count})</span>
            </div>
            <div style="display: flex; align-items: center; gap: 5px;">
                <div style="width: 15px; height: 15px; background: #FF9800; border-radius: 50%;"></div>
                <span>Okay ({warning_count})</span>
            </div>
            <div style="display: flex; align-items: center; gap: 5px;">
                <div style="width: 15px; height: 15px; background: #f44336; border-radius: 50%;"></div>
                <span>Bad ({bad_count})</span>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)



def smart_search_filters():
    """Create smart search and filter interface"""
    with st.expander("🔍 Advanced Search & Filters", expanded=False):
        col1, col2, col3 = st.columns(3)
        
        with col1:
            risk_filter = st.selectbox("Risk Level", ["All", "Low", "Moderate", "High"])
            
        with col2:
            category_filter = st.selectbox("Category", ["All", "Equity", "Debt", "Hybrid"])
            
        with col3:
            expense_filter = st.slider("Max Expense Ratio %", 0.0, 3.0, 2.0, 0.1)
        
        # Search history
        if "search_history" not in st.session_state:
            st.session_state.search_history = []
            
        search_term = st.text_input("🔎 Smart Search", placeholder="Search funds, terms, or ask questions...")
        
        if search_term and search_term not in st.session_state.search_history:
            st.session_state.search_history.insert(0, search_term)
            st.session_state.search_history = st.session_state.search_history[:5]  # Keep last 5
        
        if st.session_state.search_history:
            st.write("**Recent Searches:**")
            for i, term in enumerate(st.session_state.search_history):
                if st.button(f"🔍 {term}", key=f"search_{i}"):
                    st.session_state.current_search = term
        
        return {
            "risk": risk_filter,
            "category": category_filter, 
            "expense_ratio": expense_filter,
            "search_term": search_term
        }

def user_preferences_panel():
    """User personalization panel"""
    with st.sidebar.expander("⚙️ Personalization", expanded=False):
        # Initialize preferences
        if "user_prefs" not in st.session_state:
            st.session_state.user_prefs = {
                "theme": "Light",
                "default_view": "Summary",
                "auto_save": True,
                "notifications": True
            }
        
        # Theme selection
        theme = st.selectbox("Theme", ["Light", "Dark", "Professional"], 
                           index=["Light", "Dark", "Professional"].index(st.session_state.user_prefs["theme"]))
        st.session_state.user_prefs["theme"] = theme
        
        # Default view
        default_view = st.selectbox("Default Tab", ["Summary", "Key Facts", "Category Analysis"],
                                  index=["Summary", "Key Facts", "Category Analysis"].index(st.session_state.user_prefs["default_view"]))
        st.session_state.user_prefs["default_view"] = default_view
        
        # Other preferences
        auto_save = st.checkbox("Auto-save Analysis", value=st.session_state.user_prefs["auto_save"])
        notifications = st.checkbox("Enable Notifications", value=st.session_state.user_prefs["notifications"])
        
        st.session_state.user_prefs["auto_save"] = auto_save
        st.session_state.user_prefs["notifications"] = notifications
        
        # Bookmarks
        if "bookmarks" not in st.session_state:
            st.session_state.bookmarks = []
            
        st.write("**📚 Bookmarked Funds:**")
        if st.session_state.bookmarks:
            for bookmark in st.session_state.bookmarks:
                st.write(f"• {bookmark}")
        else:
            st.write("No bookmarks yet")
        
        return st.session_state.user_prefs



def rewrite_sections(sections: Dict[str, str]) -> Dict[str, str]:
    """Rewrite sections for improved readability."""
    return sections  # Placeholder implementation

def _tts_audio(summary_text: str) -> bytes:
    """Create WAV bytes from summary text (offline TTS via pyttsx3)."""
    tmp_wav = None
    try:
        import pyttsx3, wave, io as iio
        engine = pyttsx3.init()
        engine.setProperty('rate', 180)
        # Save to temp WAV file
        tmp_wav = tempfile.NamedTemporaryFile(delete=False, suffix=".wav").name
        engine.save_to_file(summary_text, tmp_wav)
        engine.runAndWait()
        with open(tmp_wav, "rb") as f:
            data = f.read()
        return data
    except Exception:
        return b""
    finally:
        # Clean up temp file with error handling
        if tmp_wav and os.path.exists(tmp_wav):
            try:
                os.unlink(tmp_wav)
            except (OSError, PermissionError):
                # If we can't delete immediately, try again after a short delay
                import time
                time.sleep(0.1)
                try:
                    os.unlink(tmp_wav)
                except (OSError, PermissionError):
                    # If still can't delete, log it but don't fail the request
                    print(f"Warning: Could not delete temporary file {tmp_wav}")

# ---------- Lottie loader ----------
def load_lottie():
    try:
        with open(os.path.join(os.path.dirname(__file__), "assets", "loading.json"), "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None

lottie_json = load_lottie()

# ---------- Main ----------
if not compare_mode and uploaded_file is None:
    st.info("Upload a PDF from the sidebar to get summary, extracted facts, and Q&A.")
elif not compare_mode and uploaded_file is not None:
    # Show simple loader
    tmp_path = None
    try:
        with st.spinner("Processing document…"):
            tmp_path = _persist_to_tmp(uploaded_file)
            sections, fields, readability, srcs, faiss_index = _process_pdf(tmp_path)
    finally:
        # Clean up temporary file with error handling
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except (OSError, PermissionError):
                # If we can't delete immediately, try again after a short delay
                import time
                time.sleep(0.1)
                try:
                    os.unlink(tmp_path)
                except (OSError, PermissionError):
                    # If still can't delete, log it but don't fail the request
                    print(f"Warning: Could not delete temporary file {tmp_path}")
    
    try:

        # Smart search and filters
        filters = smart_search_filters()
        user_prefs = user_preferences_panel()
        
        # Apply theme
        if user_prefs["theme"] == "Dark":
            st.markdown("""
            <style>
                .stApp { background-color: #1e1e1e; color: white; }
                .card { background-color: #2d2d2d !important; color: white !important; }
            </style>
            """, unsafe_allow_html=True)
        
        st.text_input("🔎 Search in summary", key="search_q", placeholder="Type word/phrase…")
        q = st.session_state.get("search_q", "")
        
        # Success message for processing
        show_success_message(f"Successfully processed {uploaded_file.name}!")

        # Determine default tab based on user preference
        tab_names = ["🔎 Summary", "📊 Key Facts", "📚 Sources", "❓ Ask a Question", "📈 Category Analysis", "📊 Live Market", "📊 Visualizations"]
        tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs(tab_names)

        with tab1:
            st.subheader(f"Summary — {uploaded_file.name}")
            st.metric("Readability", f"{readability:.1f}", help="60–70 is good for customer-facing content.")
            

            
            # Debug information
            if not sections or all(not v.strip() for v in sections.values()):
                st.warning("⚠️ No content found. This could be due to:")
                st.write("• FAISS index not built or empty")
                st.write("• No matching content for search queries")
                st.write("• Summarization function not working")
                st.write(f"• Sections found: {list(sections.keys()) if sections else 'None'}")
            
            # Only show sections with meaningful content
            section_titles = {
                "objective": "Fund Objective",
                "facts": "Key Facts", 
                "strategy": "Strategy",
                "risks": "Principal Risks",
                "fees": "Fees & Expenses",
                "performance": "Performance Snapshot",
                "exit_load": "Exit Load / Redemption"
            }
            
            for key, title in section_titles.items():
                content = sections.get(key, "")
                if content and content.strip() and "No content found" not in content and "No additional text" not in content and "No text extracted" not in content:
                    _card(title, _search_highlight(content, q))
            payload = {"file_name": uploaded_file.name, "sections": sections, "readability": readability}
            st.download_button("⬇️ Download JSON summary", data=json.dumps(payload, indent=2), file_name=f"{os.path.splitext(uploaded_file.name)[0]}_summary.json", mime="application/json", use_container_width=True)
            _clipboard("\n\n".join([f"{k.title()}:\n{v}" for k, v in sections.items()]))

        with tab2:
            st.subheader("Extracted Key Facts")
            if fields:
                chips = " ".join([f"<span class='chip'><b>{k}</b>: {v}</span>" for k, v in fields.items()])
                st.markdown(chips, unsafe_allow_html=True)
                # CSV export
                df = pd.DataFrame(list(fields.items()), columns=["field", "value"])
                st.download_button("⬇️ Download facts CSV", df.to_csv(index=False).encode("utf-8"), file_name="prospectus_facts.csv", mime="text/csv", use_container_width=True)
            else:
                st.info("No fields detected; refine patterns in `core/fields.py`.")

        with tab3:
            st.subheader("Top Sources (RAG context)")
            # If you stored filename & page in metadata, render like "File • Page"
            # Here we show snippets (fallback) plus a tip:
            if srcs:
                for s in srcs:
                    _card("Context", s)
            else:
                st.info("No sources captured.")
            st.caption("Tip: our ingestion now stores per-page metadata; modify rendering to show `file:page` if you pass metadata with FAISS hits directly.")

        with tab4:
            st.subheader("Ask a question about this document")
            
            # Quick question buttons
            st.write("**Quick Questions:**")
            col1, col2, col3 = st.columns(3)
            with col1:
                if st.button("💰 What's the expense ratio?"):
                    st.session_state.quick_question = "What is the expense ratio of this fund?"
            with col2:
                if st.button("⚠️ What are the risks?"):
                    st.session_state.quick_question = "What are the main risks of this fund?"
            with col3:
                if st.button("📈 How has it performed?"):
                    st.session_state.quick_question = "What is the historical performance of this fund?"
            
            # Question input
            default_q = st.session_state.get("quick_question", "")
            q_user = st.text_input("Your question", value=default_q, placeholder="e.g., What is the exit load and expense ratio?")
            
            if st.button("Answer", type="primary"):
                with st.spinner("Analyzing document..."):
                    ans, cites = answer_question(q_user, faiss_index, k=6)
                    _card("Answer", ans)
                    if cites:
                        st.markdown("**Citations:** " + " • ".join([f"{c.get('source_file','doc')} p.{c.get('page','?')}" for c in cites]))
                    else:
                        st.caption("No citation metadata; rebuild index with page-aware chunks.")
                    
                    # Clear quick question after answering
                    if "quick_question" in st.session_state:
                        del st.session_state.quick_question
        
        with tab5:
            st.subheader("📈 Category Analysis")
            
            with st.spinner("Analyzing fund category..."):
                category = detect_fund_category(sections, fields)
                benchmarks = get_category_benchmarks()
            
            st.metric("Fund Category", category)
            
            if category in benchmarks:
                bench_data = benchmarks[category]
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Category Avg Expense Ratio", f"{bench_data['avg_expense_ratio']}%")
                with col2:
                    st.metric("Category Avg Return (1Y)", f"{bench_data['avg_return_1y']}%")
                with col3:
                    st.metric("Risk Level", bench_data['risk_level'])
                
                _card("Category Benchmark", f"**Index:** {bench_data['benchmark']}\n\n**3Y Average Return:** {bench_data['avg_return_3y']}%")
                
                fund_expense = fields.get('expense_ratio', '')
                if fund_expense and any(c.isdigit() for c in fund_expense):
                    try:
                        fund_exp_val = float(''.join(c for c in fund_expense if c.isdigit() or c == '.'))
                        if fund_exp_val < bench_data['avg_expense_ratio']:
                            st.success(f"✅ Fund expense ratio ({fund_expense}) is BELOW category average ({bench_data['avg_expense_ratio']}%)")
                            show_progress_bar("Expense Ratio vs Category", fund_exp_val, bench_data['avg_expense_ratio'], "#4CAF50")
                        else:
                            st.warning(f"⚠️ Fund expense ratio ({fund_expense}) is ABOVE category average ({bench_data['avg_expense_ratio']}%)")
                            show_progress_bar("Expense Ratio vs Category", fund_exp_val, bench_data['avg_expense_ratio'], "#ff4444")
                    except:
                        pass
            else:
                st.info("Category benchmarks not available for this fund type.")
        
        with tab6:
            st.subheader("📊 Live Market Data")
            
            market_data = get_live_market_data()
            
            st.write(f"**Market Status:** {market_data['market_status']} | **Last Updated:** {market_data['last_updated']}")
            
            # Market indices with enhanced styling
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("NIFTY 50", market_data['nifty_50'].split(' ')[0], market_data['nifty_50'].split(' ')[1])
                st.metric("10Y G-Sec Yield", market_data['10y_gsec'].split(' ')[0], market_data['10y_gsec'].split(' ')[1])
            with col2:
                st.metric("SENSEX", market_data['sensex'].split(' ')[0], market_data['sensex'].split(' ')[1])
                st.metric("USD/INR", market_data['usd_inr'].split(' ')[0], market_data['usd_inr'].split(' ')[1])
            with col3:
                st.metric("NIFTY Bank", market_data['nifty_bank'].split(' ')[0], market_data['nifty_bank'].split(' ')[1])
            
            # Market insights
            _card("Market Insights", 
                  "• Markets showing positive momentum with broad-based buying\n"
                  "• Banking sector outperforming on rate cut expectations\n"
                  "• Bond yields stable, favorable for debt funds\n"
                  "• Rupee showing resilience against dollar strength")
            
            st.info("📊 **Note:** This is demo data. In production, integrate with live market data APIs like NSE, BSE, or financial data providers.")
        
        with tab7:
            st.subheader("📊 Interactive Visualizations")
            
            # Fund rating gauge
            col1, col2 = st.columns(2)
            with col1:
                create_gauge_chart(readability, "Readability Score", 100)
                
            with col2:
                # Risk level gauge
                category = detect_fund_category(sections, fields)
                risk_score = 30 if category == "Debt" else 70 if category == "Equity" else 50
                create_gauge_chart(risk_score, "Risk Level", 100)
            
            # Asset allocation pie chart (mock data)
            st.write("**Asset Allocation (Mock Data)**")
            pie_data = create_pie_chart_data(fields)
            
            # Simple pie chart using columns
            col1, col2, col3 = st.columns(3)
            total = sum(pie_data.values())
            
            with col1:
                st.metric("Equity", f"{pie_data['Equity']}%")
                show_progress_bar("Equity Allocation", pie_data['Equity'], 100, "#2196F3")
                
            with col2:
                st.metric("Debt", f"{pie_data['Debt']}%")
                show_progress_bar("Debt Allocation", pie_data['Debt'], 100, "#4CAF50")
                
            with col3:
                st.metric("Cash", f"{pie_data['Cash']}%")
                show_progress_bar("Cash Allocation", pie_data['Cash'], 100, "#FF9800")
            
            # Performance comparison chart (mock data)
            st.write("**Performance Comparison (Mock Data)**")
            perf_data = {
                "1 Year": {"Fund": 12.5, "Benchmark": 11.8, "Category": 10.2},
                "3 Year": {"Fund": 15.2, "Benchmark": 14.1, "Category": 13.5},
                "5 Year": {"Fund": 13.8, "Benchmark": 12.9, "Category": 12.1}
            }
            
            for period, data in perf_data.items():
                st.write(f"**{period} Returns:**")
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Fund", f"{data['Fund']}%")
                with col2:
                    st.metric("Benchmark", f"{data['Benchmark']}%")
                with col3:
                    st.metric("Category Avg", f"{data['Category']}%")
                
                # Show performance bars
                show_progress_bar(f"{period} - Fund vs Benchmark", data['Fund'], max(data.values()), 
                                "#4CAF50" if data['Fund'] > data['Benchmark'] else "#ff4444")
            
            # Bookmark this fund
            if st.button("📚 Bookmark This Fund"):
                if uploaded_file.name not in st.session_state.bookmarks:
                    st.session_state.bookmarks.append(uploaded_file.name)
                    show_success_message(f"Bookmarked {uploaded_file.name}!")
                else:
                    st.info("Fund already bookmarked!")



    except Exception as e:
        show_error_message(f"Processing failed: {str(e)}")
        st.exception(e)

elif compare_mode and (uploaded_file is None or uploaded_file_2 is None):
    st.warning("Upload two PDFs to compare.")
elif compare_mode and uploaded_file and uploaded_file_2:
    p1 = None
    p2 = None
    try:
        with st.spinner("Comparing prospectuses…"):
            if lottie_json:
                st_lottie(lottie_json, height=100, speed=1.0, loop=True)
            
            with st.spinner("Processing first document..."):
                p1 = _persist_to_tmp(uploaded_file)
                s1, f1, r1, srcs1, _ = _process_pdf(p1)
            
            with st.spinner("Processing second document..."):
                p2 = _persist_to_tmp(uploaded_file_2)
                s2, f2, r2, srcs2, _ = _process_pdf(p2)
    finally:
        # Clean up temporary files with error handling
        for tmp_path in [p1, p2]:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                except (OSError, PermissionError):
                    # If we can't delete immediately, try again after a short delay
                    import time
                    time.sleep(0.1)
                    try:
                        os.unlink(tmp_path)
                    except (OSError, PermissionError):
                        # If still can't delete, log it but don't fail the request
                        print(f"Warning: Could not delete temporary file {tmp_path}")
    
    try:
        st.text_input("🔎 Search in summaries", key="cmp_q", placeholder="Type word/phrase…")
        q = st.session_state.get("cmp_q", "")
        
        # Add comparison summary at the top
        st.markdown("### 📊 Fund Comparison Summary")
        col_sum1, col_sum2, col_sum3 = st.columns(3)
        with col_sum1:
            st.metric("Documents Compared", "2")
        with col_sum2:
            avg_readability = (r1 + r2) / 2
            st.metric("Avg Readability", f"{avg_readability:.1f}")
        with col_sum3:
            total_sections = len([s for s in s1.values() if s.strip()]) + len([s for s in s2.values() if s.strip()])
            st.metric("Total Sections", total_sections)

        # Create tabs for different comparison views
        comp_tab1, comp_tab2, comp_tab3 = st.tabs(["📊 Quick Overview", "📋 Detailed Sections", "🔍 Key Differences"])
        
        with comp_tab1:
            # Quick overview with different metrics for each fund
            colL, colR = st.columns(2)
            with colL:
                st.subheader(f"🅰️ {uploaded_file.name}")
                
                # Fund 1 - Focus on strengths and key metrics
                col1a, col1b = st.columns(2)
                with col1a:
                    st.metric("Readability Score", f"{r1:.1f}")
                    category1 = detect_fund_category(s1, f1)
                    st.metric("Fund Type", category1)
                with col1b:
                    expense1 = f1.get('expense_ratio', 'Not disclosed')
                    st.metric("Annual Fees", expense1)
                    nav1 = f1.get('nav', 'Not available')
                    st.metric("Current NAV", nav1)
                
                # Show top 3 sections for Fund 1
                priority_sections1 = ["objective", "strategy", "performance"]
                for key in priority_sections1:
                    if key in s1 and s1[key].strip():
                        content = s1[key][:300] + "..." if len(s1[key]) > 300 else s1[key]
                        _card(key.replace('_', ' ').title(), _search_highlight(content, q))

            with colR:
                st.subheader(f"🅱️ {uploaded_file_2.name}")
                
                # Fund 2 - Focus on different aspects
                col2a, col2b = st.columns(2)
                with col2a:
                    st.metric("Document Clarity", f"{r2:.1f}")
                    category2 = detect_fund_category(s2, f2)
                    st.metric("Investment Style", category2)
                with col2b:
                    expense2 = f2.get('expense_ratio', 'Not disclosed')
                    st.metric("Management Cost", expense2)
                    min_invest2 = f2.get('minimum_investment', 'Not specified')
                    st.metric("Minimum Amount", min_invest2)
                
                # Show different sections for Fund 2
                priority_sections2 = ["risks", "fees", "exit_load"]
                for key in priority_sections2:
                    if key in s2 and s2[key].strip():
                        content = s2[key][:300] + "..." if len(s2[key]) > 300 else s2[key]
                        _card(key.replace('_', ' ').title(), _search_highlight(content, q))
        
        with comp_tab2:
            # Detailed sections - show all sections but organized differently
            st.write("**Complete Fund Information**")
            
            # Create expandable sections for each fund
            with st.expander(f"📁 {uploaded_file.name} - Complete Details", expanded=True):
                section_titles = {
                    "objective": "Investment Objective", "facts": "Key Facts", "strategy": "Investment Strategy",
                    "risks": "Risk Factors", "fees": "Fee Structure", "performance": "Performance History", "exit_load": "Exit Terms"
                }
                
                for key, title in section_titles.items():
                    content = s1.get(key, "")
                    if content and content.strip() and "No content found" not in content and "No additional text" not in content:
                        _card(title, _search_highlight(content, q))
                
                if f1:
                    st.write("**Key Metrics:**")
                    chips1 = " ".join([f"<span class='chip'><b>{k.replace('_', ' ').title()}</b>: {v}</span>" for k, v in f1.items()])
                    st.markdown(chips1, unsafe_allow_html=True)
            
            with st.expander(f"📁 {uploaded_file_2.name} - Complete Details", expanded=False):
                for key, title in section_titles.items():
                    content = s2.get(key, "")
                    if content and content.strip() and "No content found" not in content and "No additional text" not in content:
                        _card(title, _search_highlight(content, q))
                
                if f2:
                    st.write("**Key Metrics:**")
                    chips2 = " ".join([f"<span class='chip'><b>{k.replace('_', ' ').title()}</b>: {v}</span>" for k, v in f2.items()])
                    st.markdown(chips2, unsafe_allow_html=True)
        
        with comp_tab3:
            # Key differences analysis
            st.write("**🔍 What Makes Each Fund Different**")
            
            # Analyze and show unique aspects
            col_diff1, col_diff2 = st.columns(2)
            
            with col_diff1:
                st.write(f"**🌟 {uploaded_file.name} Highlights:**")
                
                # Analyze unique strengths of Fund 1
                highlights1 = []
                if f1.get('expense_ratio'):
                    highlights1.append(f"💰 Expense Ratio: {f1['expense_ratio']}")
                if 'diversified' in s1.get('strategy', '').lower():
                    highlights1.append("📈 Diversified Investment Approach")
                if 'no exit load' in s1.get('exit_load', '').lower():
                    highlights1.append("🚪 No Exit Load - Easy Withdrawal")
                if r1 > 60:
                    highlights1.append("📖 Easy to Understand Documents")
                
                for highlight in highlights1:
                    st.write(f"• {highlight}")
                
                if not highlights1:
                    st.write("• Standard mutual fund features")
            
            with col_diff2:
                st.write(f"**🌟 {uploaded_file_2.name} Highlights:**")
                
                # Analyze unique strengths of Fund 2
                highlights2 = []
                if f2.get('expense_ratio'):
                    highlights2.append(f"💰 Management Fee: {f2['expense_ratio']}")
                if 'growth' in s2.get('strategy', '').lower():
                    highlights2.append("📊 Growth-Focused Strategy")
                if f2.get('minimum_investment'):
                    highlights2.append(f"💵 Minimum Investment: {f2['minimum_investment']}")
                if len(s2.get('risks', '')) > 200:
                    highlights2.append("⚠️ Detailed Risk Disclosure")
                
                for highlight in highlights2:
                    st.write(f"• {highlight}")
                
                if not highlights2:
                    st.write("• Standard mutual fund features")

        st.divider()
        
        # Recommendation System
        st.subheader("🏆 Investment Recommendation")
        
        def analyze_mutual_fund_quality(sections, fields, readability, filename):
            score = 0
            reasons = []
            investment_score = 0
            
            # 1. Cost Analysis (How much you pay)
            expense_ratio = fields.get('expense_ratio', '')
            if expense_ratio and any(char.isdigit() for char in expense_ratio):
                try:
                    ratio_val = float(''.join(c for c in expense_ratio if c.isdigit() or c == '.'))
                    if ratio_val < 1.0:
                        score += 3
                        investment_score += 2
                        reasons.append(f"✅ Low fees ({expense_ratio}) - You keep more of your money")
                    elif ratio_val < 2.0:
                        score += 2
                        investment_score += 1
                        reasons.append(f"✅ Fair fees ({expense_ratio}) - Reasonable cost")
                    else:
                        score += 1
                        reasons.append(f"⚠️ High fees ({expense_ratio}) - Eats into your profits")
                except:
                    reasons.append(f"⚠️ Fee information unclear ({expense_ratio})")
            else:
                reasons.append("❌ No fee information - Red flag for transparency")
            
            # 2. Risk Information (What could go wrong)
            risk_content = sections.get('risks', '')
            if 'market risk' in risk_content.lower() and 'credit risk' in risk_content.lower():
                score += 2
                reasons.append("✅ Clearly explains what risks you face")
            elif risk_content and len(risk_content) > 100:
                score += 1
                reasons.append("✅ Provides basic risk information")
            else:
                reasons.append("❌ Doesn't properly explain risks - Concerning")
            
            # 3. Investment Plan (What they do with your money)
            strategy_content = sections.get('strategy', '')
            if len(strategy_content) > 200 and any(word in strategy_content.lower() for word in ['allocation', 'diversified', 'portfolio']):
                score += 2
                investment_score += 1
                reasons.append("✅ Clear plan for investing your money")
            elif strategy_content and len(strategy_content) > 50:
                score += 1
                reasons.append("✅ Basic investment plan provided")
            else:
                reasons.append("❌ Unclear how they'll invest your money")
            
            # 4. Track Record (How well they've done before)
            performance_content = sections.get('performance', '')
            benchmark = fields.get('benchmark', '')
            if benchmark and performance_content:
                score += 2
                investment_score += 1
                reasons.append(f"✅ Shows past performance vs market standards")
            elif performance_content:
                score += 1
                reasons.append("✅ Provides some performance history")
            else:
                reasons.append("❌ No track record shown - Can't judge performance")
            
            # 5. Getting Your Money Back (How easy to withdraw)
            exit_load_content = sections.get('exit_load', '')
            if 'no exit load' in exit_load_content.lower() or '0%' in exit_load_content:
                score += 2
                investment_score += 1
                reasons.append("✅ No penalty for withdrawing money - Very flexible")
            elif exit_load_content and any(char.isdigit() for char in exit_load_content):
                score += 1
                reasons.append("✅ Clear rules about withdrawal penalties")
            else:
                reasons.append("⚠️ Unclear withdrawal rules - Could be costly")
            
            # 6. How Easy to Understand
            if 60 <= readability <= 70:
                score += 2
                reasons.append(f"✅ Easy to read and understand")
            elif 50 <= readability <= 80:
                score += 1
                reasons.append(f"✅ Reasonably easy to understand")
            else:
                reasons.append(f"⚠️ Too complex - Hard for regular people to understand")
            
            # Simple Investment Recommendation
            if investment_score >= 4:
                investment_rating = "EXCELLENT CHOICE 🟢"
            elif investment_score >= 3:
                investment_rating = "GOOD OPTION 🟡"
            elif investment_score >= 2:
                investment_rating = "OKAY BUT BE CAREFUL 🟠"
            else:
                investment_rating = "AVOID THIS FUND 🔴"
            
            return score, reasons, investment_rating, investment_score
        
        score1, reasons1, rating1, inv_score1 = analyze_mutual_fund_quality(s1, f1, r1, uploaded_file.name)
        score2, reasons2, rating2, inv_score2 = analyze_mutual_fund_quality(s2, f2, r2, uploaded_file_2.name)
        
        if inv_score1 > inv_score2:
            st.success(f"🏆 **{uploaded_file.name}** is the BETTER CHOICE for your money")
            st.write(f"**Our Recommendation:** {rating1} vs {rating2}")
            st.write(f"**Overall Score:** {inv_score1}/5 vs {inv_score2}/5")
            st.info("💡 **What this means:** The first fund is better because it's more honest about costs, easier to understand, or has better rules for getting your money back.")
        elif inv_score2 > inv_score1:
            st.success(f"🏆 **{uploaded_file_2.name}** is the BETTER CHOICE for your money")
            st.write(f"**Our Recommendation:** {rating2} vs {rating1}")
            st.write(f"**Overall Score:** {inv_score2}/5 vs {inv_score1}/5")
            st.info("💡 **What this means:** The second fund is better because it's more honest about costs, easier to understand, or has better rules for getting your money back.")
        else:
            st.info(f"🤝 Both funds are equally good options")
            st.write(f"**Both rated:** {rating1}")
            st.info("💡 **What this means:** Both funds are equally good. You can pick either one - maybe choose based on which company you trust more or which has a name you recognize.")
        

        st.markdown("### 🔍 What This Means for You")
        
        col_a, col_b = st.columns(2)
        with col_a:
            st.write(f"**💰 {uploaded_file.name} - Cost & Benefits**")
            
            # Focus on costs and benefits for Fund 1
            fund1_points = []
            if any("No fee information" in r for r in reasons1):
                fund1_points.append("⚠️ **Hidden Fees**: Ask them about costs before investing")
            elif any("Low fees" in r for r in reasons1):
                fund1_points.append("💚 **Low Cost**: Keeps more money in your pocket")
            
            if any("No penalty" in r for r in reasons1):
                fund1_points.append("🚪 **Easy Exit**: Take money out anytime, no extra charges")
            
            if r1 < 50:
                fund1_points.append("📚 **Complex Documents**: You might need help understanding")
            else:
                fund1_points.append("📖 **Clear Documents**: Easy to read and understand")
            
            # Add fund type
            category1 = detect_fund_category(s1, f1)
            if category1 == "Equity":
                fund1_points.append("📈 **Stock Fund**: Higher risk but potential for good returns")
            elif category1 == "Debt":
                fund1_points.append("🏦 **Bond Fund**: Lower risk with steady returns")
            
            for point in fund1_points:
                st.markdown(point)
                st.write("")
        
        with col_b:
            st.write(f"**📊 {uploaded_file_2.name} - Performance & Safety**")
            
            # Focus on performance and safety for Fund 2
            fund2_points = []
            if any("performance" in r.lower() for r in reasons2):
                fund2_points.append("📈 **Track Record**: Shows past performance results")
            else:
                fund2_points.append("❓ **No History**: Can't see how well they've done")
            
            if any("risk" in r.lower() for r in reasons2):
                fund2_points.append("⚠️ **Risk Info**: Explains what could go wrong")
            
            # Check minimum investment
            min_invest = f2.get('minimum_investment', '')
            if min_invest:
                fund2_points.append(f"💵 **Starting Amount**: Need at least {min_invest} to start")
            
            # Fund management style
            strategy_text = s2.get('strategy', '').lower()
            if 'diversified' in strategy_text:
                fund2_points.append("🎯 **Strategy**: Spreads money across different investments")
            elif 'growth' in strategy_text:
                fund2_points.append("🚀 **Strategy**: Focuses on companies that can grow fast")
            
            # Document clarity
            if r2 > 60:
                fund2_points.append("✅ **Easy to Read**: Documents are investor-friendly")
            else:
                fund2_points.append("🤔 **Hard to Read**: Documents use complex language")
            
            for point in fund2_points:
                st.markdown(point)
                st.write("")
        
        # Add personalized recommendation
        st.success("""
        🎯 **Quick Decision Helper:**
        • **Left side** shows costs and how easy it is to get your money back
        • **Right side** shows performance history and investment strategy
        • **Pick the fund** that matches what matters most to you!
        """)
        
        with st.expander("🔍 Technical Analysis (For investment professionals)", expanded=False):
            st.caption("Detailed technical analysis for advanced users. Regular investors can skip this section.")
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"**📊 {uploaded_file.name} - Risk & Compliance Analysis**")
                st.write(f"**Technical Score:** {score1}/8")
                
                tech_points1 = []
                tech_points1.append(f"📊 Document Quality: {r1:.1f}/100 readability")
                tech_points1.append("💰 Cost Structure: Fee transparency analysis")
                tech_points1.append("⚠️ Risk Assessment: Disclosure completeness")
                
                category1 = detect_fund_category(s1, f1)
                if category1 == "Equity":
                    tech_points1.append("📈 Asset Class: Equity-oriented (high volatility)")
                elif category1 == "Debt":
                    tech_points1.append("🏦 Asset Class: Debt-oriented (rate sensitive)")
                
                for point in tech_points1:
                    st.write(f"• {point}")
            
            with col2:
                st.write(f"**📈 {uploaded_file_2.name} - Performance & Strategy Analysis**")
                st.write(f"**Technical Score:** {score2}/8")
                
                tech_points2 = []
                tech_points2.append(f"📚 Readability Index: {r2:.1f} (Flesch Reading Ease)")
                tech_points2.append("📈 Performance Metrics: Historical data analysis")
                tech_points2.append("🎯 Investment Methodology: Strategy evaluation")
                
                if f2.get('benchmark'):
                    tech_points2.append(f"📊 Benchmark: {f2['benchmark']}")
                else:
                    tech_points2.append("📊 Benchmark: Not specified")
                
                for point in tech_points2:
                    st.write(f"• {point}")
        


    except Exception as e:
        show_error_message(f"Comparison failed: {str(e)}")
        st.exception(e)