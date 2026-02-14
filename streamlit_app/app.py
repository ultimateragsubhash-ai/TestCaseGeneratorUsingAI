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
from utils.styles import apply_custom_styles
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
approved_tests = 0
for story in storage.get_stories():
    tests = storage.get_test_cases(story['id'])
    total_test_cases += len(tests)
    approved_tests += len([t for t in tests if t.get('approval_status') == 'approved'])

# ==================== HERO SECTION ====================
st.markdown("# 🧪 QE Test Case Generator")
st.markdown("#### *AI-Powered Test Generation with RAG Technology*")

# Tech stack badges
cols = st.columns(6)
with cols[0]:
    st.info("🔗 Jira")
with cols[1]:
    st.info("📄 Confluence") 
with cols[2]:
    st.info("🤖  LLM")
with cols[3]:
    st.info("🔍 Pinecone")
with cols[4]:
    st.info("📊 RAG")
with cols[5]:
    st.info("📤 Export")

st.divider()

# ==================== LIVE STATS ====================
st.markdown("### 📊 Live Dashboard")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("📁 Projects", len(projects))

with col2:
    st.metric("📝 Stories", total_stories)

with col3:
    st.metric("🧪 Test Cases", total_test_cases)

with col4:
    approval_rate = f"{(approved_tests/total_test_cases*100):.0f}%" if total_test_cases > 0 else "0%"
    st.metric("✅ Approved", approval_rate)

st.divider()

# ==================== WORKFLOW ====================
st.markdown("### 🚀 Get Started")

col1, col2, col3, col4 = st.columns(4)

with col1:
    with st.container(border=True):
        st.markdown("#### 1️⃣ Projects")
        st.caption("Create and organize testing projects")
        if st.button("Open Projects →", key="nav1", use_container_width=True, type="primary"):
            st.switch_page("pages/1_Projects.py")

with col2:
    with st.container(border=True):
        st.markdown("#### 2️⃣ Stories")
        st.caption("Import from Jira, Confluence, files")
        btn_disabled = len(projects) == 0
        if st.button("Open Stories →", key="nav2", use_container_width=True, type="primary", disabled=btn_disabled):
            st.switch_page("pages/2_Stories.py")
        if btn_disabled:
            st.caption("⚠️ Create project first")

with col3:
    with st.container(border=True):
        st.markdown("#### 3️⃣ Generate")
        st.caption("AI creates test cases with RAG")
        btn_disabled = total_stories == 0
        if st.button("Open Generate →", key="nav3", use_container_width=True, type="primary", disabled=btn_disabled):
            st.switch_page("pages/3_Generate.py")
        if btn_disabled:
            st.caption("⚠️ Add stories first")

with col4:
    with st.container(border=True):
        st.markdown("#### 4️⃣ Dashboard")
        st.caption("Review and export test cases")
        if st.button("Open Dashboard →", key="nav4", use_container_width=True, type="primary"):
            st.switch_page("pages/4_Dashboard.py")

st.divider()

# ==================== FEATURES ====================
st.markdown("### ✨ Key Features")

col1, col2, col3 = st.columns(3)

with col1:
    with st.container(border=True):
        st.markdown("##### 🔗 Jira Integration")
        st.write("Real-time API connection to import user stories, requirements, and acceptance criteria directly from Jira.")
        st.success("Active", icon="✅")
    
    with st.container(border=True):
        st.markdown("##### 📄 Confluence Sync")
        st.write("Import documentation pages from Confluence. Perfect for specs, requirements wikis, and design docs.")
        st.success("Active", icon="✅")

with col2:
    with st.container(border=True):
        st.markdown("##### 🤖 GPT-4 Models")
        st.write("Powered by OpenAI's latest models. Generates comprehensive positive, negative, boundary & security tests.")
        st.success("Active", icon="✅")
    
    with st.container(border=True):
        st.markdown("##### 🔍 RAG Pipeline")
        st.write("Retrieval-Augmented Generation with Pinecone. Context-aware generation using your domain knowledge.")
        st.success("Active", icon="✅")

with col3:
    with st.container(border=True):
        st.markdown("##### 📤 Document Upload")
        st.write("Upload PDF, DOCX, TXT, or Markdown. AI extracts requirements using advanced document parsing.")
        st.success("Active", icon="✅")
    
    with st.container(border=True):
        st.markdown("##### 📊 Export Options")
        st.write("Export to Excel with formatted tables, CSV for data analysis, or copy to clipboard.")
        st.info("Active", icon="✅")

st.divider()

# ==================== TECH STACK ====================
st.markdown("### 🔧 Technology Stack")

col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    with st.container(border=True):
        st.markdown("##### 🎯 Streamlit")
        st.caption("Frontend Framework")

with col2:
    with st.container(border=True):
        st.markdown("##### ⚡ FastAPI")
        st.caption("Backend API")

with col3:
    with st.container(border=True):
        st.markdown("##### 🧠 OpenAI")
        st.caption("LLM Engine")

with col4:
    with st.container(border=True):
        st.markdown("##### 🌲 Pinecone")
        st.caption("Vector Database")

with col5:
    with st.container(border=True):
        st.markdown("##### 📚 Docling")
        st.caption("Document Parser")

st.divider()

# ==================== SYSTEM INFO ====================
with st.expander("ℹ️ System Information"):
    col1, col2 = st.columns(2)

    with col1:
        st.markdown(f"""
        **Application Info:**
        - Version: `{config.APP_VERSION}`
        - Storage: Local JSON (POC)
        - Status: Development

        **Capabilities:**
        - ✅ RAG-enhanced test generation
        - ✅ Multi-source requirements
        - ✅ Edit/Add/Delete test cases
        - ✅ Approval workflow
        - ✅ Excel/CSV export with formatting
        """)

    with col2:
        st.markdown("""
        **Supported Inputs:**
        - ✍️ Manual entry
        - 🔗 Jira import (Real API)
        - 📄 Confluence import (Real API)
        - 📤 File upload (PDF, DOCX, TXT, MD)

        **Available AI Models:**
        - GPT-4 Turbo (recommended)
        - GPT-4o / GPT-4o Mini
        - GPT-3.5 Turbo
        - o1-preview / o1-mini
        """)

# ==================== FOOTER ====================
st.divider()
col1, col2, col3 = st.columns([1, 2, 1])
with col2:
    st.caption("🧪 **QE Test Case Generator** • POC v1.0 • Built with ❤️")
