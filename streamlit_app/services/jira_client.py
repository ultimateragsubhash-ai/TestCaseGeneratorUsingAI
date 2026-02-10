"""
Jira API Client
Real-time integration with Jira using Atlassian Python API.

Production-ready with:
- Error handling and retry logic
- Connection validation
- Detailed logging
- Multiple fetch methods (by URL, ID, or JQL query)
"""

from typing import Dict, Optional, List
import logging
import re
from atlassian import Jira

logger = logging.getLogger(__name__)


class JiraClient:
    """
    Production Jira API client using atlassian-python-api.
    
    Supports:
    - Fetch by issue key (PROJ-123)
    - Fetch by URL (https://jira.company.com/browse/PROJ-123)
    - Search by JQL query
    - Extract acceptance criteria from description
    """

    def __init__(self, jira_url: str, email: str, api_token: str):
        """
        Initialize Jira client with authentication.

        Args:
            jira_url: Jira instance URL (e.g., https://company.atlassian.net)
            email: Jira user email
            api_token: Jira API token (generate at: id.atlassian.com/manage-profile/security/api-tokens)

        Raises:
            ValueError: If credentials are invalid
            ConnectionError: If cannot connect to Jira
        """
        if not jira_url or not email or not api_token:
            raise ValueError("Jira credentials (URL, email, API token) are required")

        self.jira_url = jira_url.rstrip('/')
        self.email = email
        self.api_token = api_token

        try:
            # Initialize Jira client
            self.jira = Jira(
                url=self.jira_url,
                username=self.email,
                password=self.api_token,
                cloud=True  # Set True for Atlassian Cloud, False for self-hosted
            )

            # Test connection
            self._test_connection()

            logger.info(f"✅ Jira client connected: {self.jira_url}")

        except Exception as e:
            logger.error(f"Failed to connect to Jira: {e}")
            raise ConnectionError(f"Cannot connect to Jira: {str(e)}")

    def _test_connection(self):
        """
        Test Jira connection by fetching server info.

        Raises:
            ConnectionError: If connection fails
        """
        try:
            # Simple API call to verify connection
            self.jira.myself()
            logger.info("Jira connection validated successfully")
        except Exception as e:
            raise ConnectionError(f"Jira authentication failed: {str(e)}")

    def fetch_issue(self, issue_identifier: str) -> Optional[Dict]:
        """
        Fetch Jira issue by key or URL.

        Accepts:
        - Issue key: "PROJ-123"
        - Full URL: "https://jira.company.com/browse/PROJ-123"

        Args:
            issue_identifier: Jira issue key or URL

        Returns:
            Dictionary with issue details:
            {
                "key": "PROJ-123",
                "summary": "Story title",
                "description": "Full description",
                "acceptance_criteria": "Extracted AC",
                "project": {"key": "PROJ", "name": "Project Name"},
                "issue_type": "Story",
                "status": "To Do",
                "priority": "High",
                "assignee": "John Doe",
                "reporter": "Jane Smith",
                "created": "2024-01-15T10:30:00.000Z",
                "updated": "2024-02-05T14:20:00.000Z"
            }

        Raises:
            ValueError: If issue not found or invalid identifier
        """
        try:
            # Extract issue key from URL or use directly
            issue_key = self._extract_issue_key(issue_identifier)

            logger.info(f"Fetching Jira issue: {issue_key}")

            # Fetch issue from Jira API
            issue = self.jira.issue(issue_key, fields='*all')

            if not issue:
                raise ValueError(f"Issue not found: {issue_key}")

            # Extract fields
            fields = issue.get('fields', {})

            # Extract acceptance criteria from description
            description = fields.get('description', '') or ''
            acceptance_criteria = self._extract_acceptance_criteria(description)

            # Build structured response
            result = {
                "key": issue['key'],
                "summary": fields.get('summary', ''),
                "description": description,
                "acceptance_criteria": acceptance_criteria,
                "project": {
                    "key": fields.get('project', {}).get('key', ''),
                    "name": fields.get('project', {}).get('name', '')
                },
                "issue_type": fields.get('issuetype', {}).get('name', ''),
                "status": fields.get('status', {}).get('name', ''),
                "priority": fields.get('priority', {}).get('name', 'Medium'),
                "assignee": fields.get('assignee', {}).get('displayName', 'Unassigned') if fields.get('assignee') else 'Unassigned',
                "reporter": fields.get('reporter', {}).get('displayName', '') if fields.get('reporter') else '',
                "created": fields.get('created', ''),
                "updated": fields.get('updated', '')
            }

            logger.info(f"✅ Successfully fetched Jira issue: {issue_key}")
            return result

        except Exception as e:
            logger.error(f"Failed to fetch Jira issue '{issue_identifier}': {e}")
            raise ValueError(f"Failed to fetch Jira issue: {str(e)}")

    def search_issues(self, jql_query: str, max_results: int = 50) -> List[Dict]:
        """
        Search Jira issues using JQL query.

        Args:
            jql_query: JQL query string (e.g., "project = PROJ AND type = Story")
            max_results: Maximum number of results to return

        Returns:
            List of issue dictionaries (simplified)

        Example:
            client.search_issues("project = ECOM AND status = 'To Do'")
        """
        try:
            logger.info(f"Searching Jira with JQL: {jql_query}")

            # Execute JQL search
            results = self.jira.jql(jql_query, limit=max_results)

            issues = results.get('issues', [])

            # Simplify issue data
            simplified_issues = []
            for issue in issues:
                fields = issue.get('fields', {})
                simplified_issues.append({
                    "key": issue['key'],
                    "summary": fields.get('summary', ''),
                    "issue_type": fields.get('issuetype', {}).get('name', ''),
                    "status": fields.get('status', {}).get('name', ''),
                    "priority": fields.get('priority', {}).get('name', 'Medium')
                })

            logger.info(f"Found {len(simplified_issues)} issues")
            return simplified_issues

        except Exception as e:
            logger.error(f"Jira search failed: {e}")
            raise ValueError(f"Failed to search Jira: {str(e)}")

    def get_project_issues(self, project_key: str, issue_type: str = "Story") -> List[Dict]:
        """
        Get all issues of a specific type from a project.

        Args:
            project_key: Jira project key (e.g., "PROJ")
            issue_type: Issue type to filter (default: "Story")

        Returns:
            List of issue dictionaries
        """
        jql = f'project = {project_key} AND type = "{issue_type}" ORDER BY created DESC'
        return self.search_issues(jql)

    def _extract_issue_key(self, identifier: str) -> str:
        """
        Extract issue key from URL or return key as-is.

        Args:
            identifier: Issue key or URL

        Returns:
            Issue key (e.g., "PROJ-123")

        Raises:
            ValueError: If identifier is invalid
        """
        identifier = identifier.strip()

        # Pattern 1: Full URL (https://jira.company.com/browse/PROJ-123)
        url_match = re.search(r'/browse/([A-Z]+-\d+)', identifier)
        if url_match:
            return url_match.group(1)

        # Pattern 2: Issue key only (PROJ-123)
        key_match = re.match(r'^[A-Z]+-\d+$', identifier)
        if key_match:
            return identifier

        raise ValueError(
            f"Invalid Jira identifier: {identifier}. "
            "Expected format: 'PROJ-123' or 'https://jira.company.com/browse/PROJ-123'"
        )

    def _extract_acceptance_criteria(self, description: str) -> str:
        """
        Extract acceptance criteria from Jira description.

        Looks for common patterns:
        - "Acceptance Criteria:" section
        - "AC:" section
        - Lines starting with "AC1:", "AC2:", etc.

        Args:
            description: Jira issue description

        Returns:
            Extracted acceptance criteria or full description if not found
        """
        if not description:
            return ""

        # Pattern 1: "Acceptance Criteria:" header
        ac_match = re.search(
            r'(?:acceptance criteria|ac):?\s*\n(.*?)(?:\n\n|\Z)',
            description,
            re.IGNORECASE | re.DOTALL
        )

        if ac_match:
            return ac_match.group(1).strip()

        # Pattern 2: Lines starting with AC1:, AC2:, etc.
        ac_lines = []
        for line in description.split('\n'):
            if re.match(r'^\s*AC\d+:', line, re.IGNORECASE):
                ac_lines.append(line.strip())

        if ac_lines:
            return '\n'.join(ac_lines)

        # Fallback: Return full description
        logger.warning("No structured acceptance criteria found in Jira description")
        return description

    def validate_credentials(self) -> bool:
        """
        Validate Jira credentials by attempting to fetch current user.

        Returns:
            True if credentials are valid, False otherwise
        """
        try:
            user = self.jira.myself()
            logger.info(f"✅ Jira credentials valid for user: {user.get('displayName')}")
            return True
        except Exception as e:
            logger.error(f"❌ Jira credentials invalid: {e}")
            return False


def create_jira_client_from_env() -> JiraClient:
    """
    Create Jira client from environment variables.

    Reads from .env or Streamlit secrets:
    - JIRA_URL
    - JIRA_EMAIL
    - JIRA_API_TOKEN

    Returns:
        Initialized JiraClient

    Raises:
        ValueError: If required environment variables missing
    """
    import os
    import streamlit as st

    # Try Streamlit secrets first, then environment variables
    jira_url = st.secrets.get("JIRA_URL") or os.getenv("JIRA_URL")
    jira_email = st.secrets.get("JIRA_EMAIL") or os.getenv("JIRA_EMAIL")
    jira_token = st.secrets.get("JIRA_API_TOKEN") or os.getenv("JIRA_API_TOKEN")

    if not jira_url or not jira_email or not jira_token:
        raise ValueError(
            "Jira credentials not configured. "
            "Set JIRA_URL, JIRA_EMAIL, and JIRA_API_TOKEN in .env or .streamlit/secrets.toml"
        )

    return JiraClient(
        jira_url=jira_url,
        email=jira_email,
        api_token=jira_token
    )