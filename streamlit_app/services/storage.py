"""
Local JSON Storage Service for POC
Manages projects, stories, documents, and test cases using JSON files.

For production, replace this with PostgreSQL database.
"""

import json
import uuid
from pathlib import Path
from typing import List, Dict, Optional, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class LocalStorage:
    """Simple JSON-based storage for POC - simulates database operations"""

    def __init__(self, data_dir: str = "data/poc_data"):
        """
        Initialize local storage with JSON files.

        Args:
            data_dir: Directory for JSON storage files
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # Define JSON file paths
        self.projects_file = self.data_dir / "projects.json"
        self.stories_file = self.data_dir / "stories.json"
        self.documents_file = self.data_dir / "documents.json"
        self.test_cases_file = self.data_dir / "test_cases.json"

        # Initialize files if they don't exist
        self._init_files()

    def _init_files(self):
        """Initialize JSON files with empty arrays if they don't exist"""
        for file in [self.projects_file, self.stories_file,
                     self.documents_file, self.test_cases_file]:
            if not file.exists():
                with open(file, 'w') as f:
                    json.dump({file.stem: []}, f, indent=2)
                logger.info(f"Initialized {file.name}")

    # ==================== PROJECTS ====================

    def create_project(self, name: str, description: str = "") -> Dict:
        """
        Create a new project.

        Args:
            name: Project name
            description: Project description

        Returns:
            Created project dictionary
        """
        projects = self._load_projects()

        project = {
            "id": f"proj_{uuid.uuid4().hex[:8]}",
            "name": name,
            "description": description,
            "created_at": datetime.utcnow().isoformat() + "Z"
        }

        projects.append(project)
        self._save_projects(projects)

        logger.info(f"Created project: {project['id']} - {name}")
        return project

    def get_projects(self) -> List[Dict]:
        """Get all projects"""
        return self._load_projects()

    def get_project(self, project_id: str) -> Optional[Dict]:
        """Get project by ID"""
        projects = self._load_projects()
        return next((p for p in projects if p['id'] == project_id), None)

    def update_project(self, project_id: str, name: str = None, description: str = None) -> Optional[Dict]:
        """Update project details"""
        projects = self._load_projects()

        for project in projects:
            if project['id'] == project_id:
                if name:
                    project['name'] = name
                if description is not None:
                    project['description'] = description
                project['updated_at'] = datetime.utcnow().isoformat() + "Z"

                self._save_projects(projects)
                logger.info(f"Updated project: {project_id}")
                return project

        return None

    def delete_project(self, project_id: str) -> bool:
        """
        Delete project and all associated data (stories, documents, test cases).

        Cascade deletes:
        1. All stories in this project
        2. All documents linked to this project
        3. All test cases for those stories

        Args:
            project_id: Project ID to delete

        Returns:
            True if deleted, False if not found
        """
        projects = self._load_projects()
        original_count = len(projects)

        # Remove project
        projects = [p for p in projects if p['id'] != project_id]

        if len(projects) == original_count:
            return False  # Project not found

        self._save_projects(projects)

        # Get all story IDs for this project (need this for test case deletion)
        stories = self._load_stories()
        story_ids_to_delete = [s['id'] for s in stories if s['project_id'] == project_id]

        # Cascade delete: Remove associated stories
        stories = [s for s in stories if s['project_id'] != project_id]
        self._save_stories(stories)

        # Cascade delete: Remove associated documents
        documents = self._load_documents()
        documents = [d for d in documents if d['project_id'] != project_id]
        self._save_documents(documents)

        # Cascade delete: Remove test cases for deleted stories
        test_cases = self._load_test_cases()
        test_cases = [tc for tc in test_cases if tc.get('story_id') not in story_ids_to_delete]
        self._save_test_cases(test_cases)

        logger.info(f"Deleted project {project_id} and all associated data (stories, documents, test cases)")
        return True

    # ==================== STORIES ====================

    def create_story(
        self,
        project_id: str,
        title: str,
        requirements: str,
        source_type: str = "manual",
        jira_url: Optional[str] = None,
        jira_id: Optional[str] = None,
        confluence_url: Optional[str] = None,
        confluence_id: Optional[str] = None,
        uploaded_file_path: Optional[str] = None
    ) -> Dict:
        """
        Create a new story.

        Args:
            project_id: Parent project ID
            title: Story title
            requirements: Requirements/acceptance criteria
            source_type: Source of requirements ("manual", "jira", "confluence", "upload")
            jira_url: Optional Jira ticket URL
            jira_id: Optional Jira ticket ID
            confluence_url: Optional Confluence page URL
            confluence_id: Optional Confluence page ID
            uploaded_file_path: Optional path to uploaded file for RAG processing

        Returns:
            Created story dictionary
        """
        stories = self._load_stories()

        story = {
            "id": f"story_{uuid.uuid4().hex[:8]}",
            "project_id": project_id,
            "title": title,
            "requirements": requirements,
            "source_type": source_type,
            "jira_url": jira_url,
            "jira_id": jira_id,
            "confluence_url": confluence_url,
            "confluence_id": confluence_id,
            "uploaded_file_path": uploaded_file_path,
            "created_at": datetime.utcnow().isoformat() + "Z"
        }

        stories.append(story)
        self._save_stories(stories)

        logger.info(f"Created story: {story['id']} - {title}")
        return story

    def get_stories(self, project_id: Optional[str] = None) -> List[Dict]:
        """
        Get stories, optionally filtered by project.

        Args:
            project_id: Optional project ID to filter by

        Returns:
            List of stories
        """
        stories = self._load_stories()

        if project_id:
            return [s for s in stories if s['project_id'] == project_id]

        return stories

    def get_story(self, story_id: str) -> Optional[Dict]:
        """Get story by ID"""
        stories = self._load_stories()
        return next((s for s in stories if s['id'] == story_id), None)

    def update_story(
        self,
        story_id: str,
        title: str = None,
        requirements: str = None
    ) -> Optional[Dict]:
        """Update story details"""
        stories = self._load_stories()

        for story in stories:
            if story['id'] == story_id:
                if title:
                    story['title'] = title
                if requirements:
                    story['requirements'] = requirements
                story['updated_at'] = datetime.utcnow().isoformat() + "Z"

                self._save_stories(stories)
                logger.info(f"Updated story: {story_id}")
                return story

        return None

    def delete_story(self, story_id: str) -> bool:
        """
        Delete story and associated test cases.

        Args:
            story_id: Story ID to delete

        Returns:
            True if deleted, False if not found
        """
        stories = self._load_stories()
        original_count = len(stories)

        stories = [s for s in stories if s['id'] != story_id]

        if len(stories) == original_count:
            return False

        self._save_stories(stories)

        # Cascade delete: Remove test cases
        test_cases = self._load_test_cases()
        test_cases = [tc for tc in test_cases if tc['story_id'] != story_id]
        self._save_test_cases(test_cases)

        # Cascade delete: Remove story-specific documents
        documents = self._load_documents()
        documents = [d for d in documents if d.get('story_id') != story_id]
        self._save_documents(documents)

        logger.info(f"Deleted story {story_id} and associated data")
        return True

    # ==================== DOCUMENTS ====================

    def register_document(
        self,
        project_id: str,
        story_id: Optional[str],
        document_id: str,  # SHA-256 hash from cache_service
        file_name: str,
        file_type: str,
        doc_type: str,
        chunk_count: int = 0,
        file_size_bytes: int = 0,
        scope: str = "project"
    ) -> Dict:
        """
        Register a document in the knowledge base.

        Links the cached document (from app/services/cache_service) to a project/story.

        Args:
            project_id: Parent project ID
            story_id: Optional story ID (None = project-level document)
            document_id: SHA-256 hash from cache_service
            file_name: Original filename
            file_type: File extension (pdf, txt, etc.)
            doc_type: Document type (requirements, architecture, api, other)
            chunk_count: Number of chunks processed
            file_size_bytes: File size in bytes
            scope: "project" or "story"

        Returns:
            Created document registry entry
        """
        documents = self._load_documents()

        doc = {
            "id": f"doc_{uuid.uuid4().hex[:8]}",
            "project_id": project_id,
            "story_id": story_id,
            "document_id": document_id,  # Links to cache_service
            "file_name": file_name,
            "file_type": file_type,
            "doc_type": doc_type,
            "chunk_count": chunk_count,
            "file_size_bytes": file_size_bytes,
            "scope": scope,
            "uploaded_at": datetime.utcnow().isoformat() + "Z"
        }

        documents.append(doc)
        self._save_documents(documents)

        logger.info(f"Registered document: {doc['id']} - {file_name} (scope: {scope})")
        return doc

    def get_documents(
        self,
        project_id: Optional[str] = None,
        story_id: Optional[str] = None,
        doc_type: Optional[str] = None
    ) -> List[Dict]:
        """
        Get documents with optional filtering.

        Document hierarchy:
        - If story_id provided: Returns story-specific + project-level docs
        - If only project_id: Returns all project docs
        - If doc_type: Filters by document type

        Args:
            project_id: Filter by project
            story_id: Filter by story (also includes project-level docs)
            doc_type: Filter by document type

        Returns:
            List of matching documents
        """
        documents = self._load_documents()

        # Filter by story (includes project-level docs)
        if story_id:
            # Get the story's project_id
            story = self.get_story(story_id)
            if story:
                project_id = story['project_id']

            # Return story-specific + project-level docs
            documents = [
                d for d in documents
                if (d.get('story_id') == story_id) or
                   (d['project_id'] == project_id and d.get('story_id') is None)
            ]

        # Filter by project only
        elif project_id:
            documents = [d for d in documents if d['project_id'] == project_id]

        # Filter by document type
        if doc_type:
            documents = [d for d in documents if d['doc_type'] == doc_type]

        return documents

    def get_document(self, doc_id: str) -> Optional[Dict]:
        """Get document by ID"""
        documents = self._load_documents()
        return next((d for d in documents if d['id'] == doc_id), None)

    def delete_document(self, doc_id: str) -> bool:
        """
        Delete document from registry.

        Note: This only removes from registry. The actual cached document
        in app/services/cache_service is NOT deleted (may be shared).

        Args:
            doc_id: Document ID to delete

        Returns:
            True if deleted, False if not found
        """
        documents = self._load_documents()
        original_count = len(documents)

        documents = [d for d in documents if d['id'] != doc_id]

        if len(documents) == original_count:
            return False

        self._save_documents(documents)
        logger.info(f"Deleted document from registry: {doc_id}")
        return True

    # ==================== TEST CASES ====================

    def save_test_cases(self, story_id: str, test_cases: List[Dict]) -> int:
        """
        Save generated test cases for a story.

        Replaces any existing test cases for this story.

        Args:
            story_id: Story ID
            test_cases: List of test case dictionaries

        Returns:
            Number of test cases saved
        """
        all_test_cases = self._load_test_cases()

        # Remove existing test cases for this story
        all_test_cases = [tc for tc in all_test_cases if tc.get('story_id') != story_id]

        # Add new test cases with IDs and metadata
        for tc in test_cases:
            tc['id'] = f"tc_{uuid.uuid4().hex[:8]}"
            tc['story_id'] = story_id
            tc['generated_at'] = datetime.utcnow().isoformat() + "Z"
            tc['approval_status'] = 'draft'  # Initial status

            all_test_cases.append(tc)

        self._save_test_cases(all_test_cases)
        logger.info(f"Saved {len(test_cases)} test cases for story {story_id}")

        return len(test_cases)

    def get_test_cases(self, story_id: str) -> List[Dict]:
        """Get all test cases for a story"""
        test_cases = self._load_test_cases()
        return [tc for tc in test_cases if tc.get('story_id') == story_id]

    def get_test_case(self, test_case_id: str) -> Optional[Dict]:
        """Get test case by ID"""
        test_cases = self._load_test_cases()
        return next((tc for tc in test_cases if tc['id'] == test_case_id), None)

    def update_test_case(self, test_case_id: str, updates: Dict) -> Optional[Dict]:
        """
        Update a test case.

        Args:
            test_case_id: Test case ID
            updates: Dictionary of fields to update

        Returns:
            Updated test case or None if not found
        """
        test_cases = self._load_test_cases()

        for tc in test_cases:
            if tc['id'] == test_case_id:
                tc.update(updates)
                tc['updated_at'] = datetime.utcnow().isoformat() + "Z"

                self._save_test_cases(test_cases)
                logger.info(f"Updated test case: {test_case_id}")
                return tc

        return None

    def delete_test_case(self, test_case_id: str) -> bool:
        """Delete a single test case"""
        test_cases = self._load_test_cases()
        original_count = len(test_cases)

        test_cases = [tc for tc in test_cases if tc['id'] != test_case_id]

        if len(test_cases) == original_count:
            return False

        self._save_test_cases(test_cases)
        logger.info(f"Deleted test case: {test_case_id}")
        return True

    def delete_test_cases_for_story(self, story_id: str) -> int:
        """
        Delete all test cases for a story.
        
        Args:
            story_id: Story ID
            
        Returns:
            Number of test cases deleted
        """
        test_cases = self._load_test_cases()
        original_count = len(test_cases)
        
        test_cases = [tc for tc in test_cases if tc.get('story_id') != story_id]
        deleted_count = original_count - len(test_cases)
        
        self._save_test_cases(test_cases)
        logger.info(f"Deleted {deleted_count} test cases for story: {story_id}")
        return deleted_count

    def get_test_case_stats(self, story_id: str) -> Dict:
        """
        Get statistics about test cases for a story.

        Returns:
            Dictionary with counts by type
        """
        test_cases = self.get_test_cases(story_id)

        return {
            "total": len(test_cases),
            "positive": len([tc for tc in test_cases if tc.get('test_type') == 'Positive']),
            "negative": len([tc for tc in test_cases if tc.get('test_type') == 'Negative']),
            "boundary": len([tc for tc in test_cases if tc.get('test_type') == 'Boundary'])
        }

    # ==================== APPROVAL WORKFLOW ====================

    def get_approval_status(self, story_id: str) -> str:
        """
        Get approval status for a story's test cases.

        Returns:
            "no_tests", "draft", "pending", or "approved"
        """
        test_cases = self.get_test_cases(story_id)

        if not test_cases:
            return "no_tests"

        # All test cases for a story share the same approval status
        return test_cases[0].get('approval_status', 'draft')

    def send_for_approval(self, story_id: str) -> bool:
        """
        Mark test cases as pending approval.

        Args:
            story_id: Story ID

        Returns:
            True if updated, False if no test cases found
        """
        all_test_cases = self._load_test_cases()

        updated = False
        for tc in all_test_cases:
            if tc.get('story_id') == story_id:
                tc['approval_status'] = 'pending'
                tc['sent_for_approval_at'] = datetime.utcnow().isoformat() + "Z"
                updated = True

        if updated:
            self._save_test_cases(all_test_cases)
            logger.info(f"Sent test cases for approval: {story_id}")

        return updated

    def approve_test_cases(self, story_id: str) -> bool:
        """
        Approve test cases (simulated for POC).

        Args:
            story_id: Story ID

        Returns:
            True if updated, False if no test cases found
        """
        all_test_cases = self._load_test_cases()

        updated = False
        for tc in all_test_cases:
            if tc.get('story_id') == story_id:
                tc['approval_status'] = 'approved'
                tc['approved_at'] = datetime.utcnow().isoformat() + "Z"
                updated = True

        if updated:
            self._save_test_cases(all_test_cases)
            logger.info(f"Approved test cases: {story_id}")

        return updated

    def mark_uploaded_to_testrail(self, story_id: str, suite_id: str = None) -> bool:
        """
        Mark test cases as uploaded to TestRail.

        Args:
            story_id: Story ID
            suite_id: Optional TestRail suite ID

        Returns:
            True if updated, False if no test cases found
        """
        all_test_cases = self._load_test_cases()

        updated = False
        for tc in all_test_cases:
            if tc.get('story_id') == story_id:
                tc['uploaded_to_testrail'] = True
                tc['uploaded_at'] = datetime.utcnow().isoformat() + "Z"
                if suite_id:
                    tc['testrail_suite_id'] = suite_id
                updated = True

        if updated:
            self._save_test_cases(all_test_cases)
            logger.info(f"Marked test cases as uploaded to TestRail: {story_id}")

        return updated

    # ==================== INTERNAL HELPERS ====================

    def _load_projects(self) -> List[Dict]:
        """Load projects from JSON"""
        with open(self.projects_file) as f:
            return json.load(f)['projects']

    def _save_projects(self, projects: List[Dict]):
        """Save projects to JSON"""
        with open(self.projects_file, 'w') as f:
            json.dump({'projects': projects}, f, indent=2)

    def _load_stories(self) -> List[Dict]:
        """Load stories from JSON"""
        with open(self.stories_file) as f:
            return json.load(f)['stories']

    def _save_stories(self, stories: List[Dict]):
        """Save stories to JSON"""
        with open(self.stories_file, 'w') as f:
            json.dump({'stories': stories}, f, indent=2)

    def _load_documents(self) -> List[Dict]:
        """Load documents from JSON"""
        with open(self.documents_file) as f:
            return json.load(f)['documents']

    def _save_documents(self, documents: List[Dict]):
        """Save documents to JSON"""
        with open(self.documents_file, 'w') as f:
            json.dump({'documents': documents}, f, indent=2)

    def _load_test_cases(self) -> List[Dict]:
        """Load test cases from JSON"""
        with open(self.test_cases_file) as f:
            return json.load(f)['test_cases']

    def _save_test_cases(self, test_cases: List[Dict]):
        """Save test cases to JSON"""
        with open(self.test_cases_file, 'w') as f:
            json.dump({'test_cases': test_cases}, f, indent=2)

    # ==================== UTILITY METHODS ====================

    def get_project_summary(self, project_id: str) -> Dict:
        """
        Get summary statistics for a project.

        Returns:
            Dictionary with story count, document count, test case count
        """
        stories = self.get_stories(project_id)
        documents = self.get_documents(project_id=project_id)

        total_test_cases = 0
        for story in stories:
            total_test_cases += len(self.get_test_cases(story['id']))

        return {
            "project_id": project_id,
            "total_stories": len(stories),
            "total_documents": len(documents),
            "total_test_cases": total_test_cases
        }

    def get_story_summary(self, story_id: str) -> Dict:
        """
        Get summary statistics for a story.

        Returns:
            Dictionary with test case stats, approval status, document count
        """
        story = self.get_story(story_id)
        if not story:
            return {}

        documents = self.get_documents(story_id=story_id)
        stats = self.get_test_case_stats(story_id)
        approval = self.get_approval_status(story_id)

        return {
            "story_id": story_id,
            "title": story['title'],
            "documents_available": len(documents),
            "test_cases": stats,
            "approval_status": approval
        }

    def reset_approval_status(self, story_id: str) -> bool:
        """
        Reset approval status back to draft (for regeneration).

        Args:
            story_id: Story ID

        Returns:
            True if reset, False if no test cases found
        """
        all_test_cases = self._load_test_cases()

        updated = False
        for tc in all_test_cases:
            if tc.get('story_id') == story_id:
                tc['approval_status'] = 'draft'
                tc.pop('sent_for_approval_at', None)
                tc.pop('approved_at', None)
                tc.pop('uploaded_to_testrail', None)
                tc.pop('uploaded_at', None)
                tc.pop('testrail_suite_id', None)
                updated = True

        if updated:
            self._save_test_cases(all_test_cases)
            logger.info(f"Reset approval status for story: {story_id}")

        return updated

    def clear_all_data(self):
        """
        Clear all data (for testing/demo purposes).

        WARNING: This deletes all projects, stories, documents, and test cases!
        """
        self._save_projects([])
        self._save_stories([])
        self._save_documents([])
        self._save_test_cases([])

        logger.warning("Cleared all POC data!")