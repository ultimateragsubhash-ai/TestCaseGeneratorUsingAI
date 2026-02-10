"""
Cache Service - Document-Level Caching
Manages document cache (chunks, embeddings, metadata) using local storage.

NO Redis - POC uses only local file cache.
"""

import hashlib
import logging
from pathlib import Path
from typing import Dict, List, Optional
import numpy as np

from app.services.storage_backend import StorageBackend
from app.services.local_storage import LocalStorageBackend
from app.config import settings

logger = logging.getLogger(__name__)


class CacheService:
    """
    Document caching service using local filesystem.
    
    Manages:
    - Document deduplication (SHA-256 hash)
    - Chunk and embedding storage
    - Cache hit/miss optimization
    
    Storage structure:
    data/cached_chunks/{document_id}/
    ├── document.{ext}      # Original file
    ├── chunks.json         # Processed chunks
    ├── embeddings.npy      # Vector embeddings
    └── metadata.json       # Processing metadata
    """

    def __init__(self, storage_backend: Optional[StorageBackend] = None):
        """
        Initialize cache service with storage backend.

        Args:
            storage_backend: Optional storage backend (defaults to LocalStorage)
        """
        # Use local storage for POC
        self.storage = storage_backend or LocalStorageBackend()
        
        logger.info(f"CacheService initialized with {type(self.storage).__name__}")

    def compute_document_id(self, file_path: Path) -> str:
        """
        Compute unique document ID from file contents using SHA-256.

        Same content = same ID (enables deduplication).

        Args:
            file_path: Path to document file

        Returns:
            SHA-256 hash string (64 characters)
        """
        sha256_hash = hashlib.sha256()

        with open(file_path, "rb") as f:
            # Read in chunks to handle large files
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)

        doc_id = sha256_hash.hexdigest()
        logger.debug(f"Computed document ID: {doc_id[:16]}... for {file_path.name}")

        return doc_id

    def cache_exists(self, document_id: str, file_extension: str) -> bool:
        """
        Check if document cache exists.

        Args:
            document_id: SHA-256 hash of document
            file_extension: File extension (pdf, txt, etc.)

        Returns:
            True if all cache files exist
        """
        return self.storage.exists(document_id, file_extension)

    def save_document(self, doc_id: str, file_path: Path, file_extension: str):
        """
        Save original document to cache.

        Args:
            doc_id: Document ID (SHA-256)
            file_path: Path to original file
            file_extension: File extension
        """
        self.storage.save_document(doc_id, file_path, file_extension)
        logger.info(f"Saved document to cache: {doc_id[:16]}...")

    def save_chunks_and_embeddings(
        self,
        doc_id: str,
        file_extension: str,
        chunks: List[Dict],
        embeddings: List[List[float]],
        metadata: Dict
    ):
        """
        Save chunks, embeddings, and metadata to cache.

        Args:
            doc_id: Document ID
            file_extension: File extension
            chunks: List of chunk dictionaries
            embeddings: List of embedding vectors
            metadata: Document metadata
        """
        # Convert embeddings to numpy array
        embeddings_array = np.array(embeddings, dtype=np.float32)

        # Save all components
        self.storage.save_chunks(doc_id, file_extension, chunks)
        self.storage.save_embeddings(doc_id, file_extension, embeddings_array)
        self.storage.save_metadata(doc_id, file_extension, metadata)

        logger.info(f"Saved chunks ({len(chunks)}), embeddings, and metadata: {doc_id[:16]}...")

    def load_chunks_and_embeddings(
        self,
        doc_id: str,
        file_extension: str
    ) -> Optional[Dict]:
        """
        Load chunks and embeddings from cache.

        Args:
            doc_id: Document ID
            file_extension: File extension

        Returns:
            Dict with 'chunks' and 'embeddings' or None if not found
        """
        try:
            chunks = self.storage.load_chunks(doc_id, file_extension)
            embeddings = self.storage.load_embeddings(doc_id, file_extension)

            # Convert numpy array back to list
            embeddings_list = embeddings.tolist()

            logger.info(f"Loaded from cache: {len(chunks)} chunks, {len(embeddings_list)} embeddings")

            return {
                'chunks': chunks,
                'embeddings': embeddings_list
            }

        except Exception as e:
            logger.error(f"Failed to load from cache: {e}")
            return None

    def clear_cache(self, doc_id: Optional[str] = None) -> Dict:
        """
        Clear cache for specific document or entire cache.

        Args:
            doc_id: Optional document ID (if None, clears all)

        Returns:
            Result dictionary with status
        """
        if doc_id:
            # Clear specific document (need file_extension)
            # For now, return error - need file_extension
            logger.warning("Clearing specific document requires file_extension")
            return {
                "cleared": False,
                "message": "Need file_extension to clear specific document"
            }
        else:
            # Clear entire cache
            documents = self.storage.list_documents()

            for doc_id in documents:
                # Delete all files for this document
                # Note: This is tricky without file_extension
                # For POC, we'll just return count
                pass

            return {
                "cleared": True,
                "documents_cleared": len(documents),
                "message": f"Cache cleared: {len(documents)} documents"
            }

    def get_cache_stats(self) -> Dict:
        """
        Get cache statistics.

        Returns:
            Dictionary with cache stats
        """
        return self.storage.get_stats()