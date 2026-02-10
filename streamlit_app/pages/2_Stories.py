"""
Stories Page
Manage user stories within a project - create from MULTIPLE sources at once:
- Manual Entry (optional)
- Jira Import (optional)
- Confluence Import (optional)
- Document Upload (optional)

All sources are combined into a single comprehensive story.
"""

import streamlit as st
import sys
from pathlib import Path
import time
import logging
import tempfile
from dotenv import load_dotenv

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# Load .env file
load_dotenv(project_root / ".env")

from services.storage import LocalStorage
from services.jira_client import create_jira_client_from_env
from services.confluence_client import create_confluence_client_from_env
from utils.session import init_session_state, get_current_project, set_current_project, set_current_story
from utils.validators import validate_story_title
from utils.styles import apply_custom_styles

# Setup logger
logger = logging.getLogger(__name__)

# Page config
st.set_page_config(page_title="Stories", page_icon="📝", layout="wide")

# Initialize
init_session_state()
storage = LocalStorage()

# Apply custom styling
apply_custom_styles()


# ==================== HELPER FUNCTIONS ====================

def delete_story(story_id: str, story_title: str):
    """Delete a story with confirmation using dialog."""
    @st.dialog(f"Delete Story: {story_title}")
    def confirm_delete():
        st.warning("⚠️ **Warning: This action cannot be undone!**")
        st.write("")
        st.write("This will permanently delete:")
        st.write("- The story and all its requirements")
        st.write("- All test cases for this story")
        st.write("")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("✅ Yes, Delete", type="primary", use_container_width=True):
                success = storage.delete_story(story_id)
                if success:
                    st.success(f"✅ Story '{story_title}' deleted!")
                    time.sleep(0.5)
                    st.rerun()
                else:
                    st.error("❌ Failed to delete story")
        
        with col2:
            if st.button("❌ Cancel", use_container_width=True):
                st.rerun()
    
    confirm_delete()


def parse_story_sources(requirements: str) -> dict:
    """Parse the combined requirements text into separate sources."""
    sources = {
        'manual': '',
        'jira': '',
        'confluence': '',
        'documents': []
    }
    
    # Split by section dividers
    sections = requirements.split('\n\n---\n\n')
    
    for section in sections:
        section = section.strip()
        if section.startswith('## Manual Requirements'):
            sources['manual'] = section.replace('## Manual Requirements\n', '').strip()
        elif section.startswith('## Jira:'):
            sources['jira'] = section
        elif section.startswith('## Confluence:'):
            sources['confluence'] = section
        elif section.startswith('## Document:'):
            sources['documents'].append(section)
        elif section and not any(section.startswith(prefix) for prefix in ['## Manual', '## Jira', '## Confluence', '## Document']):
            # Legacy format or plain text - treat as manual
            if sources['manual']:
                sources['manual'] += '\n\n' + section
            else:
                sources['manual'] = section
    
    return sources


