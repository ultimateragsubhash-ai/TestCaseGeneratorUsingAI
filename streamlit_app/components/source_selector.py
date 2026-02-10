"""
Source Selector Component - Production Ready
Allows users to choose how to provide requirements with real-time API integration.

Supports:
1. Manual Entry - Direct text input
2. Jira - Real API fetch from Atlassian
3. Confluence - Real API fetch from Atlassian  
4. File Upload - Document upload
"""

import streamlit as st
from typing import Tuple, Optional, Dict
import time
from utils.validators import validate_requirements, validate_jira_url, validate_file_upload
from services.storage import LocalStorage
from services.jira_client import create_jira_client_from_env
from services.confluence_client import create_confluence_client_from_env


def render_source_selector(project_id: str) -> Tuple[Optional[str], Optional[Dict]]:
    """
    Render source selection interface with real-time integrations.

    User can choose:
    1. Manual entry - Type requirements
    2. Jira - Fetch from Jira (REAL API)
    3. Confluence - Fetch from Confluence (REAL API)
    4. File upload - Upload document

    Args:
        project_id: Current project ID

    Returns:
        Tuple of (source_type, source_data)
    """
    st.subheader("📂 Step 1: Select Input Source")
    st.caption("Choose how you want to provide requirements")

    # Source selection buttons (4 options now)
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        if st.button(
            "✍️\n**Manual Entry**\n\nType requirements",
            use_container_width=True,
            type="secondary" if st.session_state.get('selected_source') != 'manual' else "primary"
        ):
            st.session_state.selected_source = 'manual'
            st.rerun()

    with col2:
        if st.button(
            "🔗\n**Jira Story**\n\nReal-time fetch",
            use_container_width=True,
            type="secondary" if st.session_state.get('selected_source') != 'jira' else "primary"
        ):
            st.session_state.selected_source = 'jira'
            st.rerun()

    with col3:
        if st.button(
            "📋\n**Confluence**\n\nReal-time fetch",
            use_container_width=True,
            type="secondary" if st.session_state.get('selected_source') != 'confluence' else "primary"
        ):
            st.session_state.selected_source = 'confluence'
            st.rerun()

    with col4:
        if st.button(
            "📤\n**Upload Doc**\n\nPDF, DOCX, TXT",
            use_container_width=True,
            type="secondary" if st.session_state.get('selected_source') != 'upload' else "primary"
        ):
            st.session_state.selected_source = 'upload'
            st.rerun()

    st.divider()

    # Render selected source
    selected_source = st.session_state.get('selected_source')

    if not selected_source:
        st.info("👆 Please select an input source above")
        return None, None

    if selected_source == 'manual':
        return render_manual_entry(project_id)
    elif selected_source == 'jira':
        return render_jira_import(project_id)
    elif selected_source == 'confluence':
        return render_confluence_import(project_id)
    elif selected_source == 'upload':
        return render_file_upload(project_id)

    return None, None


def render_manual_entry(project_id: str) -> Tuple[Optional[str], Optional[Dict]]:
    """Render manual entry form"""
    st.markdown("### ✍️ Manual Entry")

    # Show available project documents
    storage = LocalStorage()
    project_docs = storage.get_documents(project_id=project_id)

    if project_docs:
        with st.expander(f"📚 Available Project Documents ({len(project_docs)})", expanded=True):
            for doc in project_docs:
                icon = "📄" if doc['scope'] == 'project' else "📝"
                st.markdown(f"{icon} **{doc['file_name']}** ({doc['doc_type']}) - {doc['scope']}")
            st.caption("These documents will be used as context during generation")

    # Input form
    title = st.text_input(
        "Story Title *",
        placeholder="e.g., User Login Feature",
        help="Brief, descriptive title for this user story"
    )

    requirements = st.text_area(
        "Requirements / Acceptance Criteria *",
        height=250,
        placeholder="AC1: User can login with valid credentials\nAC2: System shows error for invalid credentials\nAC3: Password must be at least 8 characters",
        help="Provide detailed requirements or acceptance criteria"
    )

    # Validation
    if title and requirements:
        valid_reqs, reqs_error = validate_requirements(requirements)

        if not valid_reqs:
            st.error(reqs_error)
            return None, None

        # Valid input
        return 'manual', {
            'title': title.strip(),
            'requirements': requirements.strip(),
            'source_type': 'manual'
        }

    return None, None


