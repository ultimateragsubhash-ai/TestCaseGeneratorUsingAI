"""
Generate Page - Simplified
Select a story and generate test cases with AI.

Flow:
1. Select existing story (created from Stories page)
2. Configure AI model
3. Generate test cases with RAG context
4. Display results with approval workflow
"""

import streamlit as st
import sys
from pathlib import Path
import time
import asyncio
from typing import Dict, List
import logging
from dotenv import load_dotenv
import pandas as pd
import io
import re

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# Load .env file
load_dotenv(project_root / ".env")

from services.storage import LocalStorage
from services.test_generator import TestGenerationService
from utils.session import init_session_state, get_current_project, set_current_project, get_current_story, set_current_story
from utils.styles import apply_custom_styles
from components.results_table import render_results_table
from components.approval_banner import render_approval_banner
from components.stats_cards import render_stats_cards
from components.acceptance_criteria import render_acceptance_criteria_coverage, render_coverage_summary

# Setup logger
logger = logging.getLogger(__name__)


def parse_test_steps_string(test_steps_str: str) -> List[Dict]:
    """
    Parse the formatted test_steps string into structured steps.
    
    Format example:
    1. Navigate to the Product Setup tab.
       → Expected: The Product Setup page is displayed.
    2. Locate the Global Rights section.
       → Expected: The Global Rights section is visible.
    """
    steps = []
    
    if not test_steps_str:
        return steps
    
    # Split by step numbers (1., 2., 3., etc.)
    # Pattern matches: number followed by period and space
    step_pattern = r'(\d+)\.\s*'
    parts = re.split(step_pattern, test_steps_str)
    
    # parts will be: ['', '1', 'step1 text...', '2', 'step2 text...', ...]
    i = 1
    while i < len(parts) - 1:
        step_num = parts[i]
        step_text = parts[i + 1].strip() if i + 1 < len(parts) else ''
        
        # Extract action and expected from step text
        # Look for "→ Expected:" or "Expected:" pattern
        expected_pattern = r'[→\-]\s*Expected:\s*(.+?)(?=\n|$)'
        expected_match = re.search(expected_pattern, step_text, re.IGNORECASE | re.DOTALL)
        
        if expected_match:
            action = re.sub(expected_pattern, '', step_text, flags=re.IGNORECASE | re.DOTALL).strip()
            step_expected = expected_match.group(1).strip()
        else:
            action = step_text.split('\n')[0].strip()
            step_expected = ''
        
        steps.append({
            'step_no': int(step_num),
            'action': action,
            'expected_result': step_expected
        })
        
        i += 2
    
    return steps