def edit_story(story: dict):
    """Edit a story with full multi-source editing capability."""
    # Get test case count
    stats = storage.get_story_summary(story['id'])
    test_count = stats['test_cases']['total']
    
    # Check integrations
    jira_client, jira_configured = check_jira_configured()
    confluence_client, confluence_configured = check_confluence_configured()
    
    # Initialize edit session state
    edit_key = f"edit_{story['id']}"
    if f'{edit_key}_initialized' not in st.session_state:
        # Parse existing sources
        sources = parse_story_sources(story['requirements'])
        st.session_state[f'{edit_key}_manual'] = sources['manual']
        st.session_state[f'{edit_key}_jira'] = sources['jira']
        st.session_state[f'{edit_key}_jira_id'] = story.get('jira_id', '')
        st.session_state[f'{edit_key}_confluence'] = sources['confluence']
        st.session_state[f'{edit_key}_confluence_id'] = story.get('confluence_id', '')
        st.session_state[f'{edit_key}_documents'] = sources['documents']
        st.session_state[f'{edit_key}_new_jira_data'] = None
        st.session_state[f'{edit_key}_new_confluence_data'] = None
        st.session_state[f'{edit_key}_initialized'] = True
    
    @st.dialog(f"Edit Story: {story['title']}", width="large")
    def edit_form():
        st.markdown("### ✏️ Edit Story - Multi-Source Editor")
        
        # Warning if test cases exist
        if test_count > 0:
            st.warning(f"⚠️ **This story has {test_count} test case(s).** Editing may require regeneration.")
        
        # Story Title
        new_title = st.text_input(
            "📌 Story Title *",
            value=story['title'],
            key=f"{edit_key}_title"
        )
        
        st.divider()
        
        # ==================== MANUAL SECTION ====================
        st.markdown("### ✍️ Manual Requirements")
        col1, col2 = st.columns([5, 1])
        with col1:
            manual_text = st.text_area(
                "Manual text (optional)",
                value=st.session_state.get(f'{edit_key}_manual', ''),
                height=120,
                key=f"{edit_key}_manual_input",
                label_visibility="collapsed"
            )
        with col2:
            if manual_text and st.button("❌", key=f"{edit_key}_clear_manual", help="Clear manual text"):
                st.session_state[f'{edit_key}_manual'] = ''
                st.rerun()
        
        st.divider()
        
        # ==================== JIRA SECTION ====================
        st.markdown("### 🔗 Jira Source")
        
        current_jira = st.session_state.get(f'{edit_key}_jira', '')
        current_jira_id = st.session_state.get(f'{edit_key}_jira_id', '')
        new_jira_data = st.session_state.get(f'{edit_key}_new_jira_data')
        
        if current_jira or current_jira_id or new_jira_data:
            # Show existing Jira
            with st.container(border=True):
                if new_jira_data:
                    st.success(f"🔗 **{new_jira_data['key']}**: {new_jira_data['summary']}")
                    if new_jira_data.get('description'):
                        st.caption(new_jira_data['description'][:150] + "..." if len(new_jira_data.get('description', '')) > 150 else new_jira_data.get('description', ''))
                elif current_jira_id:
                    st.info(f"🔗 Linked: **{current_jira_id}**")
                    if current_jira:
                        st.caption(current_jira[:150] + "..." if len(current_jira) > 150 else current_jira)
                
                col1, col2 = st.columns(2)
                with col1:
                    if jira_configured and (current_jira_id or new_jira_data):
                        if st.button("🔄 Refresh from Jira", key=f"{edit_key}_refresh_jira", use_container_width=True):
                            try:
                                jira_id = new_jira_data['key'] if new_jira_data else current_jira_id
                                refreshed = jira_client.fetch_issue(jira_id)
                                st.session_state[f'{edit_key}_new_jira_data'] = refreshed
                                st.success("✅ Refreshed!")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Failed: {e}")
                with col2:
                    if st.button("❌ Remove Jira", key=f"{edit_key}_remove_jira", use_container_width=True):
                        st.session_state[f'{edit_key}_jira'] = ''
                        st.session_state[f'{edit_key}_jira_id'] = ''
                        st.session_state[f'{edit_key}_new_jira_data'] = None
                        st.rerun()
        else:
            # Add new Jira
            if jira_configured:
                col1, col2 = st.columns([3, 1])
                with col1:
                    jira_input = st.text_input("Add Jira ticket", placeholder="PROJ-123", key=f"{edit_key}_jira_add_input")
                with col2:
                    st.write("")
                    if st.button("🔗 Fetch", key=f"{edit_key}_fetch_jira"):
                        if jira_input:
                            try:
                                fetched = jira_client.fetch_issue(jira_input)
                                st.session_state[f'{edit_key}_new_jira_data'] = fetched
                                st.session_state[f'{edit_key}_jira_id'] = fetched['key']
                                st.rerun()
                            except Exception as e:
                                st.error(f"Failed: {e}")
            else:
                st.caption("⚠️ Jira not configured")
        
        st.divider()
        
        # ==================== CONFLUENCE SECTION ====================
        st.markdown("### 📄 Confluence Source")
        
        current_confluence = st.session_state.get(f'{edit_key}_confluence', '')
        current_confluence_id = st.session_state.get(f'{edit_key}_confluence_id', '')
        new_confluence_data = st.session_state.get(f'{edit_key}_new_confluence_data')
        
        if current_confluence or current_confluence_id or new_confluence_data:
            # Show existing Confluence
            with st.container(border=True):
                if new_confluence_data:
                    st.success(f"📄 **{new_confluence_data['title']}**")
                    st.caption(f"Space: {new_confluence_data['space'].get('name', 'N/A')}")
                elif current_confluence_id:
                    st.info(f"📄 Linked: Page ID **{current_confluence_id}**")
                    if current_confluence:
                        st.caption(current_confluence[:150] + "..." if len(current_confluence) > 150 else current_confluence)
                
                col1, col2 = st.columns(2)
                with col1:
                    if confluence_configured and (current_confluence_id or new_confluence_data):
                        if st.button("🔄 Refresh from Confluence", key=f"{edit_key}_refresh_conf", use_container_width=True):
                            try:
                                conf_id = new_confluence_data['id'] if new_confluence_data else current_confluence_id
                                refreshed = confluence_client.fetch_page(conf_id)
                                st.session_state[f'{edit_key}_new_confluence_data'] = refreshed
                                st.success("✅ Refreshed!")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Failed: {e}")
                with col2:
                    if st.button("❌ Remove Confluence", key=f"{edit_key}_remove_conf", use_container_width=True):
                        st.session_state[f'{edit_key}_confluence'] = ''
                        st.session_state[f'{edit_key}_confluence_id'] = ''
                        st.session_state[f'{edit_key}_new_confluence_data'] = None
                        st.rerun()
        else:
            # Add new Confluence
            if confluence_configured:
                col1, col2 = st.columns([3, 1])
                with col1:
                    conf_input = st.text_input("Add Confluence page", placeholder="Page ID or URL", key=f"{edit_key}_conf_add_input")
                with col2:
                    st.write("")
                    if st.button("📄 Fetch", key=f"{edit_key}_fetch_conf"):
                        if conf_input:
                            try:
                                fetched = confluence_client.fetch_page(conf_input)
                                st.session_state[f'{edit_key}_new_confluence_data'] = fetched
                                st.session_state[f'{edit_key}_confluence_id'] = fetched['id']
                                st.rerun()
                            except Exception as e:
                                st.error(f"Failed: {e}")
            else:
                st.caption("⚠️ Confluence not configured")
        
        st.divider()
        
        # ==================== DOCUMENTS SECTION ====================
        st.markdown("### 📤 Uploaded Documents")
        
        current_docs = st.session_state.get(f'{edit_key}_documents', [])
        
        if current_docs:
            for i, doc in enumerate(current_docs):
                with st.container(border=True):
                    col1, col2 = st.columns([5, 1])
                    with col1:
                        # Extract doc name from the section header
                        doc_name = doc.split('\n')[0].replace('## Document: ', '') if doc else f"Document {i+1}"
                        st.caption(f"📎 {doc_name}")
                    with col2:
                        if st.button("❌", key=f"{edit_key}_remove_doc_{i}", help="Remove document"):
                            current_docs.pop(i)
                            st.session_state[f'{edit_key}_documents'] = current_docs
                            st.rerun()
        
        # Add new documents
        new_files = st.file_uploader(
            "Add more documents",
            type=['pdf', 'docx', 'txt', 'md'],
            accept_multiple_files=True,
            key=f"{edit_key}_new_files"
        )
        
        st.divider()
        
        # ==================== SAVE / CANCEL ====================
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("💾 Save Changes", type="primary", use_container_width=True):
                valid, error = validate_story_title(new_title)
                if not valid:
                    st.error(error)
                else:
                    # Combine all sources
                    combined_requirements = []
                    source_types = []
                    jira_id = None
                    confluence_id = None
                    
                    # Manual text
                    if manual_text and manual_text.strip():
                        combined_requirements.append(f"## Manual Requirements\n{manual_text.strip()}")
                        source_types.append("manual")
                    
                    # Jira
                    new_jira = st.session_state.get(f'{edit_key}_new_jira_data')
                    if new_jira:
                        jira_content = f"## Jira: {new_jira['key']} - {new_jira['summary']}\n"
                        if new_jira.get('description'):
                            jira_content += f"\n{new_jira['description']}"
                        if new_jira.get('acceptance_criteria'):
                            jira_content += f"\n\n### Acceptance Criteria\n{new_jira['acceptance_criteria']}"
                        combined_requirements.append(jira_content)
                        source_types.append("jira")
                        jira_id = new_jira['key']
                    elif st.session_state.get(f'{edit_key}_jira'):
                        combined_requirements.append(st.session_state[f'{edit_key}_jira'])
                        source_types.append("jira")
                        jira_id = st.session_state.get(f'{edit_key}_jira_id')
                    
                    # Confluence
                    new_conf = st.session_state.get(f'{edit_key}_new_confluence_data')
                    if new_conf:
                        conf_content = f"## Confluence: {new_conf['title']}\n\n{new_conf.get('content', '')}"
                        combined_requirements.append(conf_content)
                        source_types.append("confluence")
                        confluence_id = new_conf['id']
                    elif st.session_state.get(f'{edit_key}_confluence'):
                        combined_requirements.append(st.session_state[f'{edit_key}_confluence'])
                        source_types.append("confluence")
                        confluence_id = st.session_state.get(f'{edit_key}_confluence_id')
                    
                    # Existing documents
                    for doc in st.session_state.get(f'{edit_key}_documents', []):
                        if doc:
                            combined_requirements.append(doc)
                            if "upload" not in source_types:
                                source_types.append("upload")
                    
                    # New uploaded files
                    if new_files:
                        for uploaded_file in new_files:
                            file_extension = Path(uploaded_file.name).suffix.lower()
                            if file_extension in ['.txt', '.md']:
                                file_content = uploaded_file.read().decode('utf-8')
                                combined_requirements.append(f"## Document: {uploaded_file.name}\n\n{file_content}")
                            else:
                                temp_dir = Path(tempfile.gettempdir()) / "tc_uploads"
                                temp_dir.mkdir(exist_ok=True)
                                temp_path = temp_dir / uploaded_file.name
                                with open(temp_path, 'wb') as f:
                                    f.write(uploaded_file.getvalue())
                                combined_requirements.append(f"## Document: {uploaded_file.name}\n\n[Content from uploaded file - processed via RAG]")
                        if "upload" not in source_types:
                            source_types.append("upload")
                    
                    # Validate at least one source
                    if not combined_requirements:
                        st.error("❌ Please add at least one source (manual text, Jira, Confluence, or document)")
                        return
                    
                    # Determine source type
                    if len(source_types) > 1:
                        primary_source = "multi"
                    else:
                        primary_source = source_types[0] if source_types else "manual"
                    
                    final_requirements = "\n\n---\n\n".join(combined_requirements)
                    
                    # Update story
                    updated = storage.update_story(
                        story['id'],
                        title=new_title.strip(),
                        requirements=final_requirements
                    )
                    
                    # Also update the linked IDs
                    stories = storage._load_stories()
                    for s in stories:
                        if s['id'] == story['id']:
                            s['source_type'] = primary_source
                            s['jira_id'] = jira_id
                            s['confluence_id'] = confluence_id
                            break
                    storage._save_stories(stories)
                    
                    if updated:
                        # Reset test case status if exists
                        if test_count > 0:
                            storage.reset_approval_status(story['id'])
                        
                        # Clear edit session state
                        for key in list(st.session_state.keys()):
                            if key.startswith(edit_key):
                                del st.session_state[key]
                        
                        st.session_state.story_updated = True
                        st.session_state.story_updated_title = new_title.strip()
                        st.session_state.story_had_tests = test_count > 0
                        st.success("✅ Story updated!")
                        time.sleep(0.5)
                        st.rerun()
                    else:
                        st.error("❌ Failed to update story")
        
        with col2:
            if st.button("❌ Cancel", use_container_width=True):
                # Clear edit session state
                for key in list(st.session_state.keys()):
                    if key.startswith(edit_key):
                        del st.session_state[key]
                st.rerun()
    
    edit_form()


