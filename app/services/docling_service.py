"""
Docling Service
Provides context-aware document parsing and chunking using Docling.
Preserves document structure and hierarchical heading context for better RAG quality.

POC Version - Primary document processing service (no unstructured fallback).
"""

import logging
import tiktoken
from typing import List, Dict, Any
from pathlib import Path

logger = logging.getLogger("rag_app.docling_service")

# Import Docling components
try:
    from docling.document_converter import DocumentConverter
    from docling.chunking import HybridChunker
    from docling_core.transforms.chunker.tokenizer.openai import OpenAITokenizer
    DOCLING_AVAILABLE = True
except ImportError as e:
    logger.warning(f"Docling not available: {e}")
    DOCLING_AVAILABLE = False


def parse_simple_text_file(file_path: str) -> str:
    """
    Parse simple text files directly (txt, md, csv, json, log).
    No external library needed - just file read.

    Args:
        file_path: Path to the text file

    Returns:
        str: File contents as text

    Raises:
        FileNotFoundError: If file doesn't exist
        Exception: If read fails
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except UnicodeDecodeError:
        # Try latin-1 encoding as fallback
        with open(file_path, 'r', encoding='latin-1') as f:
            return f.read()


def chunk_simple_text(text: str, chunk_size: int = 512, overlap: int = 50) -> List[Dict[str, Any]]:
    """
    Simple token-based chunking for text files.
    Uses tiktoken for accurate token counting.

    Args:
        text: Text content to chunk
        chunk_size: Maximum tokens per chunk (default: 512)
        overlap: Token overlap between chunks (default: 50)

    Returns:
        List of chunk dictionaries with metadata
    """
    tokenizer = tiktoken.get_encoding("cl100k_base")
    tokens = tokenizer.encode(text)

    chunks = []
    start_idx = 0

    while start_idx < len(tokens):
        end_idx = min(start_idx + chunk_size, len(tokens))
        chunk_tokens = tokens[start_idx:end_idx]
        chunk_text = tokenizer.decode(chunk_tokens)

        chunk_data = {
            'text': chunk_text,
            'chunk_index': len(chunks),
            'token_count': len(chunk_tokens),
            'start_char': 0,  # Simplified for text files
            'end_char': len(chunk_text),
            'headings': [],
            'page_numbers': [],
            'doc_items': [],
            'captions': []
        }
        chunks.append(chunk_data)

        start_idx += (chunk_size - overlap)
        if end_idx >= len(tokens):
            break

    return chunks


def convert_document(file_path: str):
    """
    Convert document using Docling's advanced layout analysis.

    Args:
        file_path: Path to the document file

    Returns:
        DoclingDocument: Structured document with hierarchy preserved

    Raises:
        ImportError: If Docling is not installed
        Exception: If conversion fails
    """
    if not DOCLING_AVAILABLE:
        raise ImportError("Docling is not installed. Run: pip install docling docling-core")

    if not Path(file_path).exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    try:
        logger.info(f"Converting document with Docling: {Path(file_path).name}")
        converter = DocumentConverter()
        result = converter.convert(file_path)
        doc = result.document

        logger.info(f"Document converted successfully: {len(doc.texts)} text elements")
        return doc

    except Exception as e:
        logger.error(f"Docling conversion failed: {str(e)}")
        raise Exception(f"Failed to convert document with Docling: {str(e)}")


def chunk_with_hybrid(doc, max_tokens: int = 512, min_tokens: int = 256) -> List[Dict[str, Any]]:
    """
    Chunk document using HybridChunker with context awareness.

    Uses OpenAI tokenizer (tiktoken) for consistency with embeddings.
    Preserves hierarchical heading context and semantic boundaries.
    Post-processes to merge small chunks for better RAG context.

    Args:
        doc: DoclingDocument from convert_document()
        max_tokens: Maximum tokens per chunk (default: 512)
        min_tokens: Minimum tokens per chunk - smaller chunks will be merged (default: 256)

    Returns:
        List of chunk dictionaries with rich metadata
    """
    if not DOCLING_AVAILABLE:
        raise ImportError("Docling is not installed. Run: pip install docling docling-core")

    try:
        # Set up OpenAI tokenizer (tiktoken) with GPT-4 encoding
        tiktoken_encoder = tiktoken.get_encoding("cl100k_base")
        tokenizer = OpenAITokenizer(
            tokenizer=tiktoken_encoder,
            max_tokens=max_tokens
        )

        # Create hybrid chunker with context awareness
        chunker = HybridChunker(
            tokenizer=tokenizer,
            max_tokens=max_tokens,
            merge_peers=True  # Merge chunks with same heading context
        )

        logger.info(f"Chunking with HybridChunker (max_tokens={max_tokens}, merge_peers=True)")

        # Generate chunks with structural context
        raw_chunks = list(chunker.chunk(dl_doc=doc))

        logger.info(f"Generated {len(raw_chunks)} raw semantic chunks, merging to target {min_tokens}-{max_tokens} tokens")

        # Post-process: Merge consecutive small chunks to reach target size
        merged_chunks = []
        current_merged = None

        for chunk in raw_chunks:
            token_count = len(tiktoken_encoder.encode(chunk.text))

            if current_merged is None:
                current_merged = chunk
            else:
                current_tokens = len(tiktoken_encoder.encode(current_merged.text))
                combined_tokens = current_tokens + token_count

                if current_tokens < min_tokens and combined_tokens <= max_tokens:
                    # Merge chunks
                    current_merged.text = current_merged.text + "\n\n" + chunk.text

                    # Merge metadata
                    if chunk.meta and chunk.meta.headings:
                        if not current_merged.meta.headings:
                            current_merged.meta.headings = []
                        for h in chunk.meta.headings:
                            if h not in current_merged.meta.headings:
                                current_merged.meta.headings.append(h)

                    # Merge page numbers
                    if chunk.meta and chunk.meta.origin and hasattr(chunk.meta.origin, 'page_numbers'):
                        if chunk.meta.origin.page_numbers:
                            if not hasattr(current_merged.meta.origin, 'page_numbers') or not current_merged.meta.origin.page_numbers:
                                if current_merged.meta and current_merged.meta.origin:
                                    current_merged.meta.origin.page_numbers = []
                            if current_merged.meta and current_merged.meta.origin and current_merged.meta.origin.page_numbers is not None:
                                for pn in chunk.meta.origin.page_numbers:
                                    if pn not in current_merged.meta.origin.page_numbers:
                                        current_merged.meta.origin.page_numbers.append(pn)
                else:
                    merged_chunks.append(current_merged)
                    current_merged = chunk

        if current_merged is not None:
            merged_chunks.append(current_merged)

        logger.info(f"After merging: {len(merged_chunks)} chunks (avg {sum(len(tiktoken_encoder.encode(c.text)) for c in merged_chunks) / len(merged_chunks):.1f} tokens)")

        # Convert to format compatible with existing cache/vector storage
        result = []
        char_position = 0

        for idx, chunk in enumerate(merged_chunks):
            # Extract heading hierarchy
            headings = []
            if chunk.meta and chunk.meta.headings:
                headings = [h.text for h in chunk.meta.headings if hasattr(h, 'text')]

            # Extract page numbers
            page_numbers = []
            if chunk.meta and chunk.meta.origin and hasattr(chunk.meta.origin, 'page_numbers'):
                page_numbers = chunk.meta.origin.page_numbers or []

            # Extract captions (for tables/figures)
            captions = []
            if chunk.meta and hasattr(chunk.meta, 'captions') and chunk.meta.captions:
                captions = [str(c) for c in chunk.meta.captions]

            # Get document items (for grounding)
            doc_items = []
            if chunk.meta and hasattr(chunk.meta, 'doc_items') and chunk.meta.doc_items:
                doc_items = [str(item)[:100] for item in chunk.meta.doc_items[:3]]

            # Calculate token count
            token_count = len(tiktoken_encoder.encode(chunk.text))

            # Calculate character positions
            chunk_text = chunk.text
            start_char = char_position
            end_char = start_char + len(chunk_text)
            char_position = end_char

            chunk_data = {
                'text': chunk_text,
                'chunk_index': idx,
                'token_count': token_count,
                'start_char': start_char,
                'end_char': end_char,
                'headings': headings,
                'page_numbers': page_numbers,
                'doc_items': doc_items,
                'captions': captions
            }

            result.append(chunk_data)

        if result:
            first_chunk = result[0]
            logger.info(f"Sample chunk metadata - Headings: {first_chunk['headings']}, Pages: {first_chunk['page_numbers']}")

        return result

    except Exception as e:
        logger.error(f"HybridChunker failed: {str(e)}")
        raise Exception(f"Failed to chunk document with HybridChunker: {str(e)}")


def parse_and_chunk_document(file_path: str, chunk_size: int = 512, min_chunk_size: int = 256) -> List[Dict[str, Any]]:
    """
    Parse and chunk document - main entry point.

    For complex formats (PDF, DOCX, etc.): Uses Docling's DocumentConverter + HybridChunker
    For simple text files (.txt, .md, etc.): Uses direct file read + simple chunking

    Args:
        file_path: Path to the document file
        chunk_size: Maximum tokens per chunk (default: 512)
        min_chunk_size: Minimum tokens per chunk - smaller chunks will be merged (default: 256)

    Returns:
        List of chunk dictionaries with rich metadata

    Raises:
        Exception: If processing fails
    """
    file_extension = Path(file_path).suffix.lower()

    # Simple text files - direct read and simple chunking
    if file_extension in ['.txt', '.md', '.csv', '.log', '.json']:
        logger.info(f"Processing simple text file: {Path(file_path).name}")
        text = parse_simple_text_file(file_path)
        chunks = chunk_simple_text(text, chunk_size=chunk_size, overlap=50)
        logger.info(f"Simple text processing complete: {len(chunks)} chunks")
        return chunks

    # Complex formats - use Docling
    if not DOCLING_AVAILABLE:
        raise ImportError("Docling is required for PDF/DOCX processing. Run: pip install docling docling-core")

    try:
        logger.info(f"Processing with Docling: {Path(file_path).name}")

        # Step 1: Convert document with layout awareness
        doc = convert_document(file_path)

        # Step 2: Chunk with hybrid chunker
        chunks = chunk_with_hybrid(doc, max_tokens=chunk_size, min_tokens=min_chunk_size)

        logger.info(f"Docling processing complete: {len(chunks)} chunks with context")
        return chunks

    except Exception as e:
        logger.error(f"Docling processing failed for {Path(file_path).name}: {str(e)}")
        raise Exception(f"Failed to process document: {str(e)}")


def get_document_stats(file_path: str) -> Dict[str, Any]:
    """
    Get statistics about a document.

    Args:
        file_path: Path to the document

    Returns:
        Dictionary with document statistics
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    file_extension = path.suffix.lower()

    # For simple text files
    if file_extension in ['.txt', '.md', '.csv', '.log', '.json']:
        text = parse_simple_text_file(file_path)
    else:
        # For complex formats, convert and extract text
        if not DOCLING_AVAILABLE:
            raise ImportError("Docling required for PDF/DOCX stats")
        doc = convert_document(file_path)
        text = "\n".join([t.text for t in doc.texts if hasattr(t, 'text')])

    tokenizer = tiktoken.get_encoding("cl100k_base")
    tokens = tokenizer.encode(text)

    return {
        "filename": path.name,
        "file_size_bytes": path.stat().st_size,
        "file_type": path.suffix,
        "character_count": len(text),
        "token_count": len(tokens),
        "estimated_chunks_512": (len(tokens) // 512) + 1
    }


def get_docling_status() -> Dict[str, Any]:
    """
    Check if Docling is available and functioning.

    Returns:
        Dictionary with status information
    """
    return {
        "docling_available": DOCLING_AVAILABLE,
        "features": {
            "context_aware_chunking": DOCLING_AVAILABLE,
            "heading_preservation": DOCLING_AVAILABLE,
            "table_structure": DOCLING_AVAILABLE,
            "layout_analysis": DOCLING_AVAILABLE
        }
    }
