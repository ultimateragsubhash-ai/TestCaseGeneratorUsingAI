"""
Streaming Utilities for Streamlit UI
Handles real-time display of test cases as they're generated.

Usage in Streamlit pages:
    from utils.streaming import stream_test_generation
    
    # Call the streaming function
    results = await stream_test_generation(
        generator=test_gen_service.generate_from_manual_streaming(...),
        status_container=st.empty(),
        test_cases_container=st.container()
    )
"""

import streamlit as st
from typing import AsyncGenerator, Dict, Any, List, Optional
import asyncio


async def stream_test_generation(
    generator: AsyncGenerator[Dict[str, Any], None],
    status_container,
    test_cases_container,
    show_coverage: bool = True
) -> Dict[str, Any]:
    """
    Stream test case generation results to Streamlit UI in real-time.
    
    This function consumes the async generator from test_generator.py
    and updates the UI as each test case is generated.
    
    Args:
        generator: Async generator from streaming generation method
        status_container: st.empty() for status messages
        test_cases_container: st.container() for test case cards
        show_coverage: Whether to show coverage matrix when complete
        
    Returns:
        Final complete result dictionary with all test cases
    """
    test_cases = []
    coverage_matrix = {}
    analysis_summary = {}
    recommendations = {}
    jira_info = None
    final_result = {}
    
    # Progress tracking
    with status_container:
        progress_bar = st.progress(0)
        status_text = st.empty()
    
    try:
        async for result in generator:
            result_type = result.get("type")
            
            if result_type == "status":
                # Update status message
                status_text.markdown(f"**{result.get('message', 'Processing...')}**")
                
            elif result_type == "jira_info":
                # Show Jira information
                jira_info = result.get("data")
                with test_cases_container:
                    with st.expander("📋 Jira Issue Details", expanded=True):
                        col1, col2 = st.columns(2)
                        with col1:
                            st.markdown(f"**Key:** {jira_info.get('key', 'N/A')}")
                            st.markdown(f"**Type:** {jira_info.get('issue_type', 'N/A')}")
                        with col2:
                            st.markdown(f"**Status:** {jira_info.get('status', 'N/A')}")
                            st.markdown(f"**Project:** {jira_info.get('project', {}).get('name', 'N/A')}")
                        st.markdown(f"**Summary:** {jira_info.get('summary', 'N/A')}")
                        
            elif result_type == "test_case":
                # NEW TEST CASE - Display immediately!
                tc = result.get("data", {})
                index = result.get("index", len(test_cases) + 1)
                test_cases.append(tc)
                
                # Update progress
                progress_bar.progress(min(index / 20, 1.0))  # Assume max 20 test cases
                status_text.markdown(f"**{result.get('message', f'Generated test case {index}')}**")
                
                # Display the test case card
                with test_cases_container:
                    _render_test_case_card(tc, index)
                    
            elif result_type == "coverage":
                # Coverage matrix received
                coverage_matrix = result.get("data", {})
                
            elif result_type == "complete":
                # Generation complete
                final_result = result.get("data", {})
                test_cases = final_result.get("test_cases", test_cases)
                coverage_matrix = final_result.get("coverage_matrix", coverage_matrix)
                analysis_summary = final_result.get("analysis_summary", {})
                recommendations = final_result.get("recommendations", {})
                
                progress_bar.progress(1.0)
                status_text.markdown(f"**✅ {result.get('message', 'Generation complete!')}**")
                
            elif result_type == "error":
                # Error occurred
                status_text.markdown(f"**{result.get('message', '❌ Error occurred')}**")
                st.error(result.get("message", "An error occurred during generation"))
                break
    
    except Exception as e:
        st.error(f"Streaming error: {str(e)}")
    
    # Show coverage summary if available
    if show_coverage and coverage_matrix:
        with test_cases_container:
            _render_coverage_summary(coverage_matrix)
    
    # Show recommendations if available
    if recommendations:
        with test_cases_container:
            _render_recommendations(recommendations)
    
    return {
        "test_cases": test_cases,
        "coverage_matrix": coverage_matrix,
        "analysis_summary": analysis_summary,
        "recommendations": recommendations,
        "jira_info": jira_info,
        "total_generated": len(test_cases)
    }


def _render_test_case_card(tc: Dict[str, Any], index: int):
    """
    Render a single test case as a styled card.
    Called immediately when each test case is streamed.
    """
    test_type = tc.get("test_type", "Unknown")
    priority = tc.get("priority", "Medium")
    
    # Color coding by test type
    type_colors = {
        "Positive": "🟢",
        "Negative": "🔴",
        "Boundary": "🟡",
        "Security": "🟣",
        "Integration": "🔵"
    }
    type_icon = type_colors.get(test_type, "⚪")
    
    # Priority badge
    priority_colors = {
        "High": "red",
        "Medium": "orange",
        "Low": "gray"
    }
    
    with st.container():
        # Card header
        col1, col2, col3 = st.columns([3, 1, 1])
        with col1:
            st.markdown(f"### {type_icon} {tc.get('test_case_id', f'TC-{index:03d}')}: {tc.get('test_case_name', 'Test Case')}")
        with col2:
            st.markdown(f"**Type:** {test_type}")
        with col3:
            st.markdown(f"**Priority:** :{priority_colors.get(priority, 'gray')}[{priority}]")
        
        # Card body
        with st.expander("View Details", expanded=False):
            # Description
            if tc.get("test_description"):
                st.markdown(f"**Description:** {tc['test_description']}")
            
            # Acceptance Criteria
            if tc.get("acceptance_criteria"):
                st.markdown(f"**Covers:** {tc['acceptance_criteria']}")
            
            # Preconditions
            if tc.get("preconditions"):
                st.markdown(f"**Preconditions:** {tc['preconditions']}")
            
            # Test Steps
            st.markdown("**Test Steps:**")
            if tc.get("test_steps_array"):
                for step in tc["test_steps_array"]:
                    st.markdown(f"  {step.get('step_no', '?')}. {step.get('action', '')}")
                    st.markdown(f"     → *Expected:* {step.get('expected_result', '')}")
            elif tc.get("test_steps"):
                st.text(tc["test_steps"])
            
            # Expected Result
            if tc.get("expected_result"):
                st.markdown(f"**Expected Result:** {tc['expected_result']}")
            
            # Test Data
            if tc.get("test_data"):
                st.markdown("**Test Data:**")
                st.json(tc["test_data"])
        
        st.divider()


def _render_coverage_summary(coverage_matrix: Dict[str, Any]):
    """
    Render the coverage matrix summary.
    """
    st.markdown("---")
    st.markdown("## 📊 Coverage Summary")
    
    distribution = coverage_matrix.get("test_type_distribution", {})
    
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric("🟢 Positive", distribution.get("positive", 0))
    with col2:
        st.metric("🔴 Negative", distribution.get("negative", 0))
    with col3:
        st.metric("🟡 Boundary", distribution.get("boundary", 0))
    with col4:
        st.metric("🟣 Security", distribution.get("security", 0))
    with col5:
        st.metric("🔵 Integration", distribution.get("integration", 0))
    
    # Coverage percentage
    coverage_pct = coverage_matrix.get("coverage_percentage", 0)
    if coverage_pct:
        st.progress(coverage_pct / 100)
        st.caption(f"Overall Coverage: {coverage_pct}%")
    
    # Gaps identified
    gaps = coverage_matrix.get("gaps_identified", [])
    if gaps:
        with st.expander("⚠️ Coverage Gaps Identified"):
            for gap in gaps:
                st.warning(gap)


def _render_recommendations(recommendations: Dict[str, Any]):
    """
    Render recommendations section.
    """
    additional_tests = recommendations.get("additional_tests_suggested", [])
    clarifications = recommendations.get("areas_needing_clarification", [])
    automation = recommendations.get("automation_priority", [])
    
    if additional_tests or clarifications or automation:
        st.markdown("---")
        st.markdown("## 💡 Recommendations")
        
        if additional_tests:
            with st.expander("📝 Additional Tests Suggested"):
                for test in additional_tests:
                    st.markdown(f"- {test}")
        
        if clarifications:
            with st.expander("❓ Areas Needing Clarification"):
                for area in clarifications:
                    st.markdown(f"- {area}")
        
        if automation:
            with st.expander("🤖 Automation Priority"):
                st.markdown("These test cases are good candidates for automation:")
                for tc_id in automation[:5]:  # Top 5
                    st.markdown(f"- {tc_id}")


def run_streaming_generation(async_generator, status_container, test_cases_container):
    """
    Helper to run async streaming in Streamlit's synchronous context.
    
    Usage:
        result = run_streaming_generation(
            test_gen_service.generate_from_manual_streaming(...),
            st.empty(),
            st.container()
        )
    """
    import asyncio
    
    async def _run():
        return await stream_test_generation(
            async_generator,
            status_container,
            test_cases_container
        )
    
    # Run the async function
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # If event loop is already running (e.g., in Jupyter/Streamlit)
            import nest_asyncio
            nest_asyncio.apply()
        return loop.run_until_complete(_run())
    except RuntimeError:
        # Create new event loop if none exists
        return asyncio.run(_run())
