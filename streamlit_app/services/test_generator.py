"""
Test Generation Service - Using FastAPI Backend
Orchestrates test case generation by calling your existing FastAPI endpoints.

Architecture:
Streamlit → test_generator.py → FastAPI endpoints (main.py) → Services → OpenAI/Pinecone

This provides clean separation:
- Streamlit handles UI
- FastAPI handles business logic + RAG
- Services handle AI/ML operations
"""

import logging
import sys
import os
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
from datetime import datetime

# Add project root to path (do this once at module level)
_project_root = Path(__file__).parent.parent.parent
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))

# Import app config after path is set
from app.config import settings

from .fastapi_client import FastAPIClient
from .storage import LocalStorage
from .jira_client import create_jira_client_from_env
from .confluence_client import create_confluence_client_from_env
from .prompts import (
    build_test_generation_prompt,
    build_jira_source_info,
    build_confluence_source_info,
    get_output_schema
)
from typing import AsyncGenerator

logger = logging.getLogger(__name__)


class TestGenerationService:
    """
    Service for generating test cases.
    
    Supports two modes:
    - Direct mode (default): Calls OpenAI directly without needing FastAPI server
    - FastAPI mode: Calls FastAPI endpoints for full RAG pipeline
    
    Direct mode is simpler for POC - just needs OpenAI API key.
    """

    def __init__(self, fastapi_url: str = "http://127.0.0.1:8000", use_direct_mode: bool = False):
        """
        Initialize test generation service.

        Args:
            fastapi_url: URL of your FastAPI server (from main.py)
            use_direct_mode: If True, skip FastAPI and call OpenAI directly (default: True)
        """
        self.use_direct_mode = use_direct_mode
        self.storage = LocalStorage()
        
        if not use_direct_mode:
            self.api_client = FastAPIClient(base_url=fastapi_url)
            logger.info(f"Test generation service initialized with FastAPI at: {fastapi_url}")
        else:
            self.api_client = None
            # Initialize OpenAI client directly for direct mode
            from openai import AsyncOpenAI
            self.openai_client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
            logger.info("Test generation service initialized in DIRECT mode (no FastAPI needed)")

    # ==================== MAIN GENERATION METHODS ====================

    async def generate_from_manual(
        self,
        story_id: str,
        project_id: str,
        title: str,
        requirements: str,
        config: Dict
    ) -> Dict[str, Any]:
        """
        Generate test cases from manual text entry.

        Direct Mode Flow (simple, no FastAPI needed):
        1. Extract acceptance criteria
        2. Generate test cases with LLM directly
        3. Return results

        FastAPI Mode Flow (full RAG pipeline):
        1. Save manual text as document file
        2. Upload to FastAPI (POST /upload)
        3. Query FastAPI for RAG context
        4. Generate test cases with LLM
        5. Return results

        Args:
            story_id: Story ID
            project_id: Project ID
            title: Story title
            requirements: Requirements text
            config: AI configuration

        Returns:
            Dict with test_cases, acceptance_criteria, context_used, model
        """
        logger.info(f"Generating from manual entry for story: {story_id} (direct_mode={self.use_direct_mode})")

        try:
            # Extract acceptance criteria
            acceptance_criteria = self._extract_acceptance_criteria(requirements)
            
            if self.use_direct_mode:
                # DIRECT MODE: Call OpenAI directly without FastAPI
                return await self._generate_direct(
                    requirements=requirements,
                    story_title=title,
                    acceptance_criteria=acceptance_criteria,
                    config=config
                )
            
            # FASTAPI MODE: Full RAG pipeline
            # STEP 1: Save manual entry as document file
            manual_filename = f"manual_{story_id}.txt"
            manual_content = f"Title: {title}\n\nRequirements:\n{requirements}"

            manual_file = Path(settings.UPLOAD_DIR) / manual_filename
            manual_file.parent.mkdir(parents=True, exist_ok=True)

            with open(manual_file, 'w', encoding='utf-8') as f:
                f.write(manual_content)

            logger.info(f"Saved manual entry as: {manual_filename}")

            # STEP 2: Upload to FastAPI (triggers RAG pipeline)
            upload_result = await self.api_client.upload_document(
                file_path=manual_file,
                filename=manual_filename
            )

            logger.info(f"Uploaded to FastAPI: {upload_result.get('chunks_created')} chunks")

            # STEP 3: Register in local storage
            self.storage.register_document(
                project_id=project_id,
                story_id=story_id,
                document_id=upload_result.get('document_id', 'unknown')[:16],
                file_name=manual_filename,
                file_type='txt',
                doc_type='requirements',
                chunk_count=upload_result.get('chunks_created', 0),
                file_size_bytes=manual_file.stat().st_size,
                scope='story'
            )

            # STEP 4: Query for context using RAG
            rag_response = await self.api_client.query_documents(
                question=f"Context for test generation: {title}\n\n{requirements}",
                top_k=5
            )

            context_chunks = rag_response.get('sources', [])

            # STEP 5: Generate test cases with LLM
            generation_result = await self._generate_with_llm(
                requirements=requirements,
                story_title=title,
                acceptance_criteria=acceptance_criteria,
                context_chunks=context_chunks,
                config=config
            )

            test_cases = generation_result.get('test_cases', [])
            logger.info(f"✅ Generated {len(test_cases)} test cases from manual entry")

            return {
                "test_cases": test_cases,
                "acceptance_criteria": acceptance_criteria,
                "context_used": len(context_chunks),
                "model": config.get('model', 'gpt-4-turbo-preview'),
                "total_generated": len(test_cases),
                "coverage_matrix": generation_result.get('coverage_matrix', {}),
                "analysis_summary": generation_result.get('analysis_summary', {}),
                "recommendations": generation_result.get('recommendations', {})
            }

        except Exception as e:
            logger.error(f"Failed to generate from manual entry: {e}")
            raise

    async def generate_from_jira(
        self,
        jira_identifier: str,
        project_id: str,
        config: Dict
    ) -> Tuple[Dict[str, Any], Dict]:
        """
        Generate test cases from Jira issue.

        Flow:
        1. Fetch from Jira API (REAL)
        2. Save Jira content as document file
        3. Upload to FastAPI (POST /upload)
        4. Register in local storage
        5. Query for RAG context
        6. Generate test cases

        Args:
            jira_identifier: Jira issue key or URL
            project_id: Project ID
            config: AI configuration

        Returns:
            Tuple of (generation_result, jira_issue_data)
        """
        logger.info(f"Generating from Jira: {jira_identifier}")

        try:
            # STEP 1: Fetch from Jira (REAL API)
            jira_client = create_jira_client_from_env()
            issue = jira_client.fetch_issue(jira_identifier)

            logger.info(f"✅ Fetched Jira issue: {issue['key']}")

            # STEP 2: Save Jira content as document
            jira_filename = f"jira_{issue['key'].replace('-', '_')}.txt"
            jira_content = f"""Title: {issue['summary']}

Project: {issue['project']['name']}
Issue Type: {issue['issue_type']}
Status: {issue['status']}

Description:
{issue['description']}

Acceptance Criteria:
{issue['acceptance_criteria']}
"""

            jira_file = Path(settings.UPLOAD_DIR) / jira_filename
            jira_file.parent.mkdir(parents=True, exist_ok=True)

            with open(jira_file, 'w', encoding='utf-8') as f:
                f.write(jira_content)

            # STEP 3: Upload to FastAPI
            upload_result = await self.api_client.upload_document(
                file_path=jira_file,
                filename=jira_filename
            )

            logger.info(f"Processed Jira content: {upload_result.get('chunks_created')} chunks")

            # STEP 4: Register in storage
            self.storage.register_document(
                project_id=project_id,
                story_id=None,
                document_id=upload_result.get('document_id', 'unknown')[:16],
                file_name=jira_filename,
                file_type='txt',
                doc_type='requirements',
                chunk_count=upload_result.get('chunks_created', 0),
                file_size_bytes=jira_file.stat().st_size,
                scope='story'
            )

            # STEP 5: Query for context
            rag_response = await self.api_client.query_documents(
                question=f"Context for: {issue['summary']}\n\n{jira_content}",
                top_k=5
            )

            context_chunks = rag_response.get('sources', [])

            # STEP 6: Extract AC and generate
            full_requirements = f"{issue['description']}\n\nAcceptance Criteria:\n{issue['acceptance_criteria']}"
            acceptance_criteria = self._extract_acceptance_criteria(full_requirements)

            # Build Jira-specific source context
            jira_source_info = build_jira_source_info(issue)

            generation_result = await self._generate_with_llm(
                requirements=full_requirements,
                story_title=issue['summary'],
                acceptance_criteria=acceptance_criteria,
                context_chunks=context_chunks,
                config=config,
                source_info=jira_source_info
            )

            test_cases = generation_result.get('test_cases', [])
            logger.info(f"✅ Generated {len(test_cases)} test cases from Jira")

            return {
                "test_cases": test_cases,
                "acceptance_criteria": acceptance_criteria,
                "context_used": len(context_chunks),
                "model": config.get('model'),
                "total_generated": len(test_cases),
                "coverage_matrix": generation_result.get('coverage_matrix', {}),
                "analysis_summary": generation_result.get('analysis_summary', {}),
                "recommendations": generation_result.get('recommendations', {}),
                "jira_key": issue.get('key')
            }, issue

        except Exception as e:
            logger.error(f"Failed to generate from Jira: {e}")
            raise

    async def generate_from_confluence(
        self,
        confluence_identifier: str,
        project_id: str,
        config: Dict
    ) -> Tuple[Dict[str, Any], Dict]:
        """
        Generate test cases from Confluence page.

        Flow:
        1. Fetch from Confluence API (REAL)
        2. Save content as document file
        3. Upload to FastAPI (POST /upload)
        4. Register in storage
        5. Query for RAG context
        6. Generate test cases

        Args:
            confluence_identifier: Page ID or URL
            project_id: Project ID
            config: AI configuration

        Returns:
            Tuple of (generation_result, page_data)
        """
        logger.info(f"Generating from Confluence: {confluence_identifier}")

        try:
            # STEP 1: Fetch from Confluence (REAL API)
            confluence_client = create_confluence_client_from_env()
            page = confluence_client.fetch_page(confluence_identifier)

            logger.info(f"✅ Fetched Confluence page: {page['title']}")

            # STEP 2: Save Confluence content
            confluence_filename = f"confluence_{page['id']}.txt"
            confluence_content = f"""Title: {page['title']}
Space: {page['space']['name']}

Content:
{page['content']}
"""

            confluence_file = Path(settings.UPLOAD_DIR) / confluence_filename
            confluence_file.parent.mkdir(parents=True, exist_ok=True)

            with open(confluence_file, 'w', encoding='utf-8') as f:
                f.write(confluence_content)

            # STEP 3: Upload to FastAPI
            upload_result = await self.api_client.upload_document(
                file_path=confluence_file,
                filename=confluence_filename
            )

            # STEP 4: Register in storage
            self.storage.register_document(
                project_id=project_id,
                story_id=None,
                document_id=upload_result.get('document_id', 'unknown')[:16],
                file_name=confluence_filename,
                file_type='txt',
                doc_type='requirements',
                chunk_count=upload_result.get('chunks_created', 0),
                file_size_bytes=confluence_file.stat().st_size,
                scope='story'
            )

            # STEP 5: Query for context
            rag_response = await self.api_client.query_documents(
                question=f"Context for: {page['title']}\n\n{page['content']}",
                top_k=5
            )

            context_chunks = rag_response.get('sources', [])

            # STEP 6: Extract AC and generate
            acceptance_criteria = self._extract_acceptance_criteria(page['content'])

            # Build Confluence-specific source context
            confluence_source_info = build_confluence_source_info(page)

            generation_result = await self._generate_with_llm(
                requirements=page['content'],
                story_title=page['title'],
                acceptance_criteria=acceptance_criteria,
                context_chunks=context_chunks,
                config=config,
                source_info=confluence_source_info
            )

            test_cases = generation_result.get('test_cases', [])
            logger.info(f"✅ Generated {len(test_cases)} test cases from Confluence")

            return {
                "test_cases": test_cases,
                "acceptance_criteria": acceptance_criteria,
                "context_used": len(context_chunks),
                "model": config.get('model'),
                "total_generated": len(test_cases),
                "coverage_matrix": generation_result.get('coverage_matrix', {}),
                "analysis_summary": generation_result.get('analysis_summary', {}),
                "recommendations": generation_result.get('recommendations', {})
            }, page

        except Exception as e:
            logger.error(f"Failed to generate from Confluence: {e}")
            raise

    async def generate_from_upload(
        self,
        uploaded_file,
        project_id: str,
        story_id: Optional[str],
        title: str,
        config: Dict,
        doc_type: str = "requirements",
        scope: str = "story"
    ) -> Dict[str, Any]:
        """
        Generate test cases from uploaded document.

        Flow:
        1. Save uploaded file to data/uploads/
        2. Upload to FastAPI (POST /upload)
           - FastAPI handles complete RAG pipeline
        3. Register in storage
        4. Query for context
        5. Generate test cases

        Args:
            uploaded_file: Streamlit UploadedFile
            project_id: Project ID
            story_id: Optional story ID
            title: Story title
            config: AI configuration
            doc_type: Document type
            scope: "project" or "story"

        Returns:
            Generation result dictionary
        """
        logger.info(f"Generating from upload: {uploaded_file.name}")

        try:
            # STEP 1: Save uploaded file
            file_path = Path(settings.UPLOAD_DIR) / uploaded_file.name
            file_path.parent.mkdir(parents=True, exist_ok=True)

            # Handle different file-like object types
            with open(file_path, 'wb') as f:
                if hasattr(uploaded_file, 'getbuffer'):
                    f.write(uploaded_file.getbuffer())
                elif hasattr(uploaded_file, 'getvalue'):
                    content = uploaded_file.getvalue()
                    if isinstance(content, str):
                        f.write(content.encode('utf-8'))
                    else:
                        f.write(content)
                elif hasattr(uploaded_file, 'content'):
                    content = uploaded_file.content
                    if isinstance(content, str):
                        f.write(content.encode('utf-8'))
                    else:
                        f.write(content)
                elif hasattr(uploaded_file, 'read'):
                    f.write(uploaded_file.read())
                else:
                    raise ValueError("Unsupported file object type")

            logger.info(f"Saved uploaded file: {uploaded_file.name}")

            # STEP 2: Upload to FastAPI (complete RAG pipeline)
            upload_result = await self.api_client.upload_document(
                file_path=file_path,
                filename=uploaded_file.name
            )

            logger.info(f"FastAPI processed document: {upload_result.get('chunks_created')} chunks")

            # STEP 3: Register in storage
            # Get file size (handle different file-like objects)
            if hasattr(uploaded_file, 'size'):
                file_size = uploaded_file.size
            elif hasattr(uploaded_file, 'content'):
                file_size = len(uploaded_file.content)
            else:
                file_size = file_path.stat().st_size
            
            self.storage.register_document(
                project_id=project_id,
                story_id=story_id,
                document_id=upload_result.get('document_id', 'unknown')[:16],
                file_name=uploaded_file.name,
                file_type=file_path.suffix.lstrip('.').lower(),
                doc_type=doc_type,
                chunk_count=upload_result.get('chunks_created', 0),
                file_size_bytes=file_size,
                scope=scope
            )

            # STEP 4: Extract requirements from document
            # For text files, read directly. For binary files (PDF, DOCX), use RAG context
            file_extension = file_path.suffix.lower()
            
            if file_extension in ['.txt', '.md']:
                # Text files can be read directly
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    requirements = f.read()
            else:
                # For PDF, DOCX, etc. - use placeholder, actual content comes from RAG
                requirements = f"Requirements extracted from: {uploaded_file.name}\n\nContent processed through RAG pipeline."
                logger.info(f"Binary file {file_extension} - using RAG pipeline for content extraction")

            # STEP 5: Query for context
            rag_response = await self.api_client.query_documents(
                question=f"Context for: {title}\n\nDocument: {uploaded_file.name}",
                top_k=5
            )

            context_chunks = rag_response.get('sources', [])

            # STEP 6: Extract AC and generate
            acceptance_criteria = self._extract_acceptance_criteria(requirements)

            generation_result = await self._generate_with_llm(
                requirements=requirements[:5000],  # Limit to avoid token limits
                story_title=title,
                acceptance_criteria=acceptance_criteria,
                context_chunks=context_chunks,
                config=config
            )

            test_cases = generation_result.get('test_cases', [])
            logger.info(f"✅ Generated {len(test_cases)} test cases from upload")

            return {
                "test_cases": test_cases,
                "acceptance_criteria": acceptance_criteria,
                "context_used": len(context_chunks),
                "model": config.get('model'),
                "total_generated": len(test_cases),
                "coverage_matrix": generation_result.get('coverage_matrix', {}),
                "analysis_summary": generation_result.get('analysis_summary', {}),
                "recommendations": generation_result.get('recommendations', {})
            }

        except Exception as e:
            logger.error(f"Failed to generate from upload: {e}")
            raise

    # ==================== HELPER METHODS ====================

    def _extract_acceptance_criteria(self, requirements: str) -> List[Dict]:
        """
        Extract acceptance criteria from requirements text.

        Patterns:
        - AC1: Description
        - Acceptance Criteria 1: Description
        - Given/When/Then format

        Args:
            requirements: Requirements text

        Returns:
            List of dicts: [{"id": "AC1", "text": "Description"}, ...]
        """
        import re

        criteria = []
        lines = requirements.split('\n')

        for line in lines:
            line = line.strip()

            # Pattern 1: AC1:, AC2:, etc.
            if line.upper().startswith('AC') and ':' in line:
                parts = line.split(':', 1)
                if len(parts) == 2:
                    criteria.append({
                        'id': parts[0].strip().upper(),
                        'text': parts[1].strip()
                    })

            # Pattern 2: "Acceptance Criteria 1:"
            elif 'acceptance criteria' in line.lower() and ':' in line:
                parts = line.split(':', 1)
                if len(parts) == 2 and parts[1].strip():
                    ac_id = f"AC{len(criteria) + 1}"
                    criteria.append({
                        'id': ac_id,
                        'text': parts[1].strip()
                    })

            # Pattern 3: Given/When/Then
            elif line.lower().startswith(('given ', 'when ', 'then ')):
                ac_id = f"AC{len(criteria) + 1}"
                criteria.append({
                    'id': ac_id,
                    'text': line
                })

        # Fallback
        if not criteria:
            criteria.append({
                'id': 'AC1',
                'text': 'All requirements met as described'
            })

        return criteria

    async def _generate_direct(
        self,
        requirements: str,
        story_title: str,
        acceptance_criteria: List[Dict],
        config: Dict
    ) -> Dict[str, Any]:
        """
        Generate test cases directly with OpenAI (no FastAPI/RAG needed).
        
        This is the simplified POC mode that doesn't require:
        - FastAPI server running
        - Pinecone vector database
        - Document upload/processing
        
        Just sends the requirements directly to OpenAI and gets test cases.

        Args:
            requirements: Requirements text
            story_title: Story title
            acceptance_criteria: Extracted AC list
            config: AI configuration

        Returns:
            Dict with test_cases, acceptance_criteria, context_used, model
        """
        import json
        
        model = config.get('model', 'gpt-4o')
        temperature = config.get('temperature', 0.0)
        
        logger.info(f"Direct generation with {model}, temp={temperature}")
        
        # Build a focused prompt for test case generation
        ac_text = "\n".join([f"- {ac['id']}: {ac['text']}" for ac in acceptance_criteria])
        
        system_prompt = """You are an expert QA engineer specializing in test case design.
Generate comprehensive test cases based on the requirements provided.

Output Format: Return a valid JSON object with this structure:
{
  "test_cases": [
    {
      "id": "TC001",
      "title": "Test case title",
      "description": "What this test validates",
      "preconditions": ["Precondition 1", "Precondition 2"],
      "steps": ["Step 1", "Step 2", "Step 3"],
      "expected_result": "Expected outcome",
      "priority": "High|Medium|Low",
      "type": "Functional|Security|Boundary|Integration|Performance",
      "covers_ac": ["AC1", "AC2"]
    }
  ],
  "coverage_summary": {
    "total_test_cases": 10,
    "by_priority": {"High": 4, "Medium": 4, "Low": 2},
    "by_type": {"Functional": 6, "Boundary": 2, "Security": 2}
  }
}

Guidelines:
- Generate appropriate number of test cases based on complexity (typically 5-20)
- Cover all acceptance criteria
- Include positive, negative, and edge cases
- Prioritize based on business impact
- Include security tests for any user input or authentication features
- Be specific in steps and expected results"""

        user_prompt = f"""Generate test cases for:

## Story: {story_title}

## Requirements:
{requirements}

## Acceptance Criteria:
{ac_text}

Generate comprehensive test cases covering all requirements and acceptance criteria.
Return ONLY the JSON object, no markdown or explanation."""

        try:
            response = await self.openai_client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=temperature,
                max_tokens=4000,
                response_format={"type": "json_object"}
            )
            
            response_text = response.choices[0].message.content
            result = json.loads(response_text)
            
            test_cases = result.get('test_cases', [])
            
            # Add timestamps and IDs if missing
            for i, tc in enumerate(test_cases):
                if 'id' not in tc:
                    tc['id'] = f"TC{i+1:03d}"
                tc['created_at'] = datetime.now().isoformat()
                tc['status'] = 'pending'
            
            logger.info(f"Direct generation complete: {len(test_cases)} test cases")
            
            return {
                'test_cases': test_cases,
                'acceptance_criteria': acceptance_criteria,
                'context_used': 0,  # No RAG context in direct mode
                'model': model,
                'total_generated': len(test_cases),
                'coverage_summary': result.get('coverage_summary', {}),
                'mode': 'direct'
            }
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM response as JSON: {e}")
            raise ValueError(f"LLM returned invalid JSON: {e}")
        except Exception as e:
            logger.error(f"Direct generation failed: {e}")
            raise

    async def _generate_with_llm(
        self,
        requirements: str,
        story_title: str,
        acceptance_criteria: List[Dict],
        context_chunks: List[Dict],
        config: Dict,
        source_info: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate test cases using OpenAI LLM with comprehensive prompts.

        This method uses the enhanced prompt system that instructs the LLM on:
        - HOW to think (systematic analysis)
        - WHAT to generate (structured JSON)
        - Coverage mapping and validation

        Args:
            requirements: Requirements text
            story_title: Story title
            acceptance_criteria: Extracted AC list
            context_chunks: Retrieved chunks from RAG (via FastAPI)
            config: AI configuration
            source_info: Optional pre-formatted source info (for Jira/Confluence)

        Returns:
            Dict containing:
            - test_cases: List of test case dictionaries
            - coverage_matrix: Coverage analysis
            - analysis_summary: Requirements analysis
            - recommendations: Additional suggestions
        """
        from openai import AsyncOpenAI
        import json

        model = config.get('model', 'gpt-4-turbo-preview')
        temperature = config.get('temperature', 0.3)  # Lower for more consistent output
        max_test_cases = config.get('max_test_cases', 20)

        # Build comprehensive prompts using the prompts module
        system_prompt, user_prompt = build_test_generation_prompt(
            requirements=requirements,
            story_title=story_title,
            acceptance_criteria=acceptance_criteria,
            context_chunks=context_chunks,
            config={
                'max_test_cases': max_test_cases,
                'focus_areas': config.get('focus_areas', ['functional', 'security', 'boundary']),
                'include_security': config.get('include_security', True),
                'include_performance': config.get('include_performance', False)
            }
        )

        # If source_info is provided (Jira/Confluence), prepend it to requirements
        if source_info:
            user_prompt = user_prompt.replace(
                "### SOURCE INFORMATION:",
                f"### SOURCE INFORMATION:\n{source_info}\n"
        )

        # Call OpenAI
        client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

        try:
            logger.info(f"Calling LLM: {model} (temp: {temperature}, max_tc: {max_test_cases})")

            response = await client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": system_prompt
                    },
                    {
                        "role": "user",
                        "content": user_prompt
                    }
                ],
                temperature=temperature,
                response_format={"type": "json_object"},
                max_tokens=4096  # Ensure enough tokens for comprehensive output
            )

            content = response.choices[0].message.content

            # Clean response (handle markdown code blocks if any)
            content = content.strip()
            if content.startswith('```json'):
                content = content[7:]
            if content.startswith('```'):
                content = content[3:]
            if content.endswith('```'):
                content = content[:-3]

            result = json.loads(content.strip())
            
            # Extract test cases and normalize structure
            test_cases = result.get('test_cases', [])
            
            # Flatten test_steps if they're in array format (for UI compatibility)
            for tc in test_cases:
                if 'test_steps' in tc and isinstance(tc['test_steps'], list):
                    # Convert array of step objects to formatted string for backward compatibility
                    steps_formatted = "\n".join([
                        f"{step.get('step_no', i+1)}. {step.get('action', '')}\n   → Expected: {step.get('expected_result', '')}"
                        for i, step in enumerate(tc['test_steps'])
                    ])
                    tc['test_steps_formatted'] = steps_formatted
                    tc['test_steps_array'] = tc['test_steps']  # Keep original array
                    tc['test_steps'] = steps_formatted  # For backward compatibility

            # Log coverage info if available
            coverage = result.get('coverage_matrix', {})
            if coverage:
                dist = coverage.get('test_type_distribution', {})
                logger.info(f"Coverage: Positive={dist.get('positive', 0)}, Negative={dist.get('negative', 0)}, Boundary={dist.get('boundary', 0)}")

            logger.info(f"✅ LLM generated {len(test_cases)} test cases")

            return {
                'test_cases': test_cases,
                'coverage_matrix': result.get('coverage_matrix', {}),
                'analysis_summary': result.get('analysis_summary', {}),
                'recommendations': result.get('recommendations', {}),
                'raw_response': result
            }

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM JSON response: {e}")
            logger.error(f"Raw content: {content[:500]}...")
            raise ValueError(f"LLM returned invalid JSON: {e}")

        except Exception as e:
            logger.error(f"LLM generation failed: {e}")
            raise

    async def _generate_with_llm_streaming(
        self,
        requirements: str,
        story_title: str,
        acceptance_criteria: List[Dict],
        context_chunks: List[Dict],
        config: Dict,
        source_info: Optional[str] = None
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Generate test cases with STREAMING - yields results as they're generated.
        
        This enables real-time UI updates where each test case appears
        as soon as the LLM generates it, rather than waiting for complete response.

        Yields:
            Dict with either:
            - {"type": "status", "message": "..."} - Status updates
            - {"type": "test_case", "data": {...}} - Individual test case
            - {"type": "coverage", "data": {...}} - Coverage matrix
            - {"type": "complete", "data": {...}} - Final complete result
        """
        from openai import AsyncOpenAI
        import json
        import re

        model = config.get('model', 'gpt-4-turbo-preview')
        temperature = config.get('temperature', 0.3)
        max_test_cases = config.get('max_test_cases', 20)

        # Build comprehensive prompts
        system_prompt, user_prompt = build_test_generation_prompt(
            requirements=requirements,
            story_title=story_title,
            acceptance_criteria=acceptance_criteria,
            context_chunks=context_chunks,
            config={
                'max_test_cases': max_test_cases,
                'focus_areas': config.get('focus_areas', ['functional', 'security', 'boundary']),
                'include_security': config.get('include_security', True),
                'include_performance': config.get('include_performance', False)
            }
        )

        if source_info:
            user_prompt = user_prompt.replace(
                "### SOURCE INFORMATION:",
                f"### SOURCE INFORMATION:\n{source_info}\n"
            )

        client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

        try:
            yield {"type": "status", "message": "🧠 Analyzing requirements..."}

            # Use streaming API
            stream = await client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=temperature,
                stream=True,
                max_tokens=4096
            )

            yield {"type": "status", "message": "✍️ Generating test cases..."}

            # Accumulate the streamed response
            full_content = ""
            test_cases_found = []
            last_yielded_count = 0

            async for chunk in stream:
                if chunk.choices[0].delta.content:
                    full_content += chunk.choices[0].delta.content

                    # Try to extract complete test cases from accumulated content
                    # Look for complete test case objects in the JSON
                    new_test_cases = self._extract_streaming_test_cases(
                        full_content, 
                        last_yielded_count
                    )

                    for tc in new_test_cases:
                        test_cases_found.append(tc)
                        last_yielded_count += 1
                        yield {
                            "type": "test_case",
                            "data": tc,
                            "index": last_yielded_count,
                            "message": f"Generated TC-{last_yielded_count:03d}: {tc.get('test_case_name', 'Test Case')[:50]}..."
                        }

            # Parse the complete response
            yield {"type": "status", "message": "📊 Finalizing coverage analysis..."}

            # Clean and parse final JSON
            content = full_content.strip()
            if content.startswith('```json'):
                content = content[7:]
            if content.startswith('```'):
                content = content[3:]
            if content.endswith('```'):
                content = content[:-3]

            try:
                result = json.loads(content.strip())
                final_test_cases = result.get('test_cases', test_cases_found)

                # Normalize test steps
                for tc in final_test_cases:
                    if 'test_steps' in tc and isinstance(tc['test_steps'], list):
                        steps_formatted = "\n".join([
                            f"{step.get('step_no', i+1)}. {step.get('action', '')}\n   → Expected: {step.get('expected_result', '')}"
                            for i, step in enumerate(tc['test_steps'])
                        ])
                        tc['test_steps_formatted'] = steps_formatted
                        tc['test_steps_array'] = tc['test_steps']
                        tc['test_steps'] = steps_formatted

                # Yield coverage matrix if available
                if result.get('coverage_matrix'):
                    yield {
                        "type": "coverage",
                        "data": result['coverage_matrix']
                    }

                # Yield final complete result
                yield {
                    "type": "complete",
                    "data": {
                        "test_cases": final_test_cases,
                        "coverage_matrix": result.get('coverage_matrix', {}),
                        "analysis_summary": result.get('analysis_summary', {}),
                        "recommendations": result.get('recommendations', {}),
                        "total_generated": len(final_test_cases)
                    },
                    "message": f"✅ Generated {len(final_test_cases)} test cases"
                }

            except json.JSONDecodeError:
                # If JSON parsing fails, return what we collected via streaming
                yield {
                    "type": "complete",
                    "data": {
                        "test_cases": test_cases_found,
                        "coverage_matrix": {},
                        "analysis_summary": {},
                        "recommendations": {},
                        "total_generated": len(test_cases_found)
                    },
                    "message": f"✅ Generated {len(test_cases_found)} test cases (partial)"
                }

        except Exception as e:
            logger.error(f"Streaming generation failed: {e}")
            yield {
                "type": "error",
                "message": f"❌ Generation failed: {str(e)}"
            }

    def _extract_streaming_test_cases(
        self, 
        content: str, 
        already_found: int
    ) -> List[Dict]:
        """
        Extract complete test case objects from partially streamed JSON.
        
        This enables showing test cases as they're generated, without
        waiting for the complete response.

        Args:
            content: Accumulated streamed content
            already_found: Number of test cases already yielded

        Returns:
            List of newly found complete test cases
        """
        import re
        import json

        new_test_cases = []

        try:
            # Look for test_case objects in the content
            # Pattern matches complete JSON objects with test_case_id
            pattern = r'\{[^{}]*"test_case_id"\s*:\s*"[^"]+?"[^{}]*(?:\{[^{}]*\}[^{}]*)*\}'
            
            matches = re.findall(pattern, content, re.DOTALL)
            
            for i, match in enumerate(matches):
                if i >= already_found:
                    try:
                        # Try to parse this as a complete test case
                        tc = json.loads(match)
                        if 'test_case_id' in tc:
                            new_test_cases.append(tc)
                    except json.JSONDecodeError:
                        # Not a complete JSON object yet
                        continue

        except Exception:
            pass

        return new_test_cases

    # ==================== STREAMING GENERATION METHODS ====================

    async def generate_from_manual_streaming(
        self,
        story_id: str,
        project_id: str,
        title: str,
        requirements: str,
        config: Dict
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Generate test cases from manual entry with STREAMING.
        Yields results as they're generated for real-time UI updates.
        """
        logger.info(f"[STREAMING] Generating from manual entry for story: {story_id}")

        try:
            # Setup steps (same as non-streaming)
            manual_filename = f"manual_{story_id}.txt"
            manual_content = f"Title: {title}\n\nRequirements:\n{requirements}"

            manual_file = Path(settings.UPLOAD_DIR) / manual_filename
            manual_file.parent.mkdir(parents=True, exist_ok=True)

            with open(manual_file, 'w', encoding='utf-8') as f:
                f.write(manual_content)

            yield {"type": "status", "message": "📄 Processing requirements..."}

            # Upload to FastAPI
            upload_result = await self.api_client.upload_document(
                file_path=manual_file,
                filename=manual_filename
            )

            # Register in storage
            self.storage.register_document(
                project_id=project_id,
                story_id=story_id,
                document_id=upload_result.get('document_id', 'unknown')[:16],
                file_name=manual_filename,
                file_type='txt',
                doc_type='requirements',
                chunk_count=upload_result.get('chunks_created', 0),
                file_size_bytes=manual_file.stat().st_size,
                scope='story'
            )

            yield {"type": "status", "message": "🔍 Retrieving context from knowledge base..."}

            # Query for RAG context
            rag_response = await self.api_client.query_documents(
                question=f"Context for test generation: {title}\n\n{requirements}",
                top_k=5
            )
            context_chunks = rag_response.get('sources', [])

            # Extract acceptance criteria
            acceptance_criteria = self._extract_acceptance_criteria(requirements)

            yield {"type": "status", "message": f"📋 Found {len(acceptance_criteria)} acceptance criteria"}

            # Stream test case generation
            async for result in self._generate_with_llm_streaming(
                requirements=requirements,
                story_title=title,
                acceptance_criteria=acceptance_criteria,
                context_chunks=context_chunks,
                config=config
            ):
                yield result

        except Exception as e:
            logger.error(f"[STREAMING] Failed: {e}")
            yield {"type": "error", "message": f"❌ Generation failed: {str(e)}"}

    async def generate_from_jira_streaming(
        self,
        jira_identifier: str,
        project_id: str,
        config: Dict
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Generate test cases from Jira with STREAMING.
        """
        logger.info(f"[STREAMING] Generating from Jira: {jira_identifier}")

        try:
            yield {"type": "status", "message": "🔗 Fetching Jira issue..."}

            jira_client = create_jira_client_from_env()
            issue = jira_client.fetch_issue(jira_identifier)

            yield {
                "type": "jira_info",
                "data": issue,
                "message": f"✅ Fetched: {issue['key']} - {issue['summary'][:50]}..."
            }

            # Save and upload Jira content
            jira_filename = f"jira_{issue['key'].replace('-', '_')}.txt"
            jira_content = f"""Title: {issue['summary']}
Project: {issue['project']['name']}
Issue Type: {issue['issue_type']}
Status: {issue['status']}

Description:
{issue['description']}

Acceptance Criteria:
{issue['acceptance_criteria']}
"""
            jira_file = Path(settings.UPLOAD_DIR) / jira_filename
            jira_file.parent.mkdir(parents=True, exist_ok=True)

            with open(jira_file, 'w', encoding='utf-8') as f:
                f.write(jira_content)

            yield {"type": "status", "message": "📄 Processing Jira content..."}

            upload_result = await self.api_client.upload_document(
                file_path=jira_file,
                filename=jira_filename
            )

            self.storage.register_document(
                project_id=project_id,
                story_id=None,
                document_id=upload_result.get('document_id', 'unknown')[:16],
                file_name=jira_filename,
                file_type='txt',
                doc_type='requirements',
                chunk_count=upload_result.get('chunks_created', 0),
                file_size_bytes=jira_file.stat().st_size,
                scope='story'
            )

            yield {"type": "status", "message": "🔍 Retrieving context..."}

            rag_response = await self.api_client.query_documents(
                question=f"Context for: {issue['summary']}\n\n{jira_content}",
                top_k=5
            )
            context_chunks = rag_response.get('sources', [])

            full_requirements = f"{issue['description']}\n\nAcceptance Criteria:\n{issue['acceptance_criteria']}"
            acceptance_criteria = self._extract_acceptance_criteria(full_requirements)

            jira_source_info = build_jira_source_info(issue)

            # Stream test case generation
            async for result in self._generate_with_llm_streaming(
                requirements=full_requirements,
                story_title=issue['summary'],
                acceptance_criteria=acceptance_criteria,
                context_chunks=context_chunks,
                config=config,
                source_info=jira_source_info
            ):
                yield result

        except Exception as e:
            logger.error(f"[STREAMING] Jira generation failed: {e}")
            yield {"type": "error", "message": f"❌ Failed: {str(e)}"}

    # ==================== UTILITY METHODS ====================

    def get_available_models(self) -> List[Dict]:
        """Get list of available AI models"""
        return [
            {
                "id": "gpt-4-turbo-preview",
                "name": "GPT-4 Turbo",
                "provider": "OpenAI",
                "description": "Most capable, best quality (recommended)"
            },
            {
                "id": "gpt-4o-mini",
                "name": "GPT-4o-Mini",
                "provider": "OpenAI",
                "description": "Cost Effective, Fast"
            },
            {
                "id": "gpt-4",
                "name": "GPT-4",
                "provider": "OpenAI",
                "description": "Stable, reliable"
            },
            {
                "id": "gpt-3.5-turbo",
                "name": "GPT-3.5 Turbo",
                "provider": "OpenAI",
                "description": "Fast, cost-effective"
            }
        ]

    async def check_fastapi_connection(self) -> bool:
        """
        Check if FastAPI server is running.

        Returns:
            True if connected, False otherwise
        """
        try:
            health = await self.api_client.health_check()
            logger.info(f"✅ FastAPI connected: {health.get('status')}")
            return True
        except Exception as e:
            logger.error(f"❌ FastAPI not reachable: {e}")
            return False