"""
Results Table Component
Displays generated test cases in an interactive table with edit/delete/add actions.
"""

import streamlit as st
import pandas as pd
import time
from typing import List, Dict
from services.storage import LocalStorage
from config import config


def render_results_table(test_cases: list, story_id: str = None):
    """
    Render test cases in an interactive table.

    Args:
        test_cases: List of test case dictionaries
        story_id: Optional story ID for edit/delete operations
    """
    if not test_cases:
        st.info("No test cases generated yet.")
        return

    # Add Test Case button at the top
    if story_id:
        col1, col2, col3 = st.columns([2, 1, 1])
        with col3:
            if st.button("➕ Add Test Case", use_container_width=True, type="secondary"):
                add_test_case_dialog(story_id, len(test_cases))

    # Convert to DataFrame for better display
    df_data = []

    for tc in test_cases:
        df_data.append({
            "ID": tc.get('test_case_id', 'N/A'),
            "Test Case": tc.get('test_case_name', 'N/A'),
            "Type": tc.get('test_type', 'N/A'),
            "Criteria": tc.get('acceptance_criteria', 'N/A'),
            "Priority": tc.get('priority', 'Medium'),
            "_id": tc.get('id')  # Hidden column for actions
        })

    df = pd.DataFrame(df_data)

    # Display table with column config
    st.dataframe(
        df.drop('_id', axis=1),  # Hide internal ID
        use_container_width=True,
        hide_index=True,
        column_config={
            "Type": st.column_config.TextColumn(
                "Type",
                help="Test case type"
            ),
            "Priority": st.column_config.TextColumn(
                "Priority",
                help="Test priority level"
            )
        }
    )

    # Show expandable details for each test case
    st.divider()
    st.subheader("📋 Test Case Details")
    st.caption("Click on any test case to view details, edit, or delete")

    for i, tc in enumerate(test_cases):
        with st.expander(
            f"{tc.get('test_case_id', 'TC-' + str(i+1))}: {tc.get('test_case_name', 'Unnamed')}",
            expanded=False
        ):
            # Display full test case details
            col1, col2 = st.columns([2, 1])

            with col1:
                st.markdown(f"**Type:** {tc.get('test_type', 'N/A')}")
                st.markdown(f"**Acceptance Criteria:** {tc.get('acceptance_criteria', 'N/A')}")
                st.markdown(f"**Priority:** {tc.get('priority', 'Medium')}")

            with col2:
                # Test type badge
                test_type = tc.get('test_type', 'N/A')
                color = config.get_test_type_color(test_type)

                if color == "green":
                    st.success(f"✅ {test_type}")
                elif color == "red":
                    st.error(f"❌ {test_type}")
                else:
                    st.warning(f"⚠️ {test_type}")

            st.divider()

            # Preconditions
            if tc.get('preconditions'):
                st.markdown("**🔧 Preconditions:**")
                st.text(tc['preconditions'])

            # Test steps
            if tc.get('test_steps'):
                st.markdown("**📝 Test Steps:**")
                st.text(tc['test_steps'])

            # Expected result
            if tc.get('expected_result'):
                st.markdown("**✅ Expected Result:**")
                st.text(tc['expected_result'])

            # Test data
            if tc.get('test_data'):
                st.markdown("**📊 Test Data:**")
                st.text(tc['test_data'])

            # Action buttons
            if story_id and tc.get('id'):
                st.divider()
                col1, col2, col3 = st.columns([1, 1, 2])

                with col1:
                    if st.button("✏️ Edit", key=f"edit_btn_{tc['id']}", use_container_width=True):
                        edit_test_case_dialog(tc, story_id)

                with col2:
                    if st.button("🗑️ Delete", key=f"delete_btn_{tc['id']}", use_container_width=True):
                        delete_test_case_dialog(tc, story_id)


