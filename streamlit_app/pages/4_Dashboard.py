"""
Dashboard Page
Project overview showing all stories, their status, and test case statistics.
"""

import streamlit as st
import sys
from pathlib import Path
from dotenv import load_dotenv

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# Load .env file
load_dotenv(project_root / ".env")

from services.storage import LocalStorage
from utils.session import init_session_state, get_current_project, set_current_project, set_current_story
from utils.styles import apply_custom_styles
from components.stats_cards import render_project_stats_cards
from components.results_table import render_test_case_table_compact
from config import config

# Page config
st.set_page_config(page_title="Dashboard", page_icon="📊", layout="wide")

# Initialize
init_session_state()
storage = LocalStorage()

# Apply custom styling
apply_custom_styles()

# Header
st.title("📊 Project Dashboard")
st.caption("Overview of your projects, stories, and test coverage")

st.divider()

# Project selection
projects = storage.get_projects()

if not projects:
    st.warning("⚠️ No projects found! Create a project first.")
    if st.button("➕ Create Project", type="primary"):
        st.switch_page("pages/1_Projects.py")
    st.stop()

# Get current project
current_project_id = get_current_project()

# Project selector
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
    key="project_selector_dashboard"
)

if selected_project:
    set_current_project(selected_project['id'])
    current_project_id = selected_project['id']

st.divider()

# Project summary stats
st.subheader(f"📈 {selected_project['name']} - Summary")

project_stats = storage.get_project_summary(current_project_id)
render_project_stats_cards(project_stats)

st.divider()

# Stories overview
st.subheader("📝 Stories Overview")

stories = storage.get_stories(current_project_id)

if not stories:
    st.info("No stories in this project yet.")
    if st.button("➕ Add Story", type="primary"):
        st.switch_page("pages/2_Stories.py")
    st.stop()

# Display stories with their status
for story in stories:
    with st.expander(f"📝 {story['title']}", expanded=False):
        # Story metadata
        col1, col2 = st.columns([2, 1])

        with col1:
            st.markdown(f"**Story ID:** {story['id']}")
            st.markdown(f"**Source:** {story['source_type'].title()}")

            if story.get('jira_id'):
                st.markdown(f"**Jira:** [{story['jira_id']}]({story['jira_url']})")

            st.markdown(f"**Created:** {story['created_at'][:10]}")

        with col2:
            # Test case stats
            stats = storage.get_test_case_stats(story['id'])

            if stats['total'] > 0:
                st.metric("Total Test Cases", stats['total'])

                # Breakdown
                st.caption(f"✅ Positive: {stats['positive']}")
                st.caption(f"❌ Negative: {stats['negative']}")
                st.caption(f"⚠️ Boundary: {stats['boundary']}")

                # Approval status
                approval_status = storage.get_approval_status(story['id'])
                status_info = config.get_approval_status_info(approval_status)

                if approval_status == 'approved':
                    st.success(f"{status_info['icon']} {status_info['message']}")
                elif approval_status == 'pending':
                    st.warning(f"{status_info['icon']} {status_info['message']}")
                elif approval_status == 'draft':
                    st.info(f"{status_info['icon']} {status_info['message']}")

            else:
                st.info("No test cases generated")

        st.divider()

        # Quick actions
        action_col1, action_col2, action_col3 = st.columns(3)

        with action_col1:
            if st.button(
                "🚀 Generate Tests" if stats['total'] == 0 else "🔄 Regenerate",
                key=f"gen_{story['id']}",
                use_container_width=True,
                type="primary"
            ):
                set_current_story(story['id'])
                st.switch_page("pages/3_Generate.py")

        with action_col2:
            if stats['total'] > 0:
                if st.button(
                    "👁️ View Tests",
                    key=f"view_{story['id']}",
                    use_container_width=True
                ):
                    set_current_story(story['id'])
                    st.switch_page("pages/3_Generate.py")

        with action_col3:
            if stats['total'] > 0:
                # Show if uploaded to TestRail
                test_cases = storage.get_test_cases(story['id'])
                uploaded = test_cases[0].get('uploaded_to_testrail', False) if test_cases else False

                if uploaded:
                    st.success("✅ Uploaded to TestRail")
                else:
                    st.caption("Not uploaded")

        # Show test cases in compact table
        if stats['total'] > 0:
            st.divider()
            st.markdown("**Test Cases:**")

            test_cases = storage.get_test_cases(story['id'])
            render_test_case_table_compact(test_cases)

st.divider()

# Overall project health
st.subheader("🏥 Project Health")

col1, col2, col3 = st.columns(3)

with col1:
    # Coverage metric
    stories_with_tests = len([s for s in stories if len(storage.get_test_cases(s['id'])) > 0])
    coverage = (stories_with_tests / len(stories) * 100) if stories else 0

    st.metric(
        "Stories Coverage",
        f"{coverage:.0f}%",
        delta=f"{stories_with_tests}/{len(stories)} stories",
        help="Percentage of stories with generated test cases"
    )

with col2:
    # Approval status
    approved_count = 0
    for story in stories:
        if storage.get_approval_status(story['id']) == 'approved':
            approved_count += 1

    approval_rate = (approved_count / len(stories) * 100) if stories else 0

    st.metric(
        "Approval Rate",
        f"{approval_rate:.0f}%",
        delta=f"{approved_count}/{len(stories)} approved",
        help="Percentage of stories with approved test cases"
    )

with col3:
    # TestRail upload status
    uploaded_count = 0
    for story in stories:
        test_cases = storage.get_test_cases(story['id'])
        if test_cases and test_cases[0].get('uploaded_to_testrail'):
            uploaded_count += 1

    upload_rate = (uploaded_count / len(stories) * 100) if stories else 0

    st.metric(
        "TestRail Upload",
        f"{upload_rate:.0f}%",
        delta=f"{uploaded_count}/{len(stories)} uploaded",
        help="Percentage of stories uploaded to TestRail"
    )