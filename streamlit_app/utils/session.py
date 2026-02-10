"""
Session State Management for Streamlit
Provides centralized session state initialization and helpers.
"""

import streamlit as st
from typing import Any, Optional


def init_session_state():
    """
    Initialize all session state variables.

    Call this at the start of each page to ensure state exists.
    """
    # Current selections
    if 'current_project_id' not in st.session_state:
        st.session_state.current_project_id = None

    if 'current_story_id' not in st.session_state:
        st.session_state.current_story_id = None

    # Source selection
    if 'selected_source' not in st.session_state:
        st.session_state.selected_source = None

    # Generated data
    if 'generated_tests' not in st.session_state:
        st.session_state.generated_tests = []

    if 'acceptance_criteria' not in st.session_state:
        st.session_state.acceptance_criteria = []

    # Approval workflow
    if 'approval_status' not in st.session_state:
        st.session_state.approval_status = 'draft'

    # UI state
    if 'show_results' not in st.session_state:
        st.session_state.show_results = False

    # Confirmation dialogs
    if 'confirm_delete_project' not in st.session_state:
        st.session_state.confirm_delete_project = None

    if 'confirm_delete_story' not in st.session_state:
        st.session_state.confirm_delete_story = None

    if 'confirm_testrail_upload' not in st.session_state:
        st.session_state.confirm_testrail_upload = False


def get_current_project() -> Optional[str]:
    """Get currently selected project ID"""
    return st.session_state.get('current_project_id')


def set_current_project(project_id: str):
    """Set currently selected project"""
    st.session_state.current_project_id = project_id


def get_current_story() -> Optional[str]:
    """Get currently selected story ID"""
    return st.session_state.get('current_story_id')


def set_current_story(story_id: str):
    """Set currently selected story"""
    st.session_state.current_story_id = story_id


def clear_current_selections():
    """Clear all current selections"""
    st.session_state.current_project_id = None
    st.session_state.current_story_id = None
    st.session_state.selected_source = None


def reset_generation_state():
    """Reset generation-related state (for new generation)"""
    st.session_state.generated_tests = []
    st.session_state.acceptance_criteria = []
    st.session_state.approval_status = 'draft'
    st.session_state.show_results = False
    st.session_state.confirm_testrail_upload = False


def get_session_value(key: str, default: Any = None) -> Any:
    """
    Safely get session state value with default.

    Args:
        key: Session state key
        default: Default value if key doesn't exist

    Returns:
        Session state value or default
    """
    return st.session_state.get(key, default)


def set_session_value(key: str, value: Any):
    """
    Set session state value.

    Args:
        key: Session state key
        value: Value to set
    """
    st.session_state[key] = value