def flatten_test_cases_for_export(test_cases: List[Dict], blank_repeated: bool = False) -> pd.DataFrame:
    """
    Flatten test cases into rows where each step is a separate row.
    
    Columns: Test Case ID, Scenario, Expected Result, Step Number, Step Description, Step Expected
    
    Args:
        test_cases: List of test case dictionaries
        blank_repeated: If True, blank out repeated TC ID/Scenario/Expected for cleaner look
    
    Handles multiple test case formats:
    - Storage format: test_case_id, test_case_name, test_steps (string), test_steps_array
    - Generate format: id, title, steps (array)
    """
    rows = []
    tc_group_id = 0  # Track test case groups for coloring
    
    for tc in test_cases:
        # Get Test Case ID (try multiple field names)
        tc_id = tc.get('test_case_id') or tc.get('id', 'N/A')
        
        # Get Scenario/Title (try multiple field names)
        scenario = (
            tc.get('test_case_name') or 
            tc.get('title') or 
            tc.get('test_description') or 
            tc.get('description', 'N/A')
        )
        
        # Get Expected Result
        expected_result = tc.get('expected_result', 'N/A')
        
        # Get Steps - try multiple sources in order of preference
        steps = []
        
        # 1. First try test_steps_array (structured array)
        if tc.get('test_steps_array'):
            steps = tc['test_steps_array']
        # 2. Then try test_steps if it's already an array
        elif tc.get('test_steps') and isinstance(tc.get('test_steps'), list):
            steps = tc['test_steps']
        # 3. Then try steps array (from generate function)
        elif tc.get('steps') and isinstance(tc.get('steps'), list):
            steps = tc['steps']
        # 4. Finally parse test_steps string (formatted string from storage)
        elif tc.get('test_steps') and isinstance(tc.get('test_steps'), str):
            steps = parse_test_steps_string(tc['test_steps'])
        
        if not steps:
            # If no steps, still create one row for the test case
            rows.append({
                'Test Case ID': tc_id,
                'Scenario': scenario,
                'Expected Result': expected_result,
                'Step Number': 1,
                'Step Description': scenario,
                'Step Expected': expected_result,
                '_group': tc_group_id,
                '_first_row': True
            })
        else:
            for i, step in enumerate(steps, 1):
                is_first = (i == 1)
                
                # Handle step as string or dict
                if isinstance(step, dict):
                    # Support multiple field name formats
                    step_num = step.get('step_number', step.get('step_no', i))
                    step_desc = (
                        step.get('step_description') or
                        step.get('action') or 
                        step.get('description') or 
                        step.get('step', str(step))
                    )
                    step_expected = (
                        step.get('step_expected') or
                        step.get('expected_result') or 
                        step.get('expected') or 
                        ''
                    )
                else:
                    step_num = i
                    step_desc = str(step)
                    step_expected = expected_result if i == len(steps) else ''
                
                # Blank out repeated values if requested
                if blank_repeated and not is_first:
                    display_tc_id = ''
                    display_scenario = ''
                    display_expected = ''
                else:
                    display_tc_id = tc_id
                    display_scenario = scenario
                    display_expected = expected_result
                
                rows.append({
                    'Test Case ID': display_tc_id,
                    'Scenario': display_scenario,
                    'Expected Result': display_expected,
                    'Step Number': step_num,
                    'Step Description': step_desc,
                    'Step Expected': step_expected,
                    '_group': tc_group_id,
                    '_first_row': is_first
                })
        
        tc_group_id += 1
    
    return pd.DataFrame(rows)


