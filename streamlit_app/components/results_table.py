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
    # Handle both storage format (test_case_id, test_case_name) and generate format (id, title)
    df_data = []

    for tc in test_cases:
        # Get ID - try storage format first, then generate format
        tc_id = tc.get('test_case_id') or tc.get('id', 'N/A')
        
        # Get Name/Title - try storage format first, then generate format
        tc_name = tc.get('test_case_name') or tc.get('title') or tc.get('description', 'N/A')
        
        # Get Type - try storage format first, then generate format
        tc_type = tc.get('test_type') or tc.get('type', 'N/A')
        
        # Get Criteria - try storage format first, then covers_ac array
        tc_criteria = tc.get('acceptance_criteria')
        if not tc_criteria and tc.get('covers_ac'):
            tc_criteria = ', '.join(tc.get('covers_ac', []))
        if not tc_criteria:
            tc_criteria = 'N/A'
        
        df_data.append({
            "ID": tc_id,
            "Test Case": tc_name,
            "Type": tc_type,
            "Criteria": tc_criteria,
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
        # Get display values (handle both formats)
        display_id = tc.get('test_case_id') or tc.get('id', f'TC-{i+1}')
        display_name = tc.get('test_case_name') or tc.get('title', 'Unnamed')
        display_type = tc.get('test_type') or tc.get('type', 'N/A')
        display_criteria = tc.get('acceptance_criteria')
        if not display_criteria and tc.get('covers_ac'):
            display_criteria = ', '.join(tc.get('covers_ac', []))
        if not display_criteria:
            display_criteria = 'N/A'
        
        with st.expander(
            f"{display_id}: {display_name}",
            expanded=False
        ):
            # Display full test case details
            col1, col2 = st.columns([2, 1])

            with col1:
                st.markdown(f"**Type:** {display_type}")
                st.markdown(f"**Acceptance Criteria:** {display_criteria}")
                st.markdown(f"**Priority:** {tc.get('priority', 'Medium')}")
                
                # Show description if different from title
                if tc.get('description') and tc.get('description') != display_name:
                    st.markdown(f"**Description:** {tc.get('description')}")

            with col2:
                # Test type badge with proper colors
                test_type = display_type
                color = config.get_test_type_color(test_type)

                if color == "green":
                    st.success(f"✅ {test_type}")
                elif color == "red":
                    st.error(f"❌ {test_type}")
                elif color == "blue":
                    st.info(f"🔧 {test_type}")
                elif color == "purple":
                    st.warning(f"🔐 {test_type}")
                elif color == "orange":
                    st.warning(f"⚠️ {test_type}")
                else:
                    st.info(f"📋 {test_type}")

            st.divider()

            # Preconditions - handle both string and array format
            preconditions = tc.get('preconditions')
            if preconditions:
                st.markdown("**🔧 Preconditions:**")
                if isinstance(preconditions, list):
                    for pre in preconditions:
                        st.markdown(f"- {pre}")
                else:
                    st.text(preconditions)

            # Test steps - handle string, array of strings, or array of objects
            test_steps = tc.get('test_steps')
            steps_array = tc.get('steps')
            test_steps_array = tc.get('test_steps_array')  # Storage format
            
            st.markdown("**📝 Test Steps:**")
            
            if test_steps_array and isinstance(test_steps_array, list):
                # Storage format with step objects
                for step_obj in test_steps_array:
                    if isinstance(step_obj, dict):
                        step_no = step_obj.get('step_number', step_obj.get('step_no', ''))
                        action = step_obj.get('step_description', step_obj.get('action', ''))
                        expected = step_obj.get('step_expected', step_obj.get('expected_result', ''))
                        st.markdown(f"{step_no}. {action}")
                        if expected:
                            st.caption(f"   → Expected: {expected}")
            elif test_steps and isinstance(test_steps, list):
                # Array of step objects
                for step_obj in test_steps:
                    if isinstance(step_obj, dict):
                        step_num = step_obj.get('step_number', step_obj.get('step', step_obj.get('step_no', '')))
                        action = step_obj.get('step_description', step_obj.get('action', step_obj.get('description', '')))
                        expected = step_obj.get('step_expected', step_obj.get('expected', step_obj.get('expected_result', '')))
                        st.markdown(f"{step_num}. {action}")
                        if expected:
                            st.caption(f"   → Expected: {expected}")
                    else:
                        st.markdown(f"- {step_obj}")
            elif test_steps and isinstance(test_steps, str):
                st.text(test_steps)
            elif steps_array and isinstance(steps_array, list):
                for j, step in enumerate(steps_array, 1):
                    if isinstance(step, dict):
                        step_num = step.get('step_number', j)
                        action = step.get('step_description', step.get('action', str(step)))
                        expected = step.get('step_expected', step.get('expected', ''))
                        st.markdown(f"{step_num}. {action}")
                        if expected:
                            st.caption(f"   → Expected: {expected}")
                    else:
                        st.markdown(f"{j}. {step}")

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
    # Get display ID (handle both formats)
    display_id = tc.get('test_case_id') or tc.get('id', 'TC')
    
    @st.dialog(f"Edit Test Case: {display_id}", width="large")
    def edit_form():
        st.markdown("### ✏️ Edit Test Case")
        
        # Get current values (handle both formats)
        current_name = tc.get('test_case_name') or tc.get('title', '')
        current_type = tc.get('test_type') or tc.get('type', 'Functional')
        current_criteria = tc.get('acceptance_criteria')
        if not current_criteria and tc.get('covers_ac'):
            current_criteria = ', '.join(tc.get('covers_ac', []))
        if not current_criteria:
            current_criteria = ''
        
        # Get preconditions (handle array or string)
        current_preconditions = tc.get('preconditions', '')
        if isinstance(current_preconditions, list):
            current_preconditions = '\n'.join(f"- {p}" for p in current_preconditions)
        
        # Get steps (handle both test_steps string and steps array)
        current_steps = tc.get('test_steps', '')
        if not current_steps and tc.get('steps'):
            steps = tc.get('steps', [])
            current_steps = '\n'.join(f"{i+1}. {s}" for i, s in enumerate(steps))
        
        # Form fields
        new_name = st.text_input(
            "Test Case Name *",
            value=current_name,
            key="edit_tc_name"
        )
        
        type_options = ["Functional", "Positive", "Negative", "Boundary", "Security", "Integration", "Performance"]
        try:
            type_index = type_options.index(current_type)
        except ValueError:
            type_index = 0
        
        col1, col2, col3 = st.columns(3)
        with col1:
            new_type = st.selectbox(
                "Test Type",
                options=type_options,
                index=type_index,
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
                value=current_criteria,
                key="edit_tc_ac"
            )
        
        new_preconditions = st.text_area(
            "Preconditions",
            value=current_preconditions,
            height=80,
            key="edit_tc_preconditions"
        )
        
        new_steps = st.text_area(
            "Test Steps *",
            value=current_steps,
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
    # Get display values (handle both formats)
    display_id = tc.get('test_case_id') or tc.get('id', 'TC')
    display_name = tc.get('test_case_name') or tc.get('title', 'Unnamed')
    
    @st.dialog(f"Delete Test Case: {display_id}")
    def confirm_delete():
        st.warning("⚠️ **Are you sure you want to delete this test case?**")
        st.write("")
        st.markdown(f"**{display_name}**")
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

    # Create simplified DataFrame - handle both formats
    df_data = []

    for tc in test_cases:
        # Get ID - try storage format first, then generate format
        tc_id = tc.get('test_case_id') or tc.get('id', 'N/A')
        
        # Get Name/Title - try storage format first, then generate format
        tc_name = tc.get('test_case_name') or tc.get('title') or tc.get('description', 'N/A')
        if len(tc_name) > 50:
            tc_name = tc_name[:50] + "..."
        
        # Get Type - try storage format first, then generate format
        tc_type = tc.get('test_type') or tc.get('type', 'N/A')
        
        # Get Criteria - try storage format first, then covers_ac array
        tc_criteria = tc.get('acceptance_criteria')
        if not tc_criteria and tc.get('covers_ac'):
            tc_criteria = ', '.join(tc.get('covers_ac', []))
        if not tc_criteria:
            tc_criteria = 'N/A'
        
        df_data.append({
            "ID": tc_id,
            "Test Case": tc_name,
            "Type": tc_type,
            "Criteria": tc_criteria
        })

    df = pd.DataFrame(df_data)

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )
