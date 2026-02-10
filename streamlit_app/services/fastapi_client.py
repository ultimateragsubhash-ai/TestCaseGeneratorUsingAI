"""
FastAPI Client Service
Calls your existing FastAPI endpoints from main.py instead of directly importing services.

This provides better separation of concerns:
- Streamlit UI (frontend)
- FastAPI backend (your existing main.py)
- Services layer (your existing app/services/)

Architecture:
Streamlit → FastAPI HTTP endpoints → Services → OpenAI/Pinecone
"""

import httpx
import logging
from typing import Dict, List, Optional, Any
from pathlib import Path
import asyncio

logger = logging.getLogger(__name__)


class FastAPIClient:
    """
    Client for calling your existing FastAPI endpoints (main.py).
    
    Endpoints available:
    - POST /upload - Upload and process documents
    - POST /query/documents - Query documents with RAG
    - GET /documents - List uploaded documents
    - GET /health - Health check
    - GET /stats - System statistics
    - DELETE /cache/clear - Clear cache
    - DELETE /vectors/clear - Clear vectors
    """

    def __init__(self, base_url: str = "http://127.0.0.1:8000"):
        """
        Initialize FastAPI client.

        Args:
            base_url: Base URL of FastAPI server (default: http://127.0.0.1:8000)
        """
        self.base_url = base_url.rstrip('/')
        self.timeout = httpx.Timeout(300.0)  # 5 minutes for document processing

        logger.info(f"FastAPI client initialized: {self.base_url}")

    async def health_check(self) -> Dict:
        """
        Check if FastAPI server is healthy.

        Returns:
            Health status dictionary

        Endpoint: GET /health
        """
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(f"{self.base_url}/health")
                response.raise_for_status()
                return response.json()
            except Exception as e:
                logger.error(f"Health check failed: {e}")
                raise ConnectionError(f"Cannot connect to FastAPI server: {str(e)}")

    async def upload_document(self, file_path: Path, filename: str) -> Dict:
        """
        Upload document to FastAPI for processing.

        Uses your existing endpoint: POST /upload
        
        This endpoint:
        1. Validates file
        2. Saves to data/uploads/
        3. Computes document ID (SHA-256)
        4. Checks cache
        5. If cache miss: Parse → Chunk → Embed → Store in Pinecone → Cache
        6. Returns: document_id, chunks_created, cache_hit

        Args:
            file_path: Path to file to upload
            filename: Original filename

        Returns:
            Upload result with document_id, chunks_created, cache_hit
        """
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                logger.info(f"Uploading document to FastAPI: {filename}")

                with open(file_path, 'rb') as f:
                    files = {'file': (filename, f, 'application/octet-stream')}

                    response = await client.post(
                        f"{self.base_url}/upload",
                        files=files
                    )

                response.raise_for_status()
                result = response.json()

                logger.info(f"✅ Document uploaded: {result.get('chunks_created')} chunks, cache_hit={result.get('cache_hit')}")

                return result

            except httpx.HTTPStatusError as e:
                logger.error(f"Upload failed with status {e.response.status_code}: {e.response.text}")
                raise Exception(f"Upload failed: {e.response.text}")
            except Exception as e:
                logger.error(f"Upload failed: {e}")
                raise

    async def query_documents(self, question: str, top_k: int = 5) -> Dict:
        """
        Query documents using RAG.

        Uses your existing endpoint: POST /query/documents

        This endpoint:
        1. Embeds the question
        2. Searches Pinecone for relevant chunks
        3. Generates answer using GPT-4
        4. Returns: answer, sources, chunks_used

        Args:
            question: Question to ask
            top_k: Number of chunks to retrieve

        Returns:
            RAG response with answer and sources
        """
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                logger.info(f"Querying documents: {question[:50]}...")

                response = await client.post(
                    f"{self.base_url}/query/documents",
                    json={"question": question, "top_k": top_k}
                )

                response.raise_for_status()
                result = response.json()

                logger.info(f"✅ RAG query complete: {result.get('chunks_used')} chunks used")

                return result

            except Exception as e:
                logger.error(f"Query failed: {e}")
                raise

    async def list_documents(self) -> Dict:
        """
        List all uploaded documents.

        Uses your existing endpoint: GET /documents

        Returns:
            List of documents with metadata
        """
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(f"{self.base_url}/documents")
                response.raise_for_status()
                return response.json()

            except Exception as e:
                logger.error(f"List documents failed: {e}")
                raise

    async def get_stats(self) -> Dict:
        """
        Get system statistics.

        Uses your existing endpoint: GET /stats

        Returns:
            System statistics
        """
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(f"{self.base_url}/stats")
                response.raise_for_status()
                return response.json()

            except Exception as e:
                logger.error(f"Get stats failed: {e}")
                raise

    async def clear_cache(self, document_id: Optional[str] = None) -> Dict:
        """
        Clear document cache.

        Uses your existing endpoint: DELETE /cache/clear

        Args:
            document_id: Optional document ID to clear specific cache

        Returns:
            Clear result
        """
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                params = {"document_id": document_id} if document_id else {}

                response = await client.delete(
                    f"{self.base_url}/cache/clear",
                    params=params
                )

                response.raise_for_status()
                return response.json()

            except Exception as e:
                logger.error(f"Clear cache failed: {e}")
                raise


def create_fastapi_client(base_url: str = "http://127.0.0.1:8000") -> FastAPIClient:
    """
    Create FastAPI client instance.

    Args:
        base_url: FastAPI server URL

    Returns:
        Initialized FastAPIClient
    """
    return FastAPIClient(base_url=base_url)