def extract_text_from_file(uploaded_file) -> str:
    """Extract text content from uploaded file."""
    file_extension = Path(uploaded_file.name).suffix.lower()
    
    if file_extension in ['.txt', '.md', '.csv', '.log', '.json']:
        return uploaded_file.read().decode('utf-8')
    
    return f"[Content from: {uploaded_file.name}]"


def check_jira_configured():
    """Check if Jira is configured and return client."""
    try:
        return create_jira_client_from_env(), True
    except Exception:
        return None, False


def check_confluence_configured():
    """Check if Confluence is configured and return client."""
    try:
        return create_confluence_client_from_env(), True
    except Exception:
        return None, False


# ==================== MAIN UI ====================

# Header
st.title("📝 User Stories")
st.caption("Create stories from multiple sources, then generate test cases")

st.divider()

# Project selection
projects = storage.get_projects()

if not projects:
    st.warning("⚠️ No projects found! Create a project first.")
    if st.button("➕ Create Project", type="primary"):
        st.switch_page("pages/1_Projects.py")
    st.stop()

# Project selector
current_project_id = get_current_project()

current_project_index = 0
if current_project_id:
    for i, p in enumerate(projects):
        if p['id'] == current_project_id:
            current_project_index = i
            break

selected_project = st.selectbox(
    "Select Project",
    options=projects,
    format_func=lambda p: p['name'],
    index=current_project_index,
    key="project_selector"
)

if selected_project:
    set_current_project(selected_project['id'])
    current_project_id = selected_project['id']

st.divider()

# ==================== SHOW SUCCESS MESSAGES ====================
if st.session_state.get('story_created'):
    st.success(f"✅ Story '{st.session_state.get('story_created_title', 'Story')}' created successfully!")
    st.session_state.story_created = False
    st.session_state.story_created_title = None

if st.session_state.get('story_updated'):
    title = st.session_state.get('story_updated_title', 'Story')
    st.success(f"✅ Story '{title}' updated successfully!")
    if st.session_state.get('story_had_tests'):
        st.info("ℹ️ Test cases have been reset to 'Draft' status. Consider regenerating them with the updated requirements.")
    st.session_state.story_updated = False
    st.session_state.story_updated_title = None
    st.session_state.story_had_tests = False

# ==================== CREATE NEW STORY SECTION ====================
with st.expander("➕ Create New Story (Multi-Source)", expanded=False):
    st.subheader("Create Story from Multiple Sources")
    st.caption("Combine requirements from any or all sources below. At least one source is required.")
    
    # Initialize session state for form inputs if not exists
    if 'form_jira_data' not in st.session_state:
        st.session_state.form_jira_data = None
    if 'form_confluence_data' not in st.session_state:
        st.session_state.form_confluence_data = None
    
    # Check which integrations are available
    jira_client, jira_configured = check_jira_configured()
    confluence_client, confluence_configured = check_confluence_configured()
    
    # Story Title (Required)
    st.markdown("### 📌 Story Title (Required)")
    story_title = st.text_input(
        "Story Title *",
        placeholder="e.g., User Authentication Feature",
        help="A descriptive title for this story",
        key="story_title_input"
    )
    
    st.divider()
    
    # ==================== MANUAL ENTRY ====================
    st.markdown("### ✍️ Manual Entry (Optional)")
    manual_requirements = st.text_area(
        "Type requirements directly",
        height=150,
        placeholder="AC1: User can login with valid credentials\nAC2: System shows error for invalid credentials\n...",
        help="Enter any requirements or notes manually",
        key="manual_requirements"
    )
    
    st.divider()
    
    # ==================== JIRA IMPORT ====================
    st.markdown("### 🔗 Jira Import (Optional)")
    
    if jira_configured:
        st.success("✅ Jira connected", icon="✅")
        
        col1, col2 = st.columns([3, 1])
        with col1:
            jira_input = st.text_input(
                "Jira Ticket URL or ID",
                placeholder="PROJ-123 or https://company.atlassian.net/browse/PROJ-123",
                key="jira_input"
            )
        with col2:
            st.write("")  # Spacer
            fetch_jira = st.button("🔗 Fetch", key="fetch_jira_btn", use_container_width=True)
        
        if fetch_jira and jira_input:
            try:
                with st.spinner("Fetching from Jira..."):
                    issue = jira_client.fetch_issue(jira_input)
                    st.session_state.form_jira_data = issue
                    st.success(f"✅ Fetched: {issue['key']} - {issue['summary']}")
            except Exception as e:
                st.error(f"❌ Failed to fetch: {str(e)}")
        
        # Show fetched Jira data
        if st.session_state.form_jira_data:
            with st.container(border=True):
                jira_data = st.session_state.form_jira_data
                st.markdown(f"**{jira_data['key']}**: {jira_data['summary']}")
                if jira_data.get('description'):
                    st.caption(jira_data['description'][:200] + "..." if len(jira_data.get('description', '')) > 200 else jira_data.get('description', ''))
                if st.button("❌ Remove Jira", key="remove_jira"):
                    st.session_state.form_jira_data = None
                    st.rerun()
    else:
        st.warning("⚠️ Jira not configured")
        with st.expander("🔧 How to configure"):
            st.code("""
# Add to .env file:
JIRA_URL=https://your-company.atlassian.net
JIRA_EMAIL=your-email@company.com
JIRA_API_TOKEN=your-api-token
            """)
    
    st.divider()
    
    # ==================== CONFLUENCE IMPORT ====================
    st.markdown("### 📄 Confluence Import (Optional)")
    
    if confluence_configured:
        st.success("✅ Confluence connected", icon="✅")
        
        col1, col2 = st.columns([3, 1])
        with col1:
            confluence_input = st.text_input(
                "Confluence Page URL or ID",
                placeholder="123456789 or https://company.atlassian.net/wiki/spaces/SPACE/pages/123456789/Title",
                key="confluence_input"
            )
        with col2:
            st.write("")  # Spacer
            fetch_confluence = st.button("📄 Fetch", key="fetch_confluence_btn", use_container_width=True)
        
        if fetch_confluence and confluence_input:
            try:
                with st.spinner("Fetching from Confluence..."):
                    page = confluence_client.fetch_page(confluence_input)
                    st.session_state.form_confluence_data = page
                    st.success(f"✅ Fetched: {page['title']}")
            except Exception as e:
                st.error(f"❌ Failed to fetch: {str(e)}")
        
        # Show fetched Confluence data
        if st.session_state.form_confluence_data:
            with st.container(border=True):
                conf_data = st.session_state.form_confluence_data
                st.markdown(f"**{conf_data['title']}**")
                st.caption(f"Space: {conf_data['space'].get('name', 'N/A')}")
                if conf_data.get('content'):
                    preview = conf_data['content'][:200] + "..." if len(conf_data.get('content', '')) > 200 else conf_data.get('content', '')
                    st.caption(preview)
                if st.button("❌ Remove Confluence", key="remove_confluence"):
                    st.session_state.form_confluence_data = None
                    st.rerun()
    else:
        st.warning("⚠️ Confluence not configured")
        with st.expander("🔧 How to configure"):
            st.code("""
# Add to .env file:
CONFLUENCE_URL=https://your-company.atlassian.net/wiki
CONFLUENCE_EMAIL=your-email@company.com
CONFLUENCE_API_TOKEN=your-api-token
            """)
    
    st.divider()
    
    # ==================== DOCUMENT UPLOAD ====================
    st.markdown("### 📤 Document Upload (Optional)")
    
    uploaded_files = st.file_uploader(
        "Upload requirement documents",
        type=['pdf', 'docx', 'txt', 'md'],
        accept_multiple_files=True,
        help="Upload PDF, DOCX, TXT, or MD files",
        key="uploaded_files"
    )
    
    if uploaded_files:
        st.caption(f"📎 {len(uploaded_files)} file(s) selected")
        for f in uploaded_files:
            st.caption(f"  • {f.name}")
    
    st.divider()
    
    # ==================== CREATE STORY BUTTON ====================
    st.markdown("### 🚀 Create Story")
    
    # Show summary of what will be included
    sources_included = []
    if manual_requirements and manual_requirements.strip():
        sources_included.append("✍️ Manual")
    if st.session_state.form_jira_data:
        sources_included.append(f"🔗 Jira ({st.session_state.form_jira_data['key']})")
    if st.session_state.form_confluence_data:
        sources_included.append(f"📄 Confluence ({st.session_state.form_confluence_data['title'][:30]}...)" if len(st.session_state.form_confluence_data['title']) > 30 else f"📄 Confluence ({st.session_state.form_confluence_data['title']})")
    if uploaded_files:
        sources_included.append(f"📤 {len(uploaded_files)} file(s)")
    
    if sources_included:
        st.info(f"**Sources to combine:** {' | '.join(sources_included)}")
    else:
        st.warning("⚠️ Please add at least one source (manual text, Jira, Confluence, or upload)")
    
    if st.button("✅ Create Story", type="primary", use_container_width=True, disabled=not sources_included):
        # Validate title
        valid_title, title_error = validate_story_title(story_title)
        
        if not valid_title:
            st.error(title_error)
        else:
            try:
                with st.spinner("Creating story..."):
                    # Combine all requirements
                    combined_requirements = []
                    source_types = []
                    jira_id = None
                    jira_url = None
                    confluence_id = None
                    confluence_url = None
                    uploaded_file_path = None
                    
                    # Add manual requirements
                    if manual_requirements and manual_requirements.strip():
                        combined_requirements.append("## Manual Requirements\n" + manual_requirements.strip())
                        source_types.append("manual")
                    
                    # Add Jira content
                    if st.session_state.form_jira_data:
                        jira_data = st.session_state.form_jira_data
                        jira_content = f"## Jira: {jira_data['key']} - {jira_data['summary']}\n"
                        if jira_data.get('description'):
                            jira_content += f"\n{jira_data['description']}"
                        if jira_data.get('acceptance_criteria'):
                            jira_content += f"\n\n### Acceptance Criteria\n{jira_data['acceptance_criteria']}"
                        combined_requirements.append(jira_content)
                        source_types.append("jira")
                        jira_id = jira_data['key']
                        jira_url = jira_data.get('url')
                    
                    # Add Confluence content
                    if st.session_state.form_confluence_data:
                        conf_data = st.session_state.form_confluence_data
                        conf_content = f"## Confluence: {conf_data['title']}\n\n{conf_data.get('content', '')}"
                        combined_requirements.append(conf_content)
                        source_types.append("confluence")
                        confluence_id = conf_data['id']
                    
                    # Add uploaded files content
                    if uploaded_files:
                        for uploaded_file in uploaded_files:
                            file_extension = Path(uploaded_file.name).suffix.lower()
                            
                            if file_extension in ['.txt', '.md']:
                                file_content = uploaded_file.read().decode('utf-8')
                                combined_requirements.append(f"## Document: {uploaded_file.name}\n\n{file_content}")
                            else:
                                # Save binary files for RAG processing
                                temp_dir = Path(tempfile.gettempdir()) / "tc_uploads"
                                temp_dir.mkdir(exist_ok=True)
                                temp_path = temp_dir / uploaded_file.name
                                
                                with open(temp_path, 'wb') as f:
                                    f.write(uploaded_file.getvalue())
                                
                                combined_requirements.append(f"## Document: {uploaded_file.name}\n\n[Content from uploaded file - processed via RAG]")
                                uploaded_file_path = str(temp_path)
                        
                        source_types.append("upload")
                    
                    # Determine primary source type
                    if len(source_types) > 1:
                        primary_source = "multi"
                    else:
                        primary_source = source_types[0] if source_types else "manual"
                    
                    # Combine all requirements into one
                    final_requirements = "\n\n---\n\n".join(combined_requirements)
                    
                    # Create the story
                    new_story = storage.create_story(
                        project_id=current_project_id,
                        title=story_title.strip(),
                        requirements=final_requirements,
                        source_type=primary_source,
                        jira_url=jira_url,
                        jira_id=jira_id,
                        confluence_url=confluence_url,
                        confluence_id=confluence_id,
                        uploaded_file_path=uploaded_file_path
                    )
                    
                    # Clear form state
                    st.session_state.form_jira_data = None
                    st.session_state.form_confluence_data = None
                    
                    # Set success message
                    st.session_state.story_created = True
                    st.session_state.story_created_title = story_title.strip()
                    
                    logger.info(f"Created multi-source story: {new_story['id']} with sources: {source_types}")
                    
                    st.rerun()
                    
            except Exception as e:
                st.error(f"❌ Failed to create story: {str(e)}")
                logger.error(f"Story creation error: {e}", exc_info=True)

st.divider()

# ==================== LIST EXISTING STORIES (NEWEST FIRST) ====================
st.subheader("📋 Stories in this Project")

stories = storage.get_stories(current_project_id)

# Sort by created_at descending (newest first)
stories = sorted(stories, key=lambda s: s.get('created_at', ''), reverse=True)

if not stories:
    st.info("No stories yet. Create your first story above!")
else:
    st.caption(f"Total stories: {len(stories)} (newest first)")

    # Display stories
    for story in stories:
        with st.container(border=True):
            col1, col2 = st.columns([3, 1])

            with col1:
                # Story header
                st.markdown(f"### 📝 {story['title']}")

                # Source badge
                source_icons = {
                    'manual': '✍️ Manual',
                    'jira': '🔗 Jira',
                    'confluence': '📄 Confluence',
                    'upload': '📤 Upload',
                    'multi': '🔀 Multi-Source'
                }
                source_label = source_icons.get(story['source_type'], '📋 Unknown')
                st.caption(f"Source: {source_label}")

                # Show linked IDs
                links = []
                if story.get('jira_id'):
                    links.append(f"🔗 {story['jira_id']}")
                if story.get('confluence_id'):
                    links.append(f"📄 Confluence")
                if links:
                    st.caption(" | ".join(links))

                # Preview requirements
                req_preview = story['requirements'][:250] + "..." if len(story['requirements']) > 250 else story['requirements']
                st.text(req_preview)

                st.caption(f"Created: {story['created_at'][:10]}")

                # Story stats
                stats = storage.get_story_summary(story['id'])

                stat_col1, stat_col2, stat_col3 = st.columns(3)

                with stat_col1:
                    st.metric("Documents", stats['documents_available'])

                with stat_col2:
                    st.metric("Test Cases", stats['test_cases']['total'])

                with stat_col3:
                    approval = stats['approval_status']
                    if approval == 'approved':
                        st.success("✅ Approved")
                    elif approval == 'pending':
                        st.warning("⏳ Pending")
                    elif approval == 'draft':
                        st.info("📋 Draft")
                    else:
                        st.caption("No tests")

            with col2:
                st.markdown("**Actions:**")

                if st.button(
                    "🚀 Generate Tests",
                    key=f"generate_{story['id']}",
                    use_container_width=True,
                    type="primary"
                ):
                    set_current_story(story['id'])
                    st.switch_page("pages/3_Generate.py")

                if stats['test_cases']['total'] > 0:
                    if st.button(
                        "👁️ View Tests",
                        key=f"view_{story['id']}",
                        use_container_width=True
                    ):
                        set_current_story(story['id'])
                        st.switch_page("pages/3_Generate.py")

                if st.button(
                    "✏️ Edit",
                    key=f"edit_{story['id']}",
                    use_container_width=True
                ):
                    edit_story(story)

                if st.button(
                    "🗑️ Delete",
                    key=f"delete_{story['id']}",
                    use_container_width=True
                ):
                    delete_story(story['id'], story['title'])
