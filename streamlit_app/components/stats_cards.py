"""
Statistics Cards Component
Displays test case statistics in a clean card layout.
"""

import streamlit as st
from typing import Dict


def render_stats_cards(test_cases: list):
    """
    Render statistics cards showing test case breakdown.

    Args:
        test_cases: List of test case dictionaries
    """
    if not test_cases:
        st.info("No test cases to display statistics for")
        return

    # Calculate stats - handle both test_type and type fields
    total = len(test_cases)
    
    def get_type(tc):
        return tc.get('test_type') or tc.get('type', 'Unknown')
    
    functional = len([tc for tc in test_cases if get_type(tc) == 'Functional'])
    positive = len([tc for tc in test_cases if get_type(tc) == 'Positive'])
    negative = len([tc for tc in test_cases if get_type(tc) == 'Negative'])
    boundary = len([tc for tc in test_cases if get_type(tc) == 'Boundary'])
    security = len([tc for tc in test_cases if get_type(tc) == 'Security'])
    
    # Display in columns - show the most relevant types
    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        st.metric(
            label="📊 Total Cases",
            value=total,
            help="Total number of generated test cases"
        )

    with col2:
        st.metric(
            label="🔧 Functional",
            value=functional,
            delta=f"{functional/total*100:.0f}%" if total > 0 else "0%",
            help="Functional test cases"
        )

    with col3:
        st.metric(
            label="✅ Positive",
            value=positive,
            delta=f"{positive/total*100:.0f}%" if total > 0 else "0%",
            help="Happy path scenarios"
        )

    with col4:
        st.metric(
            label="❌ Negative",
            value=negative,
            delta=f"{negative/total*100:.0f}%" if total > 0 else "0%",
            help="Error and invalid input scenarios"
        )

    with col5:
        other = boundary + security
        st.metric(
            label="⚠️ Other",
            value=other,
            delta=f"{other/total*100:.0f}%" if total > 0 else "0%",
            help="Boundary, Security, Integration cases"
        )


def render_project_stats_cards(stats: Dict):
    """
    Render project-level statistics cards.

    Args:
        stats: Dictionary with project statistics
    """
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            label="📝 Stories",
            value=stats.get('total_stories', 0),
            help="Total number of stories in this project"
        )

    with col2:
        st.metric(
            label="📚 Documents",
            value=stats.get('total_documents', 0),
            help="Documents in knowledge base"
        )

    with col3:
        st.metric(
            label="🧪 Test Cases",
            value=stats.get('total_test_cases', 0),
            help="Total test cases generated across all stories"
        )