def render_jira_import(project_id: str) -> Tuple[Optional[str], Optional[Dict]]:
    """Render Jira import with REAL API integration"""
    st.markdown("### 🔗 Jira Story Import (Real-Time)")

    # Check if Jira is configured
    try:
        jira_client = create_jira_client_from_env()
        st.success("✅ Jira credentials configured")
    except ValueError as e:
        st.error(f"❌ Jira not configured: {str(e)}")
        with st.expander("🔧 How to configure Jira"):
            st.markdown("""
            Add to `.streamlit/secrets.toml`:
            ```toml
            JIRA_URL = "https://your-company.atlassian.net"
            JIRA_EMAIL = "your-email@company.com"
            JIRA_API_TOKEN = "your-api-token"
            ```
            
            Generate API token: https://id.atlassian.com/manage-profile/security/api-tokens
            """)
        return None, None

    jira_input = st.text_input(
        "Jira Ticket URL or ID *",
        placeholder="PROJ-123 or https://jira.company.com/browse/PROJ-123",
        help="Enter Jira ticket ID or full URL"
    )

    if st.button("🔍 Fetch from Jira", type="primary"):
        if not jira_input:
            st.error("Please enter a Jira URL or ticket ID")
            return None, None

        # Validate
        valid, error = validate_jira_url(jira_input)
        if not valid:
            st.error(error)
            return None, None

        # REAL Jira API fetch
        try:
            with st.spinner(f"Fetching {jira_input} from Jira..."):
                issue = jira_client.fetch_issue(jira_input)

            # Store in session
            st.session_state.jira_fetched = issue

            st.success(f"✅ Fetched Jira issue: {issue['key']}")
            time.sleep(0.5)
            st.rerun()

        except Exception as e:
            st.error(f"❌ Failed to fetch from Jira: {str(e)}")
            return None, None

    # Display fetched data
    if st.session_state.get('jira_fetched'):
        issue = st.session_state.jira_fetched

        st.divider()

        # Show project documents
        storage = LocalStorage()
        project_docs = storage.get_documents(project_id=project_id)

        if project_docs:
            with st.expander(f"📚 Available Project Documents ({len(project_docs)})", expanded=False):
                for doc in project_docs:
                    st.markdown(f"📄 **{doc['file_name']}** ({doc['doc_type']})")

        # Display Jira data
        col1, col2 = st.columns([2, 1])

        with col1:
            st.text_input("Jira Key", value=issue['key'], disabled=True)
            st.text_input("Story Title", value=issue['summary'], disabled=True)

        with col2:
            st.text_input("Status", value=issue['status'], disabled=True)
            st.text_input("Priority", value=issue['priority'], disabled=True)

        st.text_area(
            "Description",
            value=issue['description'],
            height=150,
            disabled=True
        )

        st.text_area(
            "Acceptance Criteria",
            value=issue['acceptance_criteria'],
            height=150,
            disabled=True
        )

        return 'jira', {
            'title': issue['summary'],
            'requirements': f"{issue['description']}\n\nAcceptance Criteria:\n{issue['acceptance_criteria']}",
            'jira_url': jira_input,
            'jira_id': issue['key'],
            'source_type': 'jira'
        }

    return None, None


def render_confluence_import(project_id: str) -> Tuple[Optional[str], Optional[Dict]]:
    """Render Confluence import with REAL API integration"""
    st.markdown("### 📋 Confluence Page Import (Real-Time)")

    # Check if Confluence is configured
    try:
        confluence_client = create_confluence_client_from_env()
        st.success("✅ Confluence credentials configured")
    except ValueError as e:
        st.error(f"❌ Confluence not configured: {str(e)}")
        with st.expander("🔧 How to configure Confluence"):
            st.markdown("""
            Add to `.streamlit/secrets.toml`:
            ```toml
            CONFLUENCE_URL = "https://your-company.atlassian.net/wiki"
            CONFLUENCE_EMAIL = "your-email@company.com"
            CONFLUENCE_API_TOKEN = "your-api-token"
            ```
            
            (Same token as Jira for Atlassian Cloud)
            """)
        return None, None

    confluence_input = st.text_input(
        "Confluence Page ID or URL *",
        placeholder="123456 or https://confluence.company.com/pages/viewpage.action?pageId=123456",
        help="Enter Confluence page ID or full URL"
    )

    if st.button("🔍 Fetch from Confluence", type="primary"):
        if not confluence_input:
            st.error("Please enter a Confluence page ID or URL")
            return None, None

        # REAL Confluence API fetch
        try:
            with st.spinner(f"Fetching page from Confluence..."):
                page = confluence_client.fetch_page(confluence_input)

            # Store in session
            st.session_state.confluence_fetched = page

            st.success(f"✅ Fetched Confluence page: {page['title']}")
            time.sleep(0.5)
            st.rerun()

        except Exception as e:
            st.error(f"❌ Failed to fetch from Confluence: {str(e)}")
            return None, None

    # Display fetched data
    if st.session_state.get('confluence_fetched'):
        page = st.session_state.confluence_fetched

        st.divider()

        # Show project documents
        storage = LocalStorage()
        project_docs = storage.get_documents(project_id=project_id)

        if project_docs:
            with st.expander(f"📚 Available Project Documents ({len(project_docs)})", expanded=False):
                for doc in project_docs:
                    st.markdown(f"📄 **{doc['file_name']}** ({doc['doc_type']})")

        # Display Confluence data
        col1, col2 = st.columns([2, 1])

        with col1:
            st.text_input("Page Title", value=page['title'], disabled=True)

        with col2:
            st.text_input("Space", value=page['space']['name'], disabled=True)

        st.text_area(
            "Content (cleaned text)",
            value=page['content'],
            height=300,
            disabled=True
        )

        st.caption(f"Last updated: {page['updated'][:10] if page.get('updated') else 'N/A'}")

        return 'confluence', {
            'title': page['title'],
            'requirements': page['content'],
            'confluence_url': confluence_input,
            'confluence_id': page['id'],
            'source_type': 'confluence'
        }

    return None, None


def render_file_upload(project_id: str) -> Tuple[Optional[str], Optional[Dict]]:
    """Render file upload form"""
    st.markdown("### 📤 Upload Requirements Document")

    # Show available project documents
    storage = LocalStorage()
    project_docs = storage.get_documents(project_id=project_id)

    if project_docs:
        with st.expander(f"📚 Available Project Documents ({len(project_docs)})", expanded=True):
            for doc in project_docs:
                icon = "📄" if doc['scope'] == 'project' else "📝"
                st.markdown(f"{icon} **{doc['file_name']}** ({doc['doc_type']}) - {doc['scope']}")
            st.caption("These documents will be used as context during generation")

    uploaded_file = st.file_uploader(
        "Upload Requirements Document *",
        type=['pdf', 'docx', 'doc', 'txt', 'md'],
        help="Upload a document containing requirements or acceptance criteria"
    )

    if uploaded_file:
        valid, error = validate_file_upload(uploaded_file)

        if not valid:
            st.error(error)
            return None, None

        # Show file details
        st.success(f"✅ File uploaded: {uploaded_file.name}")
        st.caption(f"Size: {uploaded_file.size / 1024:.1f} KB • Type: {uploaded_file.type}")

        # Generate title from filename
        title = uploaded_file.name.rsplit('.', 1)[0].replace('_', ' ').replace('-', ' ').title()

        # Allow user to edit title
        edited_title = st.text_input("Story Title", value=title, key="upload_title")

        return 'upload', {
            'title': edited_title,
            'uploaded_file': uploaded_file,
            'source_type': 'upload'
        }

    return None, None