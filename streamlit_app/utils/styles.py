"""
Custom Styling for QE Test Case Generator
Modern, attractive UI with consistent design across all pages.
"""

import streamlit as st


def apply_custom_styles():
    """Apply custom CSS styling to the Streamlit app."""
    
    st.markdown("""
    <style>
    /* ==================== IMPORTS ==================== */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');
    
    /* ==================== ROOT VARIABLES ==================== */
    :root {
        --primary-gradient: linear-gradient(135deg, #6366f1 0%, #8b5cf6 50%, #a855f7 100%);
        --secondary-gradient: linear-gradient(135deg, #3b82f6 0%, #06b6d4 100%);
        --success-gradient: linear-gradient(135deg, #10b981 0%, #34d399 100%);
        --warning-gradient: linear-gradient(135deg, #f59e0b 0%, #fbbf24 100%);
        --danger-gradient: linear-gradient(135deg, #ef4444 0%, #f87171 100%);
        
        --card-bg: rgba(255, 255, 255, 0.7);
        --card-border: rgba(99, 102, 241, 0.2);
        --card-shadow: 0 4px 20px rgba(99, 102, 241, 0.1);
        --card-hover-shadow: 0 8px 30px rgba(99, 102, 241, 0.2);
        
        --text-primary: #1e293b;
        --text-secondary: #64748b;
        --text-muted: #94a3b8;
        
        --border-radius: 12px;
        --border-radius-lg: 16px;
        --transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    /* ==================== GLOBAL STYLES ==================== */
    .stApp {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }
    
    /* ==================== SIDEBAR STYLING ==================== */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1e1b4b 0%, #312e81 50%, #3730a3 100%);
    }
    
    [data-testid="stSidebar"] * {
        color: #ffffff !important;
    }
    
    [data-testid="stSidebar"] .stMarkdown,
    [data-testid="stSidebar"] .stMarkdown p,
    [data-testid="stSidebar"] .stMarkdown span {
        color: #ffffff !important;
    }
    
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
        color: #ffffff !important;
    }
    
    [data-testid="stSidebar"] .stSelectbox label,
    [data-testid="stSidebar"] .stRadio label,
    [data-testid="stSidebar"] label {
        color: #ffffff !important;
    }
    
    /* Sidebar navigation links */
    [data-testid="stSidebarNav"] {
        padding-top: 1rem;
    }
    
    [data-testid="stSidebarNav"] li {
        margin-bottom: 0.25rem;
    }
    
    [data-testid="stSidebarNav"] a,
    [data-testid="stSidebarNav"] a span,
    [data-testid="stSidebarNav"] span {
        color: #ffffff !important;
        font-weight: 500;
        font-size: 1rem;
    }
    
    [data-testid="stSidebarNav"] a {
        padding: 0.75rem 1rem;
        border-radius: 8px;
        transition: var(--transition);
        display: block;
    }
    
    [data-testid="stSidebarNav"] a:hover {
        background: rgba(255, 255, 255, 0.2);
        color: #fff !important;
    }
    
    [data-testid="stSidebarNav"] a[aria-current="page"] {
        background: rgba(255, 255, 255, 0.25);
        color: #fff !important;
        font-weight: 700;
    }
    
    /* Sidebar header/logo */
    [data-testid="stSidebarHeader"] {
        color: #ffffff !important;
    }
    
    /* ==================== HEADERS ==================== */
    h1 {
        font-weight: 700 !important;
        letter-spacing: -0.02em;
    }
    
    h2, h3 {
        font-weight: 600 !important;
        letter-spacing: -0.01em;
    }
    
    /* ==================== BUTTONS ==================== */
    .stButton > button {
        border-radius: 10px;
        font-weight: 500;
        padding: 0.5rem 1.5rem;
        transition: var(--transition);
        border: none;
    }
    
    .stButton > button[kind="primary"] {
        background: var(--primary-gradient);
        color: white;
        box-shadow: 0 4px 15px rgba(99, 102, 241, 0.3);
    }
    
    .stButton > button[kind="primary"]:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(99, 102, 241, 0.4);
    }
    
    .stButton > button[kind="secondary"] {
        background: rgba(99, 102, 241, 0.1);
        color: #6366f1;
        border: 1px solid rgba(99, 102, 241, 0.3);
    }
    
    .stButton > button[kind="secondary"]:hover {
        background: rgba(99, 102, 241, 0.2);
        border-color: rgba(99, 102, 241, 0.5);
    }
    
    /* ==================== METRICS ==================== */
    [data-testid="stMetric"] {
        background: var(--card-bg);
        padding: 1.25rem;
        border-radius: var(--border-radius);
        border: 1px solid var(--card-border);
        box-shadow: var(--card-shadow);
        transition: var(--transition);
    }
    
    [data-testid="stMetric"]:hover {
        box-shadow: var(--card-hover-shadow);
        transform: translateY(-2px);
    }
    
    [data-testid="stMetricLabel"] {
        font-weight: 500;
        color: var(--text-secondary);
    }
    
    [data-testid="stMetricValue"] {
        font-weight: 700;
        font-size: 2rem !important;
        background: var(--primary-gradient);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }
    
    /* ==================== EXPANDERS ==================== */
    .streamlit-expanderHeader {
        font-weight: 600;
        font-size: 1rem;
        border-radius: var(--border-radius);
        background: linear-gradient(135deg, rgba(99, 102, 241, 0.05) 0%, rgba(139, 92, 246, 0.05) 100%);
        border: 1px solid var(--card-border);
    }
    
    .streamlit-expanderHeader:hover {
        background: linear-gradient(135deg, rgba(99, 102, 241, 0.1) 0%, rgba(139, 92, 246, 0.1) 100%);
    }
    
    /* ==================== CONTAINERS ==================== */
    [data-testid="stVerticalBlock"] > [data-testid="stVerticalBlockBorderWrapper"] {
        border-radius: var(--border-radius);
        border: 1px solid var(--card-border);
        background: var(--card-bg);
        box-shadow: var(--card-shadow);
        transition: var(--transition);
    }
    
    [data-testid="stVerticalBlock"] > [data-testid="stVerticalBlockBorderWrapper"]:hover {
        box-shadow: var(--card-hover-shadow);
    }
    
    /* ==================== INPUTS ==================== */
    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea,
    .stSelectbox > div > div > div {
        border-radius: 10px;
        border: 1px solid #e2e8f0;
        transition: var(--transition);
    }
    
    .stTextInput > div > div > input:focus,
    .stTextArea > div > div > textarea:focus {
        border-color: #6366f1;
        box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.1);
    }
    
    /* ==================== DATAFRAME ==================== */
    .stDataFrame {
        border-radius: var(--border-radius);
        overflow: hidden;
        box-shadow: var(--card-shadow);
    }
    
    /* ==================== TABS ==================== */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background: transparent;
    }
    
    .stTabs [data-baseweb="tab"] {
        border-radius: 10px;
        padding: 0.5rem 1rem;
        font-weight: 500;
        transition: var(--transition);
    }
    
    .stTabs [data-baseweb="tab"]:hover {
        background: rgba(99, 102, 241, 0.1);
    }
    
    .stTabs [aria-selected="true"] {
        background: var(--primary-gradient) !important;
        color: white !important;
    }
    
    /* ==================== SUCCESS/WARNING/ERROR ==================== */
    .stSuccess {
        background: linear-gradient(135deg, rgba(16, 185, 129, 0.1) 0%, rgba(52, 211, 153, 0.1) 100%);
        border: 1px solid rgba(16, 185, 129, 0.3);
        border-radius: var(--border-radius);
    }
    
    .stWarning {
        background: linear-gradient(135deg, rgba(245, 158, 11, 0.1) 0%, rgba(251, 191, 36, 0.1) 100%);
        border: 1px solid rgba(245, 158, 11, 0.3);
        border-radius: var(--border-radius);
    }
    
    .stError {
        background: linear-gradient(135deg, rgba(239, 68, 68, 0.1) 0%, rgba(248, 113, 113, 0.1) 100%);
        border: 1px solid rgba(239, 68, 68, 0.3);
        border-radius: var(--border-radius);
    }
    
    .stInfo {
        background: linear-gradient(135deg, rgba(59, 130, 246, 0.1) 0%, rgba(6, 182, 212, 0.1) 100%);
        border: 1px solid rgba(59, 130, 246, 0.3);
        border-radius: var(--border-radius);
    }
    
    /* ==================== DIVIDER ==================== */
    hr {
        border: none;
        height: 1px;
        background: linear-gradient(90deg, transparent, var(--card-border), transparent);
        margin: 1.5rem 0;
    }
    
    /* ==================== CUSTOM CLASSES ==================== */
    .gradient-text {
        background: var(--primary-gradient);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }
    
    .card-elevated {
        background: var(--card-bg);
        border: 1px solid var(--card-border);
        border-radius: var(--border-radius-lg);
        padding: 1.5rem;
        box-shadow: var(--card-shadow);
        transition: var(--transition);
    }
    
    .card-elevated:hover {
        box-shadow: var(--card-hover-shadow);
        transform: translateY(-2px);
    }
    
    .badge {
        display: inline-block;
        padding: 0.25rem 0.75rem;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    
    .badge-primary {
        background: var(--primary-gradient);
        color: white;
    }
    
    .badge-success {
        background: var(--success-gradient);
        color: white;
    }
    
    .badge-warning {
        background: var(--warning-gradient);
        color: white;
    }
    
    .badge-danger {
        background: var(--danger-gradient);
        color: white;
    }
    
    /* ==================== ANIMATIONS ==================== */
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(10px); }
        to { opacity: 1; transform: translateY(0); }
    }
    
    .animate-fade-in {
        animation: fadeIn 0.5s ease-out;
    }
    
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.7; }
    }
    
    .animate-pulse {
        animation: pulse 2s ease-in-out infinite;
    }
    
    /* ==================== SCROLLBAR ==================== */
    ::-webkit-scrollbar {
        width: 8px;
        height: 8px;
    }
    
    ::-webkit-scrollbar-track {
        background: #f1f5f9;
        border-radius: 4px;
    }
    
    ::-webkit-scrollbar-thumb {
        background: linear-gradient(135deg, #6366f1, #8b5cf6);
        border-radius: 4px;
    }
    
    ::-webkit-scrollbar-thumb:hover {
        background: linear-gradient(135deg, #4f46e5, #7c3aed);
    }
    
    /* ==================== FILE UPLOADER ==================== */
    [data-testid="stFileUploader"] {
        border: 2px dashed var(--card-border);
        border-radius: var(--border-radius);
        padding: 1rem;
        transition: var(--transition);
    }
    
    [data-testid="stFileUploader"]:hover {
        border-color: #6366f1;
        background: rgba(99, 102, 241, 0.02);
    }
    
    /* ==================== DIALOG ==================== */
    [data-testid="stModal"] > div {
        border-radius: var(--border-radius-lg);
        box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.25);
    }
    </style>
    """, unsafe_allow_html=True)


def render_page_header(title: str, subtitle: str = "", icon: str = ""):
    """Render a styled page header."""
    if icon:
        title = f"{icon} {title}"
    
    st.markdown(f"""
    <div style="margin-bottom: 1.5rem;">
        <h1 style="
            font-size: 2.5rem;
            font-weight: 700;
            background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 50%, #a855f7 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            margin-bottom: 0.5rem;
        ">{title}</h1>
        <p style="
            color: #64748b;
            font-size: 1.1rem;
            margin: 0;
        ">{subtitle}</p>
    </div>
    """, unsafe_allow_html=True)


def render_stat_card(icon: str, label: str, value: str, color: str = "primary"):
    """Render a styled statistics card."""
    gradients = {
        "primary": "linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%)",
        "success": "linear-gradient(135deg, #10b981 0%, #34d399 100%)",
        "warning": "linear-gradient(135deg, #f59e0b 0%, #fbbf24 100%)",
        "danger": "linear-gradient(135deg, #ef4444 0%, #f87171 100%)",
        "info": "linear-gradient(135deg, #3b82f6 0%, #06b6d4 100%)",
    }
    
    gradient = gradients.get(color, gradients["primary"])
    
    st.markdown(f"""
    <div style="
        background: white;
        border-radius: 16px;
        padding: 1.5rem;
        box-shadow: 0 4px 20px rgba(99, 102, 241, 0.1);
        border: 1px solid rgba(99, 102, 241, 0.1);
        transition: all 0.3s ease;
    ">
        <div style="font-size: 2rem; margin-bottom: 0.5rem;">{icon}</div>
        <div style="
            font-size: 2rem;
            font-weight: 700;
            background: {gradient};
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        ">{value}</div>
        <div style="
            color: #64748b;
            font-size: 0.9rem;
            font-weight: 500;
        ">{label}</div>
    </div>
    """, unsafe_allow_html=True)


def render_feature_card(icon: str, title: str, description: str, status: str = ""):
    """Render a styled feature card."""
    status_html = ""
    if status:
        status_colors = {
            "active": ("#10b981", "Active"),
            "pending": ("#f59e0b", "Pending"),
            "disabled": ("#94a3b8", "Disabled"),
        }
        color, label = status_colors.get(status, ("#6366f1", status))
        status_html = f"""
        <span style="
            display: inline-block;
            padding: 0.25rem 0.75rem;
            background: {color}20;
            color: {color};
            border-radius: 20px;
            font-size: 0.7rem;
            font-weight: 600;
            text-transform: uppercase;
            margin-left: 0.5rem;
        ">{label}</span>
        """
    
    st.markdown(f"""
    <div style="
        background: white;
        border-radius: 16px;
        padding: 1.5rem;
        box-shadow: 0 4px 20px rgba(99, 102, 241, 0.08);
        border: 1px solid rgba(99, 102, 241, 0.1);
        transition: all 0.3s ease;
        height: 100%;
    ">
        <div style="display: flex; align-items: center; margin-bottom: 0.75rem;">
            <span style="font-size: 1.5rem; margin-right: 0.5rem;">{icon}</span>
            <h3 style="margin: 0; font-weight: 600; font-size: 1.1rem;">{title}</h3>
            {status_html}
        </div>
        <p style="color: #64748b; font-size: 0.9rem; margin: 0; line-height: 1.5;">{description}</p>
    </div>
    """, unsafe_allow_html=True)
