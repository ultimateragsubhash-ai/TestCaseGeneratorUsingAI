"""
Streamlit App Configuration
POC-specific settings that complement the main app/config.py
"""

from pathlib import Path
from typing import Dict


class StreamlitConfig:
    """Configuration for Streamlit POC application"""

    # Application info
    APP_TITLE = "QE Test Case Generator"
    APP_ICON = "🧪"
    APP_VERSION = "0.1.0 POC"

    # Page configuration
    LAYOUT = "wide"
    INITIAL_SIDEBAR_STATE = "expanded"

    # Data directories
    POC_DATA_DIR = Path("data/poc_data")
    UPLOAD_DIR = Path("data/uploads")
    CACHE_DIR = Path("data/cached_chunks")

    # UI Settings
    MAX_FILE_SIZE_MB = 50
    ITEMS_PER_PAGE = 10

    # AI Generation defaults
    DEFAULT_MODEL = "gpt-4o-mini"
    DEFAULT_TEMPERATURE = 0.0
    DEFAULT_MAX_TEST_CASES = 20

    # Approval workflow simulation (POC only)
    APPROVAL_SIMULATION_SECONDS = 12  # Time to simulate approval review
    TESTRAIL_UPLOAD_SIMULATION_SECONDS = 3  # Time to simulate TestRail upload

    # Document types
    DOCUMENT_TYPES = [
        {"value": "requirements", "label": "Requirements", "icon": "📋"},
        {"value": "architecture", "label": "Architecture", "icon": "🏗️"},
        {"value": "api", "label": "API Documentation", "icon": "🔌"},
        {"value": "other", "label": "Other", "icon": "📄"}
    ]

    # Test case types
    TEST_CASE_TYPES = ["Positive", "Negative", "Boundary"]

    # Priority levels
    PRIORITY_LEVELS = ["High", "Medium", "Low"]

    @staticmethod
    def get_document_icon(doc_type: str) -> str:
        """Get icon for document type"""
        icons = {
            "requirements": "📋",
            "architecture": "🏗️",
            "api": "🔌",
            "other": "📄"
        }
        return icons.get(doc_type, "📄")

    @staticmethod
    def get_test_type_color(test_type: str) -> str:
        """Get color for test case type badge"""
        colors = {
            "Positive": "green",
            "Negative": "red",
            "Boundary": "orange",
            "Functional": "blue",
            "Security": "purple",
            "Integration": "cyan",
            "Performance": "teal"
        }
        return colors.get(test_type, "blue")  # Default to blue for unknown types

    @staticmethod
    def get_approval_status_info(status: str) -> Dict:
        """
        Get display information for approval status.

        Returns:
            Dictionary with icon, color, and message
        """
        status_info = {
            "no_tests": {
                "icon": "❌",
                "color": "gray",
                "message": "No test cases generated"
            },
            "draft": {
                "icon": "📋",
                "color": "blue",
                "message": "Ready for Review"
            },
            "pending": {
                "icon": "⏳",
                "color": "orange",
                "message": "Pending Approval"
            },
            "approved": {
                "icon": "✅",
                "color": "green",
                "message": "Approved - Ready to Upload"
            }
        }
        return status_info.get(status, status_info["draft"])


# Global config instance
config = StreamlitConfig()