def edit_test_case_dialog(tc: dict, story_id: str):
    """Edit a test case using dialog."""
    @st.dialog(f"Edit Test Case: {tc.get('test_case_id', 'TC')}", width="large")
    def edit_form():
        st.markdown("### ✏️ Edit Test Case")
        
        # Form fields
        new_name = st.text_input(
            "Test Case Name *",
            value=tc.get('test_case_name', ''),
            key="edit_tc_name"
        )
        
        col1, col2, col3 = st.columns(3)
        with col1:
            new_type = st.selectbox(
                "Test Type",
                options=["Positive", "Negative", "Boundary", "Security", "Integration", "Performance"],
                index=["Positive", "Negative", "Boundary", "Security", "Integration", "Performance"].index(tc.get('test_type', 'Positive')) if tc.get('test_type') in ["Positive", "Negative", "Boundary", "Security", "Integration", "Performance"] else 0,
                key="edit_tc_type"
            )
        with col2:
            new_priority = st.selectbox(
                "Priority",
                options=["High", "Medium", "Low"],
                index=["High", "Medium", "Low"].index(tc.get('priority', 'Medium')) if tc.get('priority') in ["High", "Medium", "Low"] else 1,
                key="edit_tc_priority"
            )
        with col3:
            new_ac = st.text_input(
                "Acceptance Criteria",
                value=tc.get('acceptance_criteria', ''),
                key="edit_tc_ac"
            )
        
        new_preconditions = st.text_area(
            "Preconditions",
            value=tc.get('preconditions', ''),
            height=80,
            key="edit_tc_preconditions"
        )
        
        new_steps = st.text_area(
            "Test Steps *",
            value=tc.get('test_steps', ''),
            height=150,
            key="edit_tc_steps"
        )
        
        new_expected = st.text_area(
            "Expected Result *",
            value=tc.get('expected_result', ''),
            height=100,
            key="edit_tc_expected"
        )
        
        new_test_data = st.text_area(
            "Test Data",
            value=tc.get('test_data', ''),
            height=80,
            key="edit_tc_data"
        )
        
        st.write("")
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("💾 Save Changes", type="primary", use_container_width=True):
                if not new_name.strip():
                    st.error("Test case name is required")
                elif not new_steps.strip():
                    st.error("Test steps are required")
                elif not new_expected.strip():
                    st.error("Expected result is required")
                else:
                    storage = LocalStorage()
                    updated = storage.update_test_case(tc['id'], {
                        'test_case_name': new_name.strip(),
                        'test_type': new_type,
                        'priority': new_priority,
                        'acceptance_criteria': new_ac.strip(),
                        'preconditions': new_preconditions.strip(),
                        'test_steps': new_steps.strip(),
                        'expected_result': new_expected.strip(),
                        'test_data': new_test_data.strip()
                    })
                    
                    if updated:
                        st.success("✅ Test case updated!")
                        # Reload test cases
                        updated_tests = storage.get_test_cases(story_id)
                        st.session_state.generated_tests = updated_tests
                        time.sleep(0.5)
                        st.rerun()
                    else:
                        st.error("❌ Failed to update test case")
        
        with col2:
            if st.button("❌ Cancel", use_container_width=True):
                st.rerun()
    
    edit_form()


def delete_test_case_dialog(tc: dict, story_id: str):
    """Delete a test case with confirmation dialog."""
    @st.dialog(f"Delete Test Case: {tc.get('test_case_id', 'TC')}")
    def confirm_delete():
        st.warning("⚠️ **Are you sure you want to delete this test case?**")
        st.write("")
        st.markdown(f"**{tc.get('test_case_name', 'Unnamed')}**")
        st.write("")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("✅ Yes, Delete", type="primary", use_container_width=True):
                storage = LocalStorage()
                success = storage.delete_test_case(tc['id'])
                
                if success:
                    st.success("✅ Test case deleted!")
                    # Reload test cases
                    updated_tests = storage.get_test_cases(story_id)
                    st.session_state.generated_tests = updated_tests
                    time.sleep(0.5)
                    st.rerun()
                else:
                    st.error("❌ Failed to delete test case")
        
        with col2:
            if st.button("❌ Cancel", use_container_width=True):
                st.rerun()
    
    confirm_delete()


def add_test_case_dialog(story_id: str, current_count: int):
    """Add a new test case manually."""
    @st.dialog("Add New Test Case", width="large")
    def add_form():
        st.markdown("### ➕ Add New Test Case")
        st.caption("Manually add a test case to this story")
        
        # Auto-generate ID
        new_tc_id = f"TC-{str(current_count + 1).zfill(3)}"
        st.info(f"📋 Test Case ID: **{new_tc_id}**")
        
        # Form fields
        new_name = st.text_input(
            "Test Case Name *",
            placeholder="e.g., Verify user can login with valid credentials",
            key="add_tc_name"
        )
        
        col1, col2, col3 = st.columns(3)
        with col1:
            new_type = st.selectbox(
                "Test Type",
                options=["Positive", "Negative", "Boundary", "Security", "Integration", "Performance"],
                key="add_tc_type"
            )
        with col2:
            new_priority = st.selectbox(
                "Priority",
                options=["High", "Medium", "Low"],
                index=1,
                key="add_tc_priority"
            )
        with col3:
            new_ac = st.text_input(
                "Acceptance Criteria",
                placeholder="AC1, AC2",
                key="add_tc_ac"
            )
        
        new_preconditions = st.text_area(
            "Preconditions",
            placeholder="1. User is on login page\n2. User has valid credentials",
            height=80,
            key="add_tc_preconditions"
        )
        
        new_steps = st.text_area(
            "Test Steps *",
            placeholder="1. Enter valid username\n2. Enter valid password\n3. Click Login button",
            height=150,
            key="add_tc_steps"
        )
        
        new_expected = st.text_area(
            "Expected Result *",
            placeholder="User is successfully logged in and redirected to dashboard",
            height=100,
            key="add_tc_expected"
        )
        
        new_test_data = st.text_area(
            "Test Data",
            placeholder="Username: testuser@example.com\nPassword: Test123!",
            height=80,
            key="add_tc_data"
        )
        
        st.write("")
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("➕ Add Test Case", type="primary", use_container_width=True):
                if not new_name.strip():
                    st.error("Test case name is required")
                elif not new_steps.strip():
                    st.error("Test steps are required")
                elif not new_expected.strip():
                    st.error("Expected result is required")
                else:
                    # Create new test case
                    new_tc = {
                        'test_case_id': new_tc_id,
                        'test_case_name': new_name.strip(),
                        'test_type': new_type,
                        'priority': new_priority,
                        'acceptance_criteria': new_ac.strip(),
                        'preconditions': new_preconditions.strip(),
                        'test_steps': new_steps.strip(),
                        'expected_result': new_expected.strip(),
                        'test_data': new_test_data.strip()
                    }
                    
                    # Get existing test cases and add new one
                    storage = LocalStorage()
                    existing_tests = storage.get_test_cases(story_id)
                    existing_tests.append(new_tc)
                    
                    # Save all test cases (this will add IDs)
                    storage.save_test_cases(story_id, existing_tests)
                    
                    # Reload
                    updated_tests = storage.get_test_cases(story_id)
                    st.session_state.generated_tests = updated_tests
                    
                    st.success(f"✅ Test case {new_tc_id} added!")
                    time.sleep(0.5)
                    st.rerun()
        
        with col2:
            if st.button("❌ Cancel", use_container_width=True):
                st.rerun()
    
    add_form()


def render_test_case_table_compact(test_cases: list):
    """
    Render a compact table view of test cases (for dashboard/summary views).

    Args:
        test_cases: List of test case dictionaries
    """
    if not test_cases:
        st.info("No test cases available")
        return

    # Create simplified DataFrame
    df_data = []

    for tc in test_cases:
        df_data.append({
            "ID": tc.get('test_case_id', 'N/A'),
            "Test Case": tc.get('test_case_name', 'N/A')[:50] + "...",  # Truncate
            "Type": tc.get('test_type', 'N/A'),
            "Criteria": tc.get('acceptance_criteria', 'N/A')
        })

    df = pd.DataFrame(df_data)

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )
