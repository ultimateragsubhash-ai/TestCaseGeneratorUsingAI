"""
Multi-Source RAG API (POC Version)
FastAPI application with document RAG capabilities.
Simplified for POC - no SQL, Redis, or S3 dependencies.
"""

from typing import Optional
from fastapi import FastAPI, status, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from datetime import datetime
from pathlib import Path
import sys
import shutil

from app.config import settings
from app.logging_config import setup_logging, get_logger
from app.services.docling_service import parse_and_chunk_document, get_document_stats
from app.services.embedding_service import EmbeddingService
from app.services.vector_service import VectorService
from app.services.rag_service import RAGService
from app.services.cache_service import CacheService
from app.utils import (
    FileValidator, QueryValidator, ValidationError,
    ErrorResponse, format_file_size, truncate_text
)

# Initialize logging
logger = setup_logging(log_level="INFO")

app = FastAPI(
    title="QE Test Case Generator - RAG API",
    description="Document RAG system for test case generation POC",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Global service instances (initialized on startup)
embedding_service: EmbeddingService | None = None
vector_service: VectorService | None = None
rag_service: RAGService | None = None
cache_service: CacheService | None = None

# Upload directory
UPLOAD_DIR = Path(settings.UPLOAD_DIR)
CACHE_DIR = Path(settings.CACHE_DIR)


@app.get("/health", status_code=status.HTTP_200_OK, tags=["Health"])
async def health_check():
    """
    Health check endpoint to verify the API is running.
    """
    global embedding_service, vector_service, rag_service

    services_status = {
        "embedding_service": embedding_service is not None,
        "vector_service": vector_service is not None,
        "rag_service": rag_service is not None,
    }

    any_service_available = any(services_status.values())
    health_status = "healthy" if any_service_available else "degraded"

    return {
        "status": health_status,
        "service": "QE Test Case Generator - RAG API",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "0.1.0",
        "services": services_status,
        "configuration": {
            "openai_configured": settings.OPENAI_API_KEY is not None,
            "pinecone_configured": settings.PINECONE_API_KEY is not None,
        },
    }


@app.get("/info", status_code=status.HTTP_200_OK, tags=["Information"])
async def get_info():
    """Get system information and configuration details."""
    return {
        "application": {
            "name": "QE Test Case Generator - RAG API",
            "version": "0.1.0",
            "environment": "POC",
        },
        "features": {
            "document_rag": "Available",
            "local_cache": "Available",
        },
        "system": {
            "python_version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        },
        "endpoints": {
            "docs": "/docs",
            "health": "/health",
            "upload_document": "POST /upload",
            "query_documents": "POST /query/documents",
            "list_documents": "GET /documents",
        },
    }


@app.get("/", tags=["Root"])
async def root():
    """Root endpoint with welcome message."""
    return {
        "message": "Welcome to QE Test Case Generator - RAG API",
        "version": "0.1.0",
        "documentation": "/docs",
        "health_check": "/health",
    }


@app.post("/upload", status_code=status.HTTP_201_CREATED, tags=["Documents"])
async def upload_document(file: UploadFile = File(...), project_id: Optional[str] = None):
    """
    Upload and process a document (PDF, DOCX, CSV, JSON, TXT).
    Pipeline: validate → save → [cache check] → parse → chunk → embed → cache → store
    
    Args:
        file: The file to upload
        project_id: Optional project ID for namespace isolation (enables project-level context)
    """
    global embedding_service, vector_service, cache_service

    # Validate file
    try:
        FileValidator.validate_file(file)
    except ValidationError as e:
        raise HTTPException(
            status_code=400,
            detail=ErrorResponse.validation_error(str(e), field="file")
        )

    # Check if services are initialized
    if not embedding_service or not vector_service:
        raise HTTPException(
            status_code=503,
            detail=ErrorResponse.service_unavailable(
                "Document RAG services",
                "Please configure OPENAI_API_KEY and PINECONE_API_KEY in .env"
            )
        )

    try:
        # Save uploaded file
        file_path = UPLOAD_DIR / file.filename
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        file_extension = file_path.suffix.lstrip('.').lower()

        # Check cache
        doc_id = None
        cache_hit = False
        chunks = None
        embeddings = None

        if cache_service:
            try:
                doc_id = cache_service.compute_document_id(file_path)
                logger.info(f"Document ID computed: {doc_id}")

                if cache_service.cache_exists(doc_id, file_extension):
                    logger.info(f"Cache HIT for document: {file.filename}")
                    cached_data = cache_service.load_chunks_and_embeddings(doc_id, file_extension)

                    if cached_data:
                        chunks = cached_data['chunks']
                        embeddings = cached_data['embeddings']
                        cache_hit = True
                        logger.info(f"Loaded {len(chunks)} chunks from cache")
                else:
                    logger.info(f"Cache MISS for document: {file.filename}")

            except Exception as e:
                logger.warning(f"Cache check failed: {e}")

        # Process document if not cached
        if chunks is None or embeddings is None:
            logger.info(f"Processing document: {file.filename}")
            chunks = parse_and_chunk_document(
                str(file_path),
                chunk_size=settings.CHUNK_SIZE,
                min_chunk_size=settings.MIN_CHUNK_SIZE
            )
            logger.info(f"Created {len(chunks)} chunks")

            # Generate embeddings
            logger.info(f"Generating embeddings for {len(chunks)} chunks...")
            texts = [chunk['text'] for chunk in chunks]
            embeddings, embedding_usage = await embedding_service.generate_embeddings(texts)

            # Save to cache
            if cache_service and doc_id:
                try:
                    cache_service.save_document(
                        doc_id=doc_id,
                        file_path=file_path,
                        file_extension=file_extension
                    )

                    metadata = {
                        "document_id": doc_id,
                        "original_filename": file.filename,
                        "upload_timestamp": datetime.utcnow().isoformat() + "Z",
                        "file_size_bytes": file_path.stat().st_size,
                        "chunk_count": len(chunks),
                        "embedding_model": "text-embedding-3-small",
                        "chunk_size": settings.CHUNK_SIZE,
                        "file_extension": file_extension
                    }

                    cache_service.save_chunks_and_embeddings(
                        doc_id=doc_id,
                        file_extension=file_extension,
                        chunks=chunks,
                        embeddings=embeddings,
                        metadata=metadata
                    )
                    logger.info(f"Saved to cache: {doc_id}")

                except Exception as e:
                    logger.warning(f"Failed to save to cache: {e}")

        # Store in Pinecone (use project namespace for isolation)
        namespace = f"project_{project_id}" if project_id else "default"
        logger.info(f"Storing {len(chunks)} vectors in Pinecone namespace: {namespace}...")
        vector_service.add_documents(
            chunks=chunks,
            embeddings=embeddings,
            filename=file.filename,
            namespace=namespace
        )

        file_size = file_path.stat().st_size
        total_tokens = sum(chunk['token_count'] for chunk in chunks)

        return {
            "status": "success",
            "filename": file.filename,
            "document_id": doc_id[:16] + "..." if doc_id else None,
            "file_size": format_file_size(file_size),
            "file_size_bytes": file_size,
            "chunks_created": len(chunks),
            "total_tokens": total_tokens,
            "cache_hit": cache_hit,
            "message": f"Document processed and {len(chunks)} chunks stored"
        }

    except ValidationError as e:
        raise HTTPException(
            status_code=400,
            detail=ErrorResponse.validation_error(str(e))
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse.internal_error("upload document", e)
        )


class QueryRequest(BaseModel):
    """Request model for document queries."""
    question: str
    top_k: int = 3


@app.post("/query/documents", status_code=status.HTTP_200_OK, tags=["Query"])
async def query_documents(request: QueryRequest):
    """
    Query documents using RAG (Retrieval-Augmented Generation).
    Retrieves relevant chunks and generates an answer using GPT-4.
    """
    global rag_service

    # Validate inputs
    try:
        question = QueryValidator.validate_question(request.question)
        top_k = QueryValidator.validate_top_k(request.top_k)
    except ValidationError as e:
        raise HTTPException(
            status_code=400,
            detail=ErrorResponse.validation_error(str(e))
        )

    if not rag_service:
        raise HTTPException(
            status_code=503,
            detail=ErrorResponse.service_unavailable(
                "RAG service",
                "Please configure OPENAI_API_KEY and PINECONE_API_KEY in .env"
            )
        )

    try:
        result = await rag_service.generate_answer(
            question=question,
            top_k=top_k,
            namespace="default",
            include_sources=True
        )

        return result

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse.internal_error("query documents", e)
        )


@app.get("/documents", status_code=status.HTTP_200_OK, tags=["Documents"])
async def list_documents():
    """List all uploaded documents."""
    try:
        documents = []
        for file_path in UPLOAD_DIR.iterdir():
            if file_path.is_file() and not file_path.name.startswith('.'):
                documents.append({
                    "filename": file_path.name,
                    "size_bytes": file_path.stat().st_size,
                    "uploaded_at": datetime.fromtimestamp(file_path.stat().st_mtime).isoformat()
                })

        return {
            "total_documents": len(documents),
            "documents": documents
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list documents: {str(e)}")


@app.get("/stats", status_code=status.HTTP_200_OK, tags=["Information"])
async def get_stats():
    """Get system statistics."""
    try:
        documents = []
        total_size = 0

        for file_path in UPLOAD_DIR.iterdir():
            if file_path.is_file() and not file_path.name.startswith('.'):
                file_size = file_path.stat().st_size
                documents.append({
                    "filename": file_path.name,
                    "size_bytes": file_size,
                })
                total_size += file_size

        return {
            "documents": {
                "total_uploaded": len(documents),
                "total_size": format_file_size(total_size),
                "total_size_bytes": total_size,
            },
            "system": {
                "uptime_checked_at": datetime.utcnow().isoformat(),
                "python_version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
            },
            "configuration": {
                "chunk_size": settings.CHUNK_SIZE,
                "chunk_overlap": settings.CHUNK_OVERLAP,
                "max_file_size": format_file_size(FileValidator.MAX_FILE_SIZE),
            }
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse.internal_error("get statistics", e)
        )


@app.get("/cache/stats", status_code=status.HTTP_200_OK, tags=["Cache"])
async def get_cache_stats():
    """Get cache statistics."""
    global cache_service

    if not cache_service:
        raise HTTPException(
            status_code=503,
            detail=ErrorResponse.service_unavailable(
                "Cache service",
                "Cache service not initialized"
            )
        )

    try:
        stats = cache_service.get_cache_stats()
        return {
            "status": "success",
            "cache_stats": stats,
            "message": f"Cache contains {stats['total_documents']} documents"
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse.internal_error("get cache stats", e)
        )


@app.delete("/cache/clear", status_code=status.HTTP_200_OK, tags=["Cache"])
async def clear_cache(document_id: Optional[str] = None):
    """Clear cache for specific document or entire cache."""
    global cache_service

    if not cache_service:
        raise HTTPException(
            status_code=503,
            detail=ErrorResponse.service_unavailable(
                "Cache service",
                "Cache service not initialized"
            )
        )

    try:
        result = cache_service.clear_cache(doc_id=document_id)
        return {
            "status": "success" if result['cleared'] else "failed",
            "cache": result
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse.internal_error("clear cache", e)
        )


@app.delete("/vectors/clear", status_code=status.HTTP_200_OK, tags=["Vectors"])
async def clear_vectors(
    namespace: Optional[str] = "default",
    confirm: bool = False
):
    """
    Clear all vectors from the Pinecone vector database.
    WARNING: This operation is irreversible!
    """
    global vector_service

    if not confirm:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "Confirmation required",
                "message": "Set confirm=true to clear vectors.",
                "example": "/vectors/clear?namespace=default&confirm=true"
            }
        )

    if not vector_service:
        raise HTTPException(
            status_code=503,
            detail=ErrorResponse.service_unavailable(
                "Vector database not initialized."
            )
        )

    try:
        stats_before = vector_service.get_index_stats()
        total_vectors_before = stats_before.get('total_vector_count', 0)

        result = vector_service.delete_all_vectors(namespace=namespace)

        stats_after = vector_service.get_index_stats()
        total_vectors_after = stats_after.get('total_vector_count', 0)

        return {
            "status": result['status'],
            "namespaces_cleared": result['namespaces_cleared'],
            "vector_count_before": total_vectors_before,
            "vector_count_after": total_vectors_after,
            "vectors_deleted": total_vectors_before - total_vectors_after,
            "message": result['message']
        }

    except Exception as e:
        logger.error(f"Vector clear failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse.internal_error("clear_vectors", e)
        )