def get_excel_download(df: pd.DataFrame, filename: str = "test_cases.xlsx") -> bytes:
    """Generate Excel file bytes for download with merged cells and colors."""
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    from openpyxl.utils import get_column_letter
    
    output = io.BytesIO()
    
    # Remove internal columns before export
    export_df = df.drop(columns=['_group', '_first_row'], errors='ignore').copy()
    
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        export_df.to_excel(writer, index=False, sheet_name='Test Cases')
        worksheet = writer.sheets['Test Cases']
        
        # Define styles
        header_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF", size=11)
        
        # Alternating colors for test case groups
        color_1 = PatternFill(start_color="E8F4FD", end_color="E8F4FD", fill_type="solid")  # Light blue
        color_2 = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")  # White
        
        thin_border = Border(
            left=Side(style='thin', color='B0B0B0'),
            right=Side(style='thin', color='B0B0B0'),
            top=Side(style='thin', color='B0B0B0'),
            bottom=Side(style='thin', color='B0B0B0')
        )
        
        # Style header row
        for col_idx, col_name in enumerate(export_df.columns, 1):
            cell = worksheet.cell(row=1, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
            cell.border = thin_border
        
        # Track merge ranges for columns A, B, C (Test Case ID, Scenario, Expected Result)
        merge_cols = [1, 2, 3]  # Columns to merge
        
        if '_group' in df.columns:
            # Group by test case and apply colors + merge
            current_group = None
            group_start_row = 2
            row_idx = 2
            
            for _, row in df.iterrows():
                group = row['_group']
                is_first = row['_first_row']
                
                # Apply alternating colors
                fill_color = color_1 if group % 2 == 0 else color_2
                
                for col_idx in range(1, len(export_df.columns) + 1):
                    cell = worksheet.cell(row=row_idx, column=col_idx)
                    cell.fill = fill_color
                    cell.border = thin_border
                    cell.alignment = Alignment(vertical='center', wrap_text=True)
                
                # Track group changes for merging
                if current_group is not None and group != current_group:
                    # Merge cells for previous group
                    if row_idx - group_start_row > 1:
                        for col in merge_cols:
                            if group_start_row < row_idx - 1:
                                worksheet.merge_cells(
                                    start_row=group_start_row,
                                    end_row=row_idx - 1,
                                    start_column=col,
                                    end_column=col
                                )
                                # Center the merged cell
                                worksheet.cell(row=group_start_row, column=col).alignment = Alignment(
                                    horizontal='center', vertical='center', wrap_text=True
                                )
                    group_start_row = row_idx
                
                current_group = group
                row_idx += 1
            
            # Merge last group
            if row_idx - group_start_row > 1:
                for col in merge_cols:
                    worksheet.merge_cells(
                        start_row=group_start_row,
                        end_row=row_idx - 1,
                        start_column=col,
                        end_column=col
                    )
                    worksheet.cell(row=group_start_row, column=col).alignment = Alignment(
                        horizontal='center', vertical='center', wrap_text=True
                    )
        
        # Auto-adjust column widths
        column_widths = {
            'A': 12,   # Test Case ID
            'B': 40,   # Scenario
            'C': 40,   # Expected Result
            'D': 10,   # Step Number
            'E': 45,   # Step Description
            'F': 40,   # Step Expected
        }
        
        for col_letter, width in column_widths.items():
            worksheet.column_dimensions[col_letter].width = width
        
        # Freeze header row
        worksheet.freeze_panes = 'A2'
    
    return output.getvalue()


def get_csv_download(df: pd.DataFrame) -> str:
    """Generate CSV string for download (with blanked repeated values)."""
    # Remove internal columns
    export_df = df.drop(columns=['_group', '_first_row'], errors='ignore')
    return export_df.to_csv(index=False)


def get_clipboard_text(df: pd.DataFrame) -> str:
    """Generate tab-separated text for clipboard (with blanked repeated values)."""
    # Remove internal columns
    export_df = df.drop(columns=['_group', '_first_row'], errors='ignore')
    return export_df.to_csv(index=False, sep='\t')


def style_preview_dataframe(df: pd.DataFrame):
    """Apply alternating colors to preview dataframe based on test case groups."""
    
    # Remove internal columns for display
    display_df = df.drop(columns=['_group', '_first_row'], errors='ignore').copy()
    
    if '_group' not in df.columns:
        return display_df.style
    
    # Create color mapping
    def highlight_rows(row_idx):
        group = df.iloc[row_idx]['_group']
        if group % 2 == 0:
            return ['background-color: #E8F4FD'] * len(display_df.columns)  # Light blue
        else:
            return ['background-color: #FFFFFF'] * len(display_df.columns)  # White
    
    # Apply styling
    styled = display_df.style.apply(
        lambda x: highlight_rows(x.name), 
        axis=1
    ).set_properties(**{
        'border': '1px solid #ddd',
        'padding': '8px'
    }).set_table_styles([
        {'selector': 'th', 'props': [
            ('background-color', '#1F4E79'),
            ('color', 'white'),
            ('font-weight', 'bold'),
            ('text-align', 'center'),
            ('padding', '10px')
        ]},
        {'selector': 'td', 'props': [
            ('text-align', 'left'),
            ('vertical-align', 'middle')
        ]}
    ])
    
    return styled


# Page config
st.set_page_config(page_title="Generate", page_icon="🚀", layout="wide")

# Initialize
init_session_state()
storage = LocalStorage()

# Apply custom styling
apply_custom_styles()

# Header
st.title("🚀 Generate Test Cases")
st.caption("Select a story and generate AI-powered test cases with RAG context")

st.divider()

# ==================== PROJECT SELECTION ====================
projects = storage.get_projects()

if not projects:
    st.warning("⚠️ No projects found! Create a project first.")
    if st.button("➕ Create Project", type="primary"):
        st.switch_page("pages/1_Projects.py")
    st.stop()

# Project selection
current_project_id = get_current_project()

# Find current project for selectbox
current_project_index = 0
project_options = projects
if current_project_id:
    for i, p in enumerate(projects):
        if p['id'] == current_project_id:
            current_project_index = i
            break

col1, col2 = st.columns([4, 1])

with col1:
    selected_project = st.selectbox(
        "📁 Project",
        options=project_options,
        format_func=lambda p: p['name'],
        index=current_project_index,
        key="project_selector_generate"
    )

with col2:
    st.write("")  # Spacer
    if st.button("🔄 Refresh", use_container_width=True):
        st.rerun()

# Update current project in session when selection changes
if selected_project and selected_project['id'] != current_project_id:
    set_current_project(selected_project['id'])
    set_current_story(None)  # Clear story when project changes
    st.session_state.generated_tests = []
    st.session_state.show_results = False
    st.rerun()

if selected_project:
    current_project_id = selected_project['id']

st.divider()

# ==================== STORY SELECTION ====================
st.subheader("📝 Step 1: Select Story")

stories = storage.get_stories(current_project_id)

if not stories:
    st.warning("⚠️ No stories found in this project!")
    st.info("👉 Create stories from the Stories page first (Manual, Jira, Confluence, or Upload)")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("📝 Go to Stories", type="primary", use_container_width=True):
            st.switch_page("pages/2_Stories.py")
    st.stop()

# Get current story from session
current_story_id = get_current_story()

# Find story index
current_story_index = 0
if current_story_id:
    for i, s in enumerate(stories):
        if s['id'] == current_story_id:
            current_story_index = i
            break

selected_story = st.selectbox(
    "Select a story to generate test cases",
    options=stories,
    format_func=lambda s: f"{s['title']} ({s['source_type'].title()})",
    index=current_story_index,
    key="story_selector"
)

# Update session when story changes
if selected_story and (not current_story_id or selected_story['id'] != current_story_id):
    set_current_story(selected_story['id'])
    current_story_id = selected_story['id']
    st.session_state.generated_tests = []
    st.session_state.show_results = False
    st.rerun()

# Display story details
if selected_story:
    with st.container(border=True):
        col1, col2 = st.columns([3, 1])
        
        with col1:
            st.markdown(f"**📝 {selected_story['title']}**")
            
            # Source badge
            source_icons = {
                'manual': '✍️ Manual',
                'jira': '🔗 Jira',
                'confluence': '📄 Confluence',
                'upload': '📤 Upload'
            }
            source_label = source_icons.get(selected_story['source_type'], '📋 Unknown')
            st.caption(f"Source: {source_label}")
            
            if selected_story.get('jira_id'):
                st.caption(f"Jira: {selected_story['jira_id']}")
            if selected_story.get('confluence_id'):
                st.caption(f"Confluence: {selected_story['confluence_id']}")
        
        with col2:
            stats = storage.get_story_summary(selected_story['id'])
            st.metric("Existing Tests", stats['test_cases']['total'])
        
        # Show requirements preview
        with st.expander("📋 View Requirements", expanded=False):
            st.markdown(selected_story['requirements'])

    # Load existing test cases if any
    if not st.session_state.get('generated_tests'):
        existing_tests = storage.get_test_cases(current_story_id)
        
        if existing_tests:
            st.session_state.generated_tests = existing_tests
            
            # Extract AC from story requirements
            test_gen_service = TestGenerationService()
            ac = test_gen_service._extract_acceptance_criteria(selected_story['requirements'])
            st.session_state.acceptance_criteria = ac
            st.session_state.show_results = True

st.divider()

# ==================== AI CONFIGURATION ====================
st.subheader("⚙️ Step 2: AI Configuration")

with st.container(border=True):
    col1, col2 = st.columns(2)
    
    with col1:
        model = st.selectbox(
            "AI Model",
            options=[
                "gpt-4o-mini", 
                "gpt-4o"          # Latest, most capable
                "gpt-4-turbo",      # Fast GPT-4
                "gpt-4",            # Original GPT-4
                "gpt-3.5-turbo",    # Faster, cheaper
                "o1-preview",       # Reasoning model
                "o1-mini",          # Smaller reasoning model
            ],
            index=0,
            help="Select the OpenAI model for test generation"
        )
    
    with col2:
        temperature = st.slider(
            "Temperature",
            min_value=0.0,
            max_value=1.0,
            value=0.0,  # Default to 0 for more deterministic/focused output
            step=0.1,
            help="Higher = more creative, Lower = more focused"
        )
    
    # Note about test case count
    st.caption("💡 The AI will determine the appropriate number of test cases based on story complexity")

ai_config = {
    "model": model,
    "temperature": temperature
}

# ==================== GENERATION LOGIC (Defined before use) ====================

def generate_test_cases(story: Dict, ai_config: Dict, project_id: str):
    """
    Generate test cases with TRUE streaming - shows AI response as it's generated.

    Args:
        story: Story dictionary
        ai_config: AI configuration
        project_id: Current project ID
    """
    from openai import OpenAI
    import json
    
    try:
        story_id = story['id']
        
        # Extract acceptance criteria
        test_gen_service = TestGenerationService(use_direct_mode=True)
        acceptance_criteria = test_gen_service._extract_acceptance_criteria(story['requirements'])
        ac_text = "\n".join([f"- {ac['id']}: {ac['text']}" for ac in acceptance_criteria])
        
        # Import prompts from the prompts module
        from services.prompts import SIMPLE_SYSTEM_PROMPT, build_simple_user_prompt
        
        # Build prompts
        system_prompt = SIMPLE_SYSTEM_PROMPT

        user_prompt = build_simple_user_prompt(
            story_title=story['title'],
            requirements=story['requirements'],
            acceptance_criteria=ac_text
        )
        
        # Initialize OpenAI client (sync for streaming)
        from app.config import settings
        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        
        model = ai_config.get('model', 'gpt-4o')
        temperature = ai_config.get('temperature', 0)
        
        st.info(f"🧠 Generating with **{model}** (temp: {temperature})...")
        
        # Create placeholder for streaming text
        response_placeholder = st.empty()
        
        # Stream the response
        full_response = ""
        
        with st.spinner("🔄 AI is generating test cases..."):
            stream = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=temperature,
                max_tokens=4000,
                stream=True  # Enable streaming!
            )
            
            # Show streaming output
            for chunk in stream:
                if chunk.choices[0].delta.content:
                    full_response += chunk.choices[0].delta.content
                    # Update the placeholder with current response
                    response_placeholder.code(full_response, language="json")
        
        # Parse the final JSON
        try:
            # Clean up response (remove markdown if present)
            json_str = full_response.strip()
            if json_str.startswith("```"):
                json_str = json_str.split("```")[1]
                if json_str.startswith("json"):
                    json_str = json_str[4:]
            json_str = json_str.strip()
            
            result = json.loads(json_str)
            test_cases = result.get('test_cases', [])
            
            # Add metadata and ensure test_case_id is set
            for i, tc in enumerate(test_cases):
                # Ensure test_case_id exists (fallback if LLM didn't provide it)
                if 'test_case_id' not in tc:
                    tc['test_case_id'] = f"TC-{i+1:03d}"
                tc['created_at'] = time.strftime("%Y-%m-%dT%H:%M:%S")
                tc['status'] = 'pending'
            
            # Clear the raw JSON display
            response_placeholder.empty()
            
            # Show success
            st.success(f"✅ Generated {len(test_cases)} test cases!")
            
            # Build result dict
            result = {
                'test_cases': test_cases,
                'acceptance_criteria': acceptance_criteria,
                'context_used': 0,
                'model': model,
                'total_generated': len(test_cases)
            }
            
        except json.JSONDecodeError as e:
            st.error(f"❌ Failed to parse AI response as JSON: {e}")
            st.code(full_response)
            return
        
        # Display formatted test cases
        st.subheader(f"📋 Generated Test Cases ({len(test_cases)})")
        
        for i, tc in enumerate(test_cases):
            # Get display values (handle both old and new formats)
            tc_id = tc.get('test_case_id') or tc.get('id', f'TC-{i+1:03d}')
            tc_name = tc.get('test_case_name') or tc.get('title', 'Test Case')
            tc_desc = tc.get('test_description') or tc.get('description', 'N/A')
            tc_type = tc.get('test_type') or tc.get('type', 'Functional')
            
            with st.expander(f"🧪 {tc_id}: {tc_name}", expanded=(i < 2)):
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.markdown(f"**Description:** {tc_desc}")
                    st.markdown(f"**Type:** {tc_type}")
                with col2:
                    priority = tc.get('priority', 'Medium')
                    priority_colors = {'High': '🔴', 'Medium': '🟡', 'Low': '🟢'}
                    st.markdown(f"**Priority:** {priority_colors.get(priority, '⚪')} {priority}")
                
                if tc.get('preconditions'):
                    st.markdown("**Preconditions:**")
                    preconditions = tc.get('preconditions', [])
                    if isinstance(preconditions, list):
                        for pre in preconditions:
                            st.markdown(f"- {pre}")
                    else:
                        st.markdown(preconditions)
                
                # Handle test_steps - can be array of objects, array of strings, or string
                test_steps = tc.get('test_steps')
                steps = tc.get('steps')
                
                st.markdown("**Steps:**")
                if test_steps and isinstance(test_steps, list):
                    # Array of step objects
                    for step_obj in test_steps:
                        if isinstance(step_obj, dict):
                            # Handle multiple field name formats
                            step_num = step_obj.get('step_number', step_obj.get('step', step_obj.get('step_no', '')))
                            action = step_obj.get('step_description', step_obj.get('action', step_obj.get('description', '')))
                            expected = step_obj.get('step_expected', step_obj.get('expected', step_obj.get('expected_result', '')))
                            st.markdown(f"{step_num}. {action}")
                            if expected:
                                st.caption(f"   → Expected: {expected}")
                        else:
                            st.markdown(f"- {step_obj}")
                elif test_steps and isinstance(test_steps, str):
                    # String format
                    st.markdown(test_steps)
                elif steps and isinstance(steps, list):
                    # Simple array of strings
                    for j, step in enumerate(steps, 1):
                        if isinstance(step, dict):
                            step_num = step.get('step_number', j)
                            action = step.get('step_description', step.get('action', str(step)))
                            expected = step.get('step_expected', step.get('expected', ''))
                            st.markdown(f"{step_num}. {action}")
                            if expected:
                                st.caption(f"   → Expected: {expected}")
                        else:
                            st.markdown(f"{j}. {step}")
                
                st.markdown(f"**Overall Expected Result:** {tc.get('expected_result', 'N/A')}")
                
                # Handle both acceptance_criteria (string) and covers_ac (array)
                ac = tc.get('acceptance_criteria') or tc.get('covers_ac')
                if ac:
                    if isinstance(ac, list):
                        st.caption(f"Covers: {', '.join(ac)}")
                    else:
                        st.caption(f"Covers: {ac}")

        # Save test cases to storage
        storage.save_test_cases(story_id, result['test_cases'])

        # Update session state
        st.session_state.generated_tests = result['test_cases']
        st.session_state.acceptance_criteria = result.get('acceptance_criteria', [])
        st.session_state.show_results = True

        # Show context info
        context_used = result.get('context_used', 0)
        if context_used > 0:
            st.info(f"📚 Used {context_used} document chunks from knowledge base")

        # Show success with animation
        st.balloons()
        time.sleep(1)
        st.rerun()

    except ValueError as e:
        st.error(f"❌ {str(e)}")
        logger.warning(f"Test generation validation error: {e}")

    except Exception as e:
        st.error(f"❌ Test generation failed: {str(e)}")

        with st.expander("🔍 Error Details (for debugging)"):
            import traceback
            st.code(traceback.format_exc())

        logger.error(f"Test generation failed: {e}", exc_info=True)

