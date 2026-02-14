"""
Approval Workflow Banner Component
Displays approval status and handles workflow actions (send for approval, upload to TestRail).
"""

import streamlit as st
import time
from services.storage import LocalStorage
from config import config


def render_approval_banner(story_id: str, test_case_count: int):
    """
    Render approval workflow banner with status and actions.

    Shows different UI based on approval status:
    - draft: Show "Send for Approval" button
    - pending: Show loading/waiting state
    - approved: Show "Upload to TestRail" button

    Args:
        story_id: Current story ID
        test_case_count: Number of test cases generated
    """
    storage = LocalStorage()
    approval_status = storage.get_approval_status(story_id)
    status_info = config.get_approval_status_info(approval_status)

    # Different banners based on status
    if approval_status == "approved":
        # GREEN SUCCESS BANNER
        st.success(f"{status_info['icon']} **{status_info['message']}**")

        col1, col2, col3 = st.columns([2, 1, 1])

        with col2:
            if st.button(
                "📤 Upload to TestRail",
                type="primary",
                use_container_width=True,
                key="upload_testrail_btn"
            ):
                upload_to_testrail(story_id, test_case_count)

        with col3:
            if st.button(
                "🔄 Regenerate",
                use_container_width=True,
                key="regenerate_approved_btn"
            ):
                reset_and_regenerate(story_id)

    elif approval_status == "pending":
        # YELLOW WARNING BANNER
        st.warning(f"{status_info['icon']} **{status_info['message']}**")
        st.info("⏳ Approval process is running. Please wait...")

    elif approval_status == "draft":
        # BLUE INFO BANNER
        st.info(f"{status_info['icon']} **{status_info['message']}**")

        col1, col2, col3 = st.columns([2, 1, 1])

        with col2:
            if st.button(
                "📨 Send for Approval",
                type="primary",
                use_container_width=True,
                key="send_approval_btn"
            ):
                send_for_approval(story_id, test_case_count)

        with col3:
            if st.button(
                "🔄 Regenerate",
                use_container_width=True,
                key="regenerate_draft_btn"
            ):
                reset_and_regenerate(story_id)

    else:  # no_tests
        st.info("No test cases generated yet. Click 'Generate Test Cases' to start.")


def send_for_approval(story_id: str, test_case_count: int):
    """
    Send test cases for approval with simulated review process.

    Flow:
    1. Mark as pending
    2. Show progress (10-15 seconds)
    3. Auto-approve
    4. Show success

    Args:
        story_id: Story ID
        test_case_count: Number of test cases
    """
    storage = LocalStorage()

    # Step 1: Mark as pending
    storage.send_for_approval(story_id)

    # Step 2: Show sending progress
    with st.spinner(f"📨 Sending {test_case_count} test cases for approval..."):
        time.sleep(1.5)  # Simulate network call

    st.success("✉️ Sent for approval!")

    # Step 3: Simulate approval review process
    st.info("⏳ Simulating approval review process...")

    progress_bar = st.progress(0)
    status_text = st.empty()

    # Simulate review time (12 seconds total)
    simulation_time = config.APPROVAL_SIMULATION_SECONDS
    steps = 100

    for i in range(steps):
        time.sleep(simulation_time / steps)
        progress_bar.progress(i + 1)

        # Update status text based on progress
        if i < 30:
            status_text.text("📝 Reviewer is analyzing test cases...")
        elif i < 60:
            status_text.text("🔍 Checking coverage and quality...")
        elif i < 90:
            status_text.text("✅ Final verification in progress...")
        else:
            status_text.text("🎉 Almost there...")

    # Clear progress indicators
    progress_bar.empty()
    status_text.empty()

    # Step 4: Auto-approve
    storage.approve_test_cases(story_id)

    # Step 5: Show success with celebration
    st.success("🎉 **Test cases approved!** You can now upload to TestRail.")
    st.balloons()

    time.sleep(2)
    st.rerun()


def upload_to_testrail(story_id: str, test_case_count: int):
    """
    Upload test cases to TestRail (simulated for POC).

    Shows confirmation dialog, then simulates upload.

    Args:
        story_id: Story ID
        test_case_count: Number of test cases to upload
    """
    storage = LocalStorage()

    # Confirmation dialog
    if not st.session_state.get('confirm_testrail_upload', False):
        st.warning(f"⚠️ You are about to upload **{test_case_count} test cases** to TestRail. Continue?")

        col1, col2 = st.columns(2)

        with col1:
            if st.button("✅ Yes, Upload", type="primary", use_container_width=True):
                st.session_state.confirm_testrail_upload = True
                st.rerun()

        with col2:
            if st.button("❌ Cancel", use_container_width=True):
                return

        st.stop()

    # Perform simulated upload
    with st.spinner(f"📤 Uploading {test_case_count} test cases to TestRail..."):
        time.sleep(config.TESTRAIL_UPLOAD_SIMULATION_SECONDS)

    # Mark as uploaded in storage
    testrail_suite_id = f"S-{story_id[-4:]}"  # Simulated suite ID
    storage.mark_uploaded_to_testrail(story_id, suite_id=testrail_suite_id)

    # Show success
    st.success(f"✅ Successfully uploaded **{test_case_count} test cases** to TestRail!")
    st.balloons()

    # Show TestRail details (simulated)
    st.info(f"""
**📊 TestRail Upload Details:**
- **Suite:** Automated Test Cases
- **Section:** Story {story_id}
- **Test Cases Uploaded:** {test_case_count}
- **Suite ID:** {testrail_suite_id}
- **Link:** [View in TestRail](https://testrail.company.com/index.php?/suites/view/1) *(simulated)*
    """)

    st.session_state.confirm_testrail_upload = False
    time.sleep(2)


def reset_and_regenerate(story_id: str):
    """
    Reset approval status and allow regeneration using a dialog.

    Args:
        story_id: Story ID
    """
    @st.dialog("Confirm Regeneration")
    def confirm_regenerate_dialog():
        st.warning("⚠️ **Regenerating will reset approval status.**")
        st.write("")
        st.write("All test cases will be deleted and you can generate new ones.")
        st.write("")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("✅ Yes, Regenerate", type="primary", use_container_width=True):
                storage = LocalStorage()
                
                # Delete existing test cases for this story
                storage.delete_test_cases_for_story(story_id)
                
                # Clear session state
                st.session_state.generated_tests = []
                st.session_state.acceptance_criteria = []
                st.session_state.show_results = False
                
                st.success("🔄 Test cases deleted. You can now regenerate.")
                time.sleep(1)
                st.rerun()
        
        with col2:
            if st.button("❌ Cancel", use_container_width=True):
                st.rerun()
    
    confirm_regenerate_dialog()