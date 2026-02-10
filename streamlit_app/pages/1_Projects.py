"""
Projects Page
Manage projects - create, view, edit, delete.
"""

import streamlit as st
import sys
from pathlib import Path
import time
from dotenv import load_dotenv

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# Load .env file
load_dotenv(project_root / ".env")

from services.storage import LocalStorage
from utils.session import init_session_state, set_current_project
from utils.validators import validate_project_name
from utils.styles import apply_custom_styles
from components.stats_cards import render_project_stats_cards

# Page config
st.set_page_config(page_title="Projects", page_icon="📁", layout="wide")

# Initialize
init_session_state()
storage = LocalStorage()

# Apply custom styling
apply_custom_styles()


# ==================== HELPER FUNCTIONS ====================

def delete_project(project_id: str, project_name: str):
    """Delete a project with confirmation using dialog."""
    @st.dialog(f"Delete Project: {project_name}")
    def confirm_delete():
        st.warning("⚠️ **Warning: This action cannot be undone!**")
        st.write("")
        st.write("This will permanently delete:")
        st.write("- The project")
        st.write("- All stories in this project")
        st.write("- All documents linked to this project")
        st.write("- All test cases for those stories")
        st.write("")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("✅ Yes, Delete Forever", type="primary", use_container_width=True):
                success = storage.delete_project(project_id)
                if success:
                    st.success(f"✅ Project '{project_name}' deleted!")
                    time.sleep(0.5)
                    st.rerun()
                else:
                    st.error("❌ Failed to delete project")
        
        with col2:
            if st.button("❌ Cancel", use_container_width=True):
                st.rerun()
    
    confirm_delete()


def edit_project(project: dict):
    """Edit a project using dialog."""
    @st.dialog(f"Edit Project: {project['name']}")
    def edit_form():
        st.markdown("### ✏️ Edit Project Details")
        
        new_name = st.text_input(
            "Project Name *",
            value=project['name'],
            key="edit_project_name"
        )
        
        new_description = st.text_area(
            "Description",
            value=project.get('description', ''),
            key="edit_project_description"
        )
        
        st.write("")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("💾 Save Changes", type="primary", use_container_width=True):
                valid, error = validate_project_name(new_name)
                if not valid:
                    st.error(error)
                else:
                    updated = storage.update_project(
                        project['id'],
                        name=new_name.strip(),
                        description=new_description.strip()
                    )
                    if updated:
                        st.success("✅ Project updated!")
                        time.sleep(0.5)
                        st.rerun()
                    else:
                        st.error("❌ Failed to update project")
        
        with col2:
            if st.button("❌ Cancel", use_container_width=True):
                st.rerun()
    
    edit_form()


# ==================== MAIN UI ====================

# Header
st.title("📁 Projects")
st.caption("Create and manage your testing projects")

st.divider()

# Show success message if just updated
if st.session_state.get('project_updated'):
    st.success(f"✅ Project updated successfully!")
    st.session_state.project_updated = False

# Create new project section
with st.expander("➕ Create New Project", expanded=False):
    with st.form("create_project_form"):
        st.subheader("Create New Project")

        project_name = st.text_input(
            "Project Name *",
            placeholder="e.g., E-Commerce Platform",
            help="Unique name for your project"
        )

        project_description = st.text_area(
            "Description",
            placeholder="Brief description of the project...",
            help="Optional project description"
        )

        submitted = st.form_submit_button("Create Project", type="primary", use_container_width=True)

        if submitted:
            valid, error = validate_project_name(project_name)

            if not valid:
                st.error(error)
            else:
                new_project = storage.create_project(
                    name=project_name.strip(),
                    description=project_description.strip()
                )

                st.success(f"✅ Project '{new_project['name']}' created successfully!")
                time.sleep(1)
                st.rerun()

st.divider()

# List existing projects
st.subheader("📋 Existing Projects")

projects = storage.get_projects()

# Sort by created_at descending (newest first)
projects = sorted(projects, key=lambda p: p.get('created_at', ''), reverse=True)

if not projects:
    st.info("No projects yet. Create your first project above!")
else:
    st.caption(f"Total projects: {len(projects)} (newest first)")

    # Display projects as cards
    for project in projects:
        with st.container(border=True):
            col1, col2 = st.columns([3, 1])

            with col1:
                st.markdown(f"### 📁 {project['name']}")

                if project.get('description'):
                    st.markdown(project['description'])

                st.caption(f"Created: {project['created_at'][:10]}")
                if project.get('updated_at'):
                    st.caption(f"Updated: {project['updated_at'][:10]}")

                # Get project stats
                stats = storage.get_project_summary(project['id'])

                # Mini stats
                stat_col1, stat_col2, stat_col3 = st.columns(3)

                with stat_col1:
                    st.metric("Stories", stats['total_stories'])

                with stat_col2:
                    st.metric("Documents", stats['total_documents'])

                with stat_col3:
                    st.metric("Test Cases", stats['total_test_cases'])

            with col2:
                st.markdown("**Actions:**")

                if st.button(
                    "🚀 Open",
                    key=f"open_{project['id']}",
                    use_container_width=True,
                    type="primary"
                ):
                    set_current_project(project['id'])
                    st.switch_page("pages/2_Stories.py")

                if st.button(
                    "✏️ Edit",
                    key=f"edit_{project['id']}",
                    use_container_width=True
                ):
                    edit_project(project)

                if st.button(
                    "📊 Dashboard",
                    key=f"dashboard_{project['id']}",
                    use_container_width=True
                ):
                    set_current_project(project['id'])
                    st.switch_page("pages/4_Dashboard.py")

                if st.button(
                    "🗑️ Delete",
                    key=f"delete_{project['id']}",
                    use_container_width=True
                ):
                    delete_project(project['id'], project['name'])
