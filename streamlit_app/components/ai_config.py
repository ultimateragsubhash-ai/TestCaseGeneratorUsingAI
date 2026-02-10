"""
AI Configuration Component
Allows users to configure AI model, temperature, and generation parameters.
"""

import streamlit as st
from typing import Dict, Tuple, Optional
from services.test_generator import TestGenerationService
from config import config


def render_ai_config() -> Dict:
    """
    Render AI configuration interface.

    Returns:
        Dictionary with AI configuration:
        - model: Selected model ID
        - temperature: Creativity level
        - max_test_cases: Maximum test cases to generate
    """
    st.subheader("🤖 Step 2: AI Configuration")

    # Get available models
    test_gen_service = TestGenerationService()
    available_models = test_gen_service.get_available_models()

    # Model selection
    col1, col2, col3 = st.columns(3)

    with col1:
        model_options = {
            f"{m['name']} ({m['provider']})": m['id']
            for m in available_models
        }

        selected_model_label = st.selectbox(
            "AI Model",
            options=list(model_options.keys()),
            help="Choose the AI model for test generation"
        )

        selected_model = model_options[selected_model_label]

        # Show model description
        model_info = next(m for m in available_models if m['id'] == selected_model)
        st.caption(f"ℹ️ {model_info['description']}")

    with col2:
        temperature = st.slider(
            "Temperature",
            min_value=0.0,
            max_value=1.0,
            value=config.DEFAULT_TEMPERATURE,
            step=0.1,
            help="Lower = more deterministic, Higher = more creative"
        )

        # Show temperature explanation
        if temperature <= 0.3:
            st.caption("🎯 Focused and consistent")
        elif temperature <= 0.7:
            st.caption("⚖️ Balanced creativity")
        else:
            st.caption("🎨 Creative and varied")

    with col3:
        max_test_cases = st.number_input(
            "Max Test Cases",
            min_value=1,
            max_value=100,
            value=config.DEFAULT_MAX_TEST_CASES,
            step=5,
            help="Maximum number of test cases to generate"
        )

        # Show estimate
        st.caption(f"📊 ~{max_test_cases} test cases will be generated")

    # Return configuration
    return {
        'model': selected_model,
        'temperature': temperature,
        'max_test_cases': max_test_cases
    }


def render_ai_config_compact() -> Dict:
    """
    Render compact AI configuration (single row).

    For use in modals or compact layouts.

    Returns:
        AI configuration dictionary
    """
    test_gen_service = TestGenerationService()
    available_models = test_gen_service.get_available_models()

    col1, col2, col3 = st.columns(3)

    with col1:
        model_options = {m['name']: m['id'] for m in available_models}
        selected_model_label = st.selectbox("Model", options=list(model_options.keys()))
        selected_model = model_options[selected_model_label]

    with col2:
        temperature = st.slider("Temperature", 0.0, 1.0, 0.7, 0.1)

    with col3:
        max_test_cases = st.number_input("Max Cases", 1, 100, 20, 5)

    return {
        'model': selected_model,
        'temperature': temperature,
        'max_test_cases': max_test_cases
    }