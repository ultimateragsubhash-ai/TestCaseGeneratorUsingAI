"""
Input Validation Utilities
Provides validation functions for user inputs.
"""

import re
from typing import Tuple, Optional


class ValidationError(Exception):
    """Custom validation error exception"""
    pass


def validate_project_name(name: str) -> Tuple[bool, Optional[str]]:
    """
    Validate project name.

    Args:
        name: Project name to validate

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not name or not name.strip():
        return False, "Project name cannot be empty"

    if len(name.strip()) < 3:
        return False, "Project name must be at least 3 characters"

    if len(name.strip()) > 100:
        return False, "Project name must be less than 100 characters"

    return True, None


def validate_story_title(title: str) -> Tuple[bool, Optional[str]]:
    """
    Validate story title.

    Args:
        title: Story title to validate

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not title or not title.strip():
        return False, "Story title cannot be empty"

    if len(title.strip()) < 5:
        return False, "Story title must be at least 5 characters"

    if len(title.strip()) > 200:
        return False, "Story title must be less than 200 characters"

    return True, None


def validate_requirements(requirements: str) -> Tuple[bool, Optional[str]]:
    """
    Validate requirements text.

    Args:
        requirements: Requirements text to validate

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not requirements or not requirements.strip():
        return False, "Requirements cannot be empty"

    if len(requirements.strip()) < 20:
        return False, "Requirements must be at least 20 characters (provide more detail)"

    if len(requirements.strip()) > 10000:
        return False, "Requirements must be less than 10,000 characters"

    return True, None


def validate_jira_url(url: str) -> Tuple[bool, Optional[str]]:
    """
    Validate Jira URL or ticket ID.

    Accepts:
    - Full URL: https://jira.company.com/browse/PROJ-123
    - Ticket ID only: PROJ-123

    Args:
        url: Jira URL or ticket ID

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not url or not url.strip():
        return False, "Jira URL or ticket ID cannot be empty"

    url = url.strip()

    # Pattern 1: Full URL
    url_pattern = r'https?://[a-zA-Z0-9.-]+/browse/[A-Z]+-\d+'
    if re.match(url_pattern, url):
        return True, None

    # Pattern 2: Ticket ID only (PROJ-123)
    ticket_pattern = r'^[A-Z]+-\d+$'
    if re.match(ticket_pattern, url):
        return True, None

    return False, "Invalid Jira URL or ticket ID. Expected format: PROJ-123 or https://jira.company.com/browse/PROJ-123"


def validate_file_upload(file) -> Tuple[bool, Optional[str]]:
    """
    Validate uploaded file.

    Args:
        file: Streamlit UploadedFile object

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not file:
        return False, "No file uploaded"

    # Check file extension
    allowed_extensions = ['.pdf', '.docx', '.doc', '.txt', '.md']
    file_ext = '.' + file.name.rsplit('.', 1)[-1].lower() if '.' in file.name else ''

    if file_ext not in allowed_extensions:
        return False, f"Invalid file type. Allowed: {', '.join(allowed_extensions)}"

    # Check file size (50 MB max)
    max_size = 50 * 1024 * 1024  # 50 MB
    if file.size and file.size > max_size:
        return False, f"File too large. Maximum size: 50 MB"

    return True, None


def validate_ai_config(config: dict) -> Tuple[bool, Optional[str]]:
    """
    Validate AI configuration.

    Args:
        config: AI configuration dictionary

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not config.get('model'):
        return False, "Please select an AI model"

    temperature = config.get('temperature')
    if temperature is not None:
        if not (0.0 <= temperature <= 1.0):
            return False, "Temperature must be between 0.0 and 1.0"

    max_cases = config.get('max_test_cases')
    if max_cases is not None:
        if not (1 <= max_cases <= 100):
            return False, "Max test cases must be between 1 and 100"

    return True, None


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename for safe storage.

    Args:
        filename: Original filename

    Returns:
        Sanitized filename
    """
    # Remove potentially dangerous characters
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)

    # Limit length
    if len(filename) > 255:
        name, ext = filename.rsplit('.', 1) if '.' in filename else (filename, '')
        filename = name[:250] + ('.' + ext if ext else '')

    return filename


def format_file_size(size_bytes: int) -> str:
    """
    Format file size in human-readable format.

    Args:
        size_bytes: File size in bytes

    Returns:
        Formatted string (e.g., "2.5 MB")
    """
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} TB"


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    Truncate text to maximum length.

    Args:
        text: Text to truncate
        max_length: Maximum length
        suffix: Suffix to add if truncated

    Returns:
        Truncated text
    """
    if len(text) <= max_length:
        return text

    return text[:max_length - len(suffix)] + suffix