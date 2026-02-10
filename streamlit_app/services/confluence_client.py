"""
Confluence API Client
Real-time integration with Confluence using Atlassian Python API.

Production-ready with:
- Error handling
- Content extraction from HTML
- Search functionality
- Detailed logging
"""

from typing import Dict, List, Optional
import logging
import re
from atlassian import Confluence
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class ConfluenceClient:
    """
    Production Confluence API client using atlassian-python-api.
    
    Supports:
    - Fetch page by ID
    - Fetch page by URL
    - Search pages by query
    - Extract clean text from HTML content
    """

    def __init__(self, confluence_url: str, email: str, api_token: str):
        """
        Initialize Confluence client with authentication.

        Args:
            confluence_url: Confluence instance URL (e.g., https://company.atlassian.net/wiki)
            email: User email
            api_token: API token (same as Jira token for Atlassian Cloud)

        Raises:
            ValueError: If credentials are invalid
            ConnectionError: If cannot connect to Confluence
        """
        if not confluence_url or not email or not api_token:
            raise ValueError("Confluence credentials (URL, email, API token) are required")

        self.confluence_url = confluence_url.rstrip('/')
        self.email = email
        self.api_token = api_token

        try:
            # Initialize Confluence client
            self.confluence = Confluence(
                url=self.confluence_url,
                username=self.email,
                password=self.api_token,
                cloud=True  # Set True for Atlassian Cloud
            )

            # Test connection
            self._test_connection()

            logger.info(f"✅ Confluence client connected: {self.confluence_url}")

        except Exception as e:
            logger.error(f"Failed to connect to Confluence: {e}")
            raise ConnectionError(f"Cannot connect to Confluence: {str(e)}")

    def _test_connection(self):
        """
        Test Confluence connection.

        Raises:
            ConnectionError: If connection fails
        """
        try:
            # Simple API call to verify connection
            self.confluence.get_all_spaces(limit=1)
            logger.info("Confluence connection validated successfully")
        except Exception as e:
            raise ConnectionError(f"Confluence authentication failed: {str(e)}")

    def fetch_page(self, page_identifier: str) -> Optional[Dict]:
        """
        Fetch Confluence page by ID or URL.

        Accepts:
        - Page ID: "123456"
        - Full URL: "https://confluence.company.com/pages/viewpage.action?pageId=123456"

        Args:
            page_identifier: Page ID or URL

        Returns:
            Dictionary with page content:
            {
                "id": "123456",
                "title": "Page Title",
                "content": "Cleaned text content",
                "content_html": "Original HTML content",
                "space": {"key": "SPACE", "name": "Space Name"},
                "version": 5,
                "created": "2024-01-15T10:30:00.000Z",
                "updated": "2024-02-05T14:20:00.000Z"
            }

        Raises:
            ValueError: If page not found
        """
        try:
            # Extract page ID from URL or use directly
            page_id = self._extract_page_id(page_identifier)

            logger.info(f"Fetching Confluence page: {page_id}")

            # Fetch page with content
            page = self.confluence.get_page_by_id(
                page_id=page_id,
                expand='body.storage,space,version'
            )

            if not page:
                raise ValueError(f"Page not found: {page_id}")

            # Extract HTML content
            content_html = page.get('body', {}).get('storage', {}).get('value', '')

            # Clean HTML to get plain text
            content_text = self._html_to_text(content_html)

            # Build structured response
            result = {
                "id": page['id'],
                "title": page.get('title', ''),
                "content": content_text,
                "content_html": content_html,
                "space": {
                    "key": page.get('space', {}).get('key', ''),
                    "name": page.get('space', {}).get('name', '')
                },
                "version": page.get('version', {}).get('number', 1),
                "created": page.get('history', {}).get('createdDate', ''),
                "updated": page.get('version', {}).get('when', '')
            }

            logger.info(f"✅ Successfully fetched Confluence page: {page_id}")
            return result

        except Exception as e:
            logger.error(f"Failed to fetch Confluence page '{page_identifier}': {e}")
            raise ValueError(f"Failed to fetch Confluence page: {str(e)}")

    def search_pages(
        self,
        query: str,
        space: Optional[str] = None,
        max_results: int = 20
    ) -> List[Dict]:
        """
        Search Confluence pages by text query.

        Args:
            query: Search query text
            space: Optional space key to limit search
            max_results: Maximum results to return

        Returns:
            List of page dictionaries (simplified)

        Example:
            client.search_pages("requirements", space="PROJ")
        """
        try:
            logger.info(f"Searching Confluence: '{query}' (space: {space})")

            # Build CQL query
            cql = f'text ~ "{query}"'
            if space:
                cql += f' AND space = {space}'
            cql += ' AND type = page'

            # Execute search
            results = self.confluence.cql(cql, limit=max_results)

            pages = results.get('results', [])

            # Simplify page data
            simplified_pages = []
            for page in pages:
                content = page.get('content', {})
                simplified_pages.append({
                    "id": content.get('id', ''),
                    "title": content.get('title', ''),
                    "space": content.get('space', {}).get('key', ''),
                    "excerpt": page.get('excerpt', '')
                })

            logger.info(f"Found {len(simplified_pages)} pages")
            return simplified_pages

        except Exception as e:
            logger.error(f"Confluence search failed: {e}")
            raise ValueError(f"Failed to search Confluence: {str(e)}")

    def get_space_pages(self, space_key: str, max_results: int = 50) -> List[Dict]:
        """
        Get all pages in a Confluence space.

        Args:
            space_key: Space key (e.g., "PROJ")
            max_results: Maximum pages to return

        Returns:
            List of page dictionaries
        """
        try:
            logger.info(f"Fetching pages for space: {space_key}")

            pages = self.confluence.get_all_pages_from_space(
                space=space_key,
                limit=max_results,
                expand='version'
            )

            simplified_pages = []
            for page in pages:
                simplified_pages.append({
                    "id": page.get('id', ''),
                    "title": page.get('title', ''),
                    "space": space_key
                })

            logger.info(f"Found {len(simplified_pages)} pages in space {space_key}")
            return simplified_pages

        except Exception as e:
            logger.error(f"Failed to fetch space pages: {e}")
            raise ValueError(f"Failed to fetch space pages: {str(e)}")

    def _extract_page_id(self, identifier: str) -> str:
        """
        Extract page ID from URL or return ID as-is.

        Supports multiple URL formats:
        - Old: https://confluence.company.com/pages/viewpage.action?pageId=123456
        - New Cloud: https://company.atlassian.net/wiki/spaces/SPACE/pages/123456/Page+Title
        - Direct ID: 123456

        Args:
            identifier: Page ID or URL

        Returns:
            Page ID

        Raises:
            ValueError: If identifier is invalid
        """
        identifier = identifier.strip()

        # Pattern 1: URL with pageId parameter (old format)
        # e.g., https://confluence.company.com/pages/viewpage.action?pageId=123456
        url_match = re.search(r'pageId[=/](\d+)', identifier)
        if url_match:
            return url_match.group(1)

        # Pattern 2: Confluence Cloud URL with /pages/{id}/ format
        # e.g., https://company.atlassian.net/wiki/spaces/SPACE/pages/123456/Page+Title
        cloud_match = re.search(r'/pages/(\d+)(?:/|$)', identifier)
        if cloud_match:
            return cloud_match.group(1)

        # Pattern 3: Numeric ID only
        if identifier.isdigit():
            return identifier

        raise ValueError(
            f"Invalid Confluence identifier: {identifier}. "
            "Expected format: '123456', 'https://company.atlassian.net/wiki/spaces/SPACE/pages/123456/Title', "
            "or 'https://confluence.company.com/pages/viewpage.action?pageId=123456'"
        )

    def _html_to_text(self, html_content: str) -> str:
        """
        Convert Confluence HTML content to clean plain text.

        Removes:
        - HTML tags
        - Confluence macros
        - Extra whitespace

        Args:
            html_content: HTML content from Confluence

        Returns:
            Cleaned plain text
        """
        if not html_content:
            return ""

        try:
            # Parse HTML
            soup = BeautifulSoup(html_content, 'html.parser')

            # Remove script and style elements
            for element in soup(['script', 'style']):
                element.decompose()

            # Get text
            text = soup.get_text()

            # Clean up whitespace
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = '\n'.join(chunk for chunk in chunks if chunk)

            return text

        except Exception as e:
            logger.warning(f"Failed to parse HTML, returning raw content: {e}")
            # Fallback: Remove basic HTML tags with regex
            text = re.sub(r'<[^>]+>', '', html_content)
            return text.strip()

    def validate_credentials(self) -> bool:
        """
        Validate Confluence credentials.

        Returns:
            True if credentials are valid, False otherwise
        """
        try:
            self.confluence.get_all_spaces(limit=1)
            logger.info("✅ Confluence credentials valid")
            return True
        except Exception as e:
            logger.error(f"❌ Confluence credentials invalid: {e}")
            return False


def create_confluence_client_from_env() -> ConfluenceClient:
    """
    Create Confluence client from environment variables.

    Reads from .env or Streamlit secrets:
    - CONFLUENCE_URL
    - CONFLUENCE_EMAIL
    - CONFLUENCE_API_TOKEN

    Returns:
        Initialized ConfluenceClient

    Raises:
        ValueError: If required environment variables missing
    """
    import os
    import streamlit as st

    # Try Streamlit secrets first, then environment variables
    confluence_url = st.secrets.get("CONFLUENCE_URL") or os.getenv("CONFLUENCE_URL")
    confluence_email = st.secrets.get("CONFLUENCE_EMAIL") or os.getenv("CONFLUENCE_EMAIL")
    confluence_token = st.secrets.get("CONFLUENCE_API_TOKEN") or os.getenv("CONFLUENCE_API_TOKEN")

    if not confluence_url or not confluence_email or not confluence_token:
        raise ValueError(
            "Confluence credentials not configured. "
            "Set CONFLUENCE_URL, CONFLUENCE_EMAIL, and CONFLUENCE_API_TOKEN in .env or .streamlit/secrets.toml"
        )

    return ConfluenceClient(
        confluence_url=confluence_url,
        email=confluence_email,
        api_token=confluence_token
    )