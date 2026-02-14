"""
Clean Professional UI Styling for QE Test Case Generator
Simple, reliable styling that works with Streamlit's defaults.
"""

import streamlit as st


def apply_custom_styles():
    """Apply clean, professional CSS styling."""
    
    st.markdown("""
<style>
/* ==================== FONTS ==================== */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

/* ==================== BASE ==================== */
.stApp {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}

/* ==================== SIDEBAR ==================== */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #1e3a5f 0%, #2d4a6f 100%);
}

section[data-testid="stSidebar"] * {
    color: white !important;
}

[data-testid="stSidebarNav"] a {
    color: white !important;
    padding: 12px 16px;
    margin: 4px 8px;
    border-radius: 8px;
    transition: background 0.2s ease;
}

[data-testid="stSidebarNav"] a:hover {
    background: rgba(255, 255, 255, 0.1);
}

[data-testid="stSidebarNav"] a[aria-current="page"] {
    background: rgba(255, 255, 255, 0.2);
}

/* ==================== BUTTONS ==================== */
.stButton > button[kind="primary"],
.stButton > button[data-testid="baseButton-primary"] {
    background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
    color: white;
    border: none;
    border-radius: 8px;
    font-weight: 600;
    padding: 10px 20px;
    transition: all 0.2s ease;
}

.stButton > button[kind="primary"]:hover,
.stButton > button[data-testid="baseButton-primary"]:hover {
    transform: translateY(-1px);
    box-shadow: 0 4px 12px rgba(59, 130, 246, 0.3);
}

.stButton > button[kind="secondary"],
.stButton > button[data-testid="baseButton-secondary"] {
    border-radius: 8px;
    font-weight: 500;
}

/* ==================== METRICS ==================== */
[data-testid="stMetric"] {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 20px;
}

[data-testid="stMetricValue"] {
    color: #1e3a5f;
    font-weight: 700;
}

/* ==================== CONTAINERS ==================== */
[data-testid="stVerticalBlock"] > [data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: 12px;
    border-color: #e2e8f0;
}

/* ==================== EXPANDER ==================== */
[data-testid="stExpander"] {
    border-radius: 8px;
    border-color: #e2e8f0;
}

/* ==================== TABS ==================== */
.stTabs [data-baseweb="tab-list"] {
    gap: 4px;
}

.stTabs [data-baseweb="tab"] {
    border-radius: 8px;
    font-weight: 500;
}

.stTabs [aria-selected="true"] {
    background: #3b82f6;
    color: white;
}

/* ==================== INPUTS ==================== */
.stTextInput > div > div > input,
.stTextArea > div > div > textarea {
    border-radius: 8px;
}

.stSelectbox > div > div {
    border-radius: 8px;
}

/* ==================== ALERTS ==================== */
.stSuccess, .stWarning, .stError, .stInfo {
    border-radius: 8px;
}

/* ==================== DIVIDER ==================== */
hr {
    border-color: #e2e8f0;
}

/* ==================== SCROLLBAR ==================== */
::-webkit-scrollbar {
    width: 8px;
    height: 8px;
}

::-webkit-scrollbar-track {
    background: #f1f5f9;
}

::-webkit-scrollbar-thumb {
    background: #cbd5e1;
    border-radius: 4px;
}

::-webkit-scrollbar-thumb:hover {
    background: #94a3b8;
}
</style>
    """, unsafe_allow_html=True)