def initialize_services():
    """Initialize all services."""
    global embedding_service, vector_service, rag_service, cache_service

    # Ensure directories exist
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    logger.info(f"Storage directories initialized: {UPLOAD_DIR}, {CACHE_DIR}")

    logger.info("=" * 60)
    logger.info("Starting QE Test Case Generator - RAG API (POC)")
    logger.info("=" * 60)

    # Initialize Document RAG services
    try:
        if settings.OPENAI_API_KEY and settings.PINECONE_API_KEY:
            logger.info("Initializing Document RAG services...")
            embedding_service = EmbeddingService()
            vector_service = VectorService()
            vector_service.connect_to_index()
            rag_service = RAGService()
            logger.info("✓ Document RAG services initialized!")
        else:
            logger.warning("OpenAI/Pinecone API keys not configured.")
            logger.warning("Document RAG features will be unavailable.")
    except Exception as e:
        logger.error(f"Failed to initialize RAG services: {e}", exc_info=True)
        logger.warning("Document RAG features will be unavailable.")

    # Initialize document cache service (local)
    try:
        logger.info("Initializing document cache service (local)...")
        cache_service = CacheService()
        logger.info("✓ Document cache service initialized!")
    except Exception as e:
        logger.error(f"✗ Failed to initialize document cache service: {e}")
        logger.warning("Document uploads will work but caching will be unavailable.")

    logger.info("=" * 60)
    logger.info("API is ready!")
    logger.info("=" * 60)


@app.on_event("startup")
async def startup_event():
    """Execute initialization tasks on application startup."""
    initialize_services()


@app.on_event("shutdown")
async def shutdown_event():
    """Execute cleanup tasks on application shutdown."""
    logger.info("Shutting down QE Test Case Generator - RAG API...")


if __name__ == "__main__":
    import uvicorn

    initialize_services()
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )
