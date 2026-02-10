"""
QE Test Case Generator - Main Entry Point
POC Application using Streamlit + RAG Backend
"""

import streamlit as st
from pathlib import Path
import sys
from dotenv import load_dotenv

# Add project root to path for imports
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Load .env file from project root
load_dotenv(project_root / ".env")

from services.storage import LocalStorage
from utils.session import init_session_state
from utils.styles import apply_custom_styles, render_page_header, render_feature_card
from config import config

# Page configuration
st.set_page_config(
    page_title=config.APP_TITLE,
    page_icon=config.APP_ICON,
    layout=config.LAYOUT,
    initial_sidebar_state=config.INITIAL_SIDEBAR_STATE
)

# Initialize session state
init_session_state()

# Apply custom styling
apply_custom_styles()

# Get project stats
storage = LocalStorage()
projects = storage.get_projects()
total_stories = len(storage.get_stories())
total_docs = len(storage.get_documents())

# Calculate total test cases across all stories
total_test_cases = 0
for story in storage.get_stories():
    total_test_cases += len(storage.get_test_cases(story['id']))

# ==================== HEADER ====================
st.markdown("""
<div style="text-align: center; padding: 2rem 0;">
    <h1 style="
        font-size: 3.5rem;
        font-weight: 800;
        background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 50%, #a855f7 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        margin-bottom: 0.5rem;
        letter-spacing: -0.02em;
    ">🧪 QE Test Case Generator</h1>
    <p style="
        color: #64748b;
        font-size: 1.25rem;
        font-weight: 400;
        margin: 0;
    ">AI-Powered Test Case Generation using RAG Technology</p>
</div>
""", unsafe_allow_html=True)

st.divider()

# ==================== METRICS ====================
st.markdown("""
<style>
.metric-container {
    background: linear-gradient(135deg, rgba(99, 102, 241, 0.05) 0%, rgba(139, 92, 246, 0.05) 100%);
    border: 1px solid rgba(99, 102, 241, 0.15);
    border-radius: 16px;
    padding: 1.5rem;
    text-align: center;
    transition: all 0.3s ease;
}
.metric-container:hover {
    transform: translateY(-4px);
    box-shadow: 0 12px 30px rgba(99, 102, 241, 0.15);
    border-color: rgba(99, 102, 241, 0.3);
}
.metric-icon {
    font-size: 2.5rem;
    margin-bottom: 0.5rem;
}
.metric-value {
    font-size: 2.5rem;
    font-weight: 700;
    background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}
.metric-label {
    color: #64748b;
    font-size: 0.95rem;
    font-weight: 500;
    margin-top: 0.25rem;
}
</style>
""", unsafe_allow_html=True)

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown(f"""
    <div class="metric-container">
        <div class="metric-icon">📁</div>
        <div class="metric-value">{len(projects)}</div>
        <div class="metric-label">Projects</div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <div class="metric-container">
        <div class="metric-icon">📝</div>
        <div class="metric-value">{total_stories}</div>
        <div class="metric-label">Stories</div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown(f"""
    <div class="metric-container">
        <div class="metric-icon">📚</div>
        <div class="metric-value">{total_docs}</div>
        <div class="metric-label">Documents</div>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown(f"""
    <div class="metric-container">
        <div class="metric-icon">🧪</div>
        <div class="metric-value">{total_test_cases}</div>
        <div class="metric-label">Test Cases</div>
    </div>
    """, unsafe_allow_html=True)

st.divider()

# ==================== WORKFLOW ====================
st.markdown("""
<h2 style="
    text-align: center;
    font-weight: 600;
    color: #1e293b;
    margin-bottom: 1.5rem;
">🚀 Getting Started</h2>

<div style="
    display: flex;
    justify-content: center;
    align-items: center;
    gap: 1rem;
    margin-bottom: 2rem;
    flex-wrap: wrap;
">
    <div style="
        background: linear-gradient(135deg, #6366f1, #8b5cf6);
        color: white;
        padding: 0.5rem 1.25rem;
        border-radius: 25px;
        font-weight: 600;
        font-size: 0.9rem;
    ">1. Projects</div>
    <span style="color: #cbd5e1; font-size: 1.5rem;">→</span>
    <div style="
        background: linear-gradient(135deg, #8b5cf6, #a855f7);
        color: white;
        padding: 0.5rem 1.25rem;
        border-radius: 25px;
        font-weight: 600;
        font-size: 0.9rem;
    ">2. Stories</div>
    <span style="color: #cbd5e1; font-size: 1.5rem;">→</span>
    <div style="
        background: linear-gradient(135deg, #a855f7, #c084fc);
        color: white;
        padding: 0.5rem 1.25rem;
        border-radius: 25px;
        font-weight: 600;
        font-size: 0.9rem;
    ">3. Generate</div>
    <span style="color: #cbd5e1; font-size: 1.5rem;">→</span>
    <div style="
        background: linear-gradient(135deg, #c084fc, #e879f9);
        color: white;
        padding: 0.5rem 1.25rem;
        border-radius: 25px;
        font-weight: 600;
        font-size: 0.9rem;
    ">4. Dashboard</div>
</div>
""", unsafe_allow_html=True)

# Feature cards
col1, col2 = st.columns(2)

with col1:
    st.markdown("""
    <div style="
        background: white;
        border-radius: 16px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        box-shadow: 0 4px 20px rgba(99, 102, 241, 0.08);
        border: 1px solid rgba(99, 102, 241, 0.1);
        transition: all 0.3s ease;
    ">
        <div style="display: flex; align-items: center; margin-bottom: 0.75rem;">
            <span style="
                font-size: 2rem;
                margin-right: 0.75rem;
                background: linear-gradient(135deg, #6366f1, #8b5cf6);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
            ">📁</span>
            <h3 style="margin: 0; font-weight: 600; color: #1e293b;">Create Project</h3>
        </div>
        <p style="color: #64748b; font-size: 0.9rem; margin: 0; line-height: 1.6;">
            Organize your testing efforts by creating projects. Each project contains multiple user stories and test cases.
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("""
    <div style="
        background: white;
        border-radius: 16px;
        padding: 1.5rem;
        box-shadow: 0 4px 20px rgba(99, 102, 241, 0.08);
        border: 1px solid rgba(99, 102, 241, 0.1);
        transition: all 0.3s ease;
    ">
        <div style="display: flex; align-items: center; margin-bottom: 0.75rem;">
            <span style="
                font-size: 2rem;
                margin-right: 0.75rem;
                background: linear-gradient(135deg, #a855f7, #c084fc);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
            ">🚀</span>
            <h3 style="margin: 0; font-weight: 600; color: #1e293b;">Generate Tests</h3>
        </div>
        <p style="color: #64748b; font-size: 0.9rem; margin: 0; line-height: 1.6;">
            Use AI with RAG to generate comprehensive test cases. Positive, negative, boundary, and security tests.
        </p>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div style="
        background: white;
        border-radius: 16px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        box-shadow: 0 4px 20px rgba(99, 102, 241, 0.08);
        border: 1px solid rgba(99, 102, 241, 0.1);
        transition: all 0.3s ease;
    ">
        <div style="display: flex; align-items: center; margin-bottom: 0.75rem;">
            <span style="
                font-size: 2rem;
                margin-right: 0.75rem;
                background: linear-gradient(135deg, #8b5cf6, #a855f7);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
            ">📝</span>
            <h3 style="margin: 0; font-weight: 600; color: #1e293b;">Add Stories</h3>
        </div>
        <p style="color: #64748b; font-size: 0.9rem; margin: 0; line-height: 1.6;">
            Create stories from multiple sources: Manual entry, Jira, Confluence, or document uploads. Combine them all!
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("""
    <div style="
        background: white;
        border-radius: 16px;
        padding: 1.5rem;
        box-shadow: 0 4px 20px rgba(99, 102, 241, 0.08);
        border: 1px solid rgba(99, 102, 241, 0.1);
        transition: all 0.3s ease;
    ">
        <div style="display: flex; align-items: center; margin-bottom: 0.75rem;">
            <span style="
                font-size: 2rem;
                margin-right: 0.75rem;
                background: linear-gradient(135deg, #c084fc, #e879f9);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
            ">📊</span>
            <h3 style="margin: 0; font-weight: 600; color: #1e293b;">Review & Export</h3>
        </div>
        <p style="color: #64748b; font-size: 0.9rem; margin: 0; line-height: 1.6;">
            Review generated test cases, edit as needed, approve, and export to TestRail or other formats.
        </p>
    </div>
    """, unsafe_allow_html=True)

st.divider()

# ==================== QUICK ACTIONS ====================
st.markdown("""
<h2 style="
    text-align: center;
    font-weight: 600;
    color: #1e293b;
    margin-bottom: 1.5rem;
">⚡ Quick Actions</h2>
""", unsafe_allow_html=True)

col1, col2, col3 = st.columns(3)

with col1:
    if st.button("➕ Create New Project", use_container_width=True, type="primary"):
        st.switch_page("pages/1_Projects.py")

with col2:
    if projects and st.button("📝 Add User Story", use_container_width=True, type="primary"):
        st.switch_page("pages/2_Stories.py")
    elif not projects:
        st.button("📝 Add User Story", use_container_width=True, disabled=True)
        st.caption("Create a project first")

with col3:
    if total_stories > 0 and st.button("🚀 Generate Tests", use_container_width=True, type="primary"):
        st.switch_page("pages/3_Generate.py")
    elif total_stories == 0:
        st.button("🚀 Generate Tests", use_container_width=True, disabled=True)
        st.caption("Add stories first")

st.divider()

# ==================== INTEGRATIONS ====================
st.markdown("""
<h2 style="
    text-align: center;
    font-weight: 600;
    color: #1e293b;
    margin-bottom: 1.5rem;
">🔌 Integrations</h2>
""", unsafe_allow_html=True)

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown("""
    <div style="text-align: center; padding: 1rem;">
        <div style="font-size: 2.5rem; margin-bottom: 0.5rem;">🔗</div>
        <div style="font-weight: 600; color: #1e293b;">Jira</div>
        <div style="font-size: 0.8rem; color: #64748b;">Real-time API</div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div style="text-align: center; padding: 1rem;">
        <div style="font-size: 2.5rem; margin-bottom: 0.5rem;">📄</div>
        <div style="font-weight: 600; color: #1e293b;">Confluence</div>
        <div style="font-size: 0.8rem; color: #64748b;">Real-time API</div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown("""
    <div style="text-align: center; padding: 1rem;">
        <div style="font-size: 2.5rem; margin-bottom: 0.5rem;">🤖</div>
        <div style="font-weight: 600; color: #1e293b;">OpenAI</div>
        <div style="font-size: 0.8rem; color: #64748b;">GPT-4 Turbo</div>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown("""
    <div style="text-align: center; padding: 1rem;">
        <div style="font-size: 2.5rem; margin-bottom: 0.5rem;">🔍</div>
        <div style="font-weight: 600; color: #1e293b;">Pinecone</div>
        <div style="font-size: 0.8rem; color: #64748b;">Vector Search</div>
    </div>
    """, unsafe_allow_html=True)

st.divider()

# ==================== SYSTEM INFO ====================
with st.expander("ℹ️ System Information", expanded=False):
    col1, col2 = st.columns(2)

    with col1:
        st.markdown(f"""
        **Application:**
        - Version: {config.APP_VERSION}
        - Storage: Local JSON (POC)

        **Capabilities:**
        - ✅ RAG-enhanced test generation
        - ✅ Multi-source requirements
        - ✅ Edit/Add test cases
        - ✅ Approval workflow
        """)

    with col2:
        st.markdown("""
        **Supported Inputs:**
        - ✍️ Manual entry
        - 🔗 Jira import (Real API)
        - 📄 Confluence import (Real API)
        - 📤 File upload (PDF, DOCX, TXT, MD)

        **AI Models:**
        - GPT-4 Turbo (recommended)
        - GPT-4o
        - GPT-3.5 Turbo
        """)

# ==================== FOOTER ====================
st.markdown("""
<div style="
    text-align: center;
    padding: 2rem 0;
    color: #94a3b8;
    font-size: 0.85rem;
">
    🧪 QE Test Case Generator POC • Built with Streamlit + RAG<br>
    <span style="font-size: 0.75rem;">For Internal Use Only</span>
</div>
""", unsafe_allow_html=True)