st.divider()

# ==================== GENERATE BUTTON ====================
st.subheader("🚀 Step 3: Generate Test Cases")

if not st.session_state.get('show_results'):
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        generate_clicked = st.button(
            "🚀 Generate Test Cases with RAG",
            type="primary",
            use_container_width=True,
            key="generate_btn"
        )
        
        if generate_clicked and selected_story:
            generate_test_cases(selected_story, ai_config, current_project_id)

# ==================== RESULTS DISPLAY ====================
if st.session_state.get('show_results') and st.session_state.get('generated_tests'):
    st.divider()
    
    # Show which story these tests are for
    st.info(f"📝 **Test cases for:** {selected_story['title']} ({selected_story['source_type'].title()})")
    
    st.header("📊 Generated Test Cases")

    test_cases = st.session_state.generated_tests
    acceptance_criteria = st.session_state.get('acceptance_criteria', [])

    # Statistics
    render_stats_cards(test_cases)

    st.divider()

    # Coverage summary
    render_coverage_summary(acceptance_criteria, test_cases)

    st.divider()

    # Approval workflow
    if current_story_id:
        render_approval_banner(current_story_id, len(test_cases))

    st.divider()

    # Test cases table
    render_results_table(test_cases, current_story_id)

    st.divider()

    # Detailed coverage
    render_acceptance_criteria_coverage(acceptance_criteria, test_cases)

    st.divider()

    # Actions
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("🔄 Regenerate Tests", use_container_width=True):
            st.session_state.generated_tests = []
            st.session_state.show_results = False
            st.rerun()
    
    with col2:
        if st.button("📝 Select Different Story", use_container_width=True):
            set_current_story(None)
            st.session_state.generated_tests = []
            st.session_state.show_results = False
            st.rerun()
    
    with col3:
        if st.button("📋 Back to Stories", use_container_width=True):
            st.switch_page("pages/2_Stories.py")

    st.divider()

    # Export options
    st.subheader("📥 Export Options")
    
    # Prepare export data - with blank_repeated=True for cleaner display
    export_df = flatten_test_cases_for_export(test_cases, blank_repeated=True)
    
    # Preview the export format with colors
    with st.expander("👁️ Preview Export Format", expanded=False):
        try:
            styled_df = style_preview_dataframe(export_df)
            st.write(styled_df.to_html(escape=False), unsafe_allow_html=True)
        except Exception:
            # Fallback to regular dataframe if styling fails
            display_df = export_df.drop(columns=['_group', '_first_row'], errors='ignore')
            st.dataframe(display_df, use_container_width=True)
        
        # Count unique test cases
        unique_tcs = len(test_cases)
        total_steps = len(export_df)
        st.caption(f"📊 {unique_tcs} test cases, {total_steps} total steps")

    col1, col2, col3 = st.columns(3)
    
    # Generate filename with story title
    safe_title = "".join(c if c.isalnum() or c in (' ', '-', '_') else '_' for c in selected_story['title'])[:30]
    timestamp = time.strftime("%Y%m%d_%H%M%S")

    with col1:
        # Excel download
        excel_data = get_excel_download(export_df)
        st.download_button(
            label="📊 Download Excel",
            data=excel_data,
            file_name=f"test_cases_{safe_title}_{timestamp}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )

    with col2:
        # CSV download
        csv_data = get_csv_download(export_df)
        st.download_button(
            label="📄 Download CSV",
            data=csv_data,
            file_name=f"test_cases_{safe_title}_{timestamp}.csv",
            mime="text/csv",
            use_container_width=True
        )

    with col3:
        # Clipboard - show copyable text
        if st.button("📋 Copy to Clipboard", use_container_width=True):
            clipboard_text = get_clipboard_text(export_df)
            st.code(clipboard_text, language=None)
            st.info("👆 Select all (Ctrl+A) and copy (Ctrl+C) the text above")
    
    # Also show JSON export option
    st.divider()
    with st.expander("🔧 Advanced: Export as JSON"):
        import json
        json_data = json.dumps(test_cases, indent=2)
        st.download_button(
            label="📥 Download JSON",
            data=json_data,
            file_name=f"test_cases_{safe_title}_{timestamp}.json",
            mime="application/json",
            use_container_width=True
        )
        st.code(json_data, language="json")
