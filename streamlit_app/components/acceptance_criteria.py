"""
Acceptance Criteria Coverage Component
Shows how test cases map to acceptance criteria.
"""

import streamlit as st
from typing import List, Dict


def render_acceptance_criteria_coverage(
    acceptance_criteria: List[Dict],
    test_cases: List[Dict]
):
    """
    Display acceptance criteria coverage with test case counts.

    Shows:
    - Each acceptance criterion
    - Number of test cases covering it
    - Breakdown by test type

    Args:
        acceptance_criteria: List of acceptance criteria dicts
        test_cases: List of test case dicts
    """
    if not acceptance_criteria:
        st.info("No acceptance criteria extracted from requirements")
        return

    st.subheader("✅ Acceptance Criteria Coverage")

    for criterion in acceptance_criteria:
        ac_id = criterion['id']
        ac_text = criterion['text']

        # Find matching test cases
        matching_tests = [
            tc for tc in test_cases
            if tc.get('acceptance_criteria') == ac_id
        ]

        # Count by type
        positive = len([tc for tc in matching_tests if tc.get('test_type') == 'Positive'])
        negative = len([tc for tc in matching_tests if tc.get('test_type') == 'Negative'])
        boundary = len([tc for tc in matching_tests if tc.get('test_type') == 'Boundary'])

        # Display criterion with coverage
        with st.container():
            col1, col2 = st.columns([3, 1])

            with col1:
                # Show criterion
                st.markdown(f"**{ac_id}:** {ac_text}")

                # Show test type breakdown
                if matching_tests:
                    breakdown = []
                    if positive > 0:
                        breakdown.append(f"✅ {positive} Positive")
                    if negative > 0:
                        breakdown.append(f"❌ {negative} Negative")
                    if boundary > 0:
                        breakdown.append(f"⚠️ {boundary} Boundary")

                    st.caption(" • ".join(breakdown))
                else:
                    st.caption("⚠️ No test cases covering this criterion")

            with col2:
                # Show total count
                if matching_tests:
                    st.metric("Test Cases", len(matching_tests))
                else:
                    st.metric("Test Cases", 0, delta="⚠️")

            st.divider()


def render_coverage_summary(
    acceptance_criteria: List[Dict],
    test_cases: List[Dict]
):
    """
    Display summary of acceptance criteria coverage.

    Args:
        acceptance_criteria: List of acceptance criteria
        test_cases: List of test cases
    """
    if not acceptance_criteria:
        return

    # Calculate coverage
    total_criteria = len(acceptance_criteria)
    covered_criteria = 0

    for criterion in acceptance_criteria:
        ac_id = criterion['id']
        matching_tests = [
            tc for tc in test_cases
            if tc.get('acceptance_criteria') == ac_id
        ]
        if matching_tests:
            covered_criteria += 1

    coverage_percentage = (covered_criteria / total_criteria * 100) if total_criteria > 0 else 0

    # Display summary
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Total Criteria",
            total_criteria,
            help="Number of acceptance criteria identified"
        )

    with col2:
        st.metric(
            "Covered",
            covered_criteria,
            delta=f"{covered_criteria}/{total_criteria}",
            help="Criteria with at least one test case"
        )

    with col3:
        st.metric(
            "Coverage",
            f"{coverage_percentage:.0f}%",
            delta="Complete" if coverage_percentage == 100 else "Incomplete",
            help="Percentage of criteria covered by test cases"
        )

    # Show warning if incomplete coverage
    if coverage_percentage < 100:
        uncovered = total_criteria - covered_criteria
        st.warning(f"⚠️ {uncovered} acceptance criterion/criteria not covered by test cases")