"""
Configuration management using Pydantic Settings.
Loads environment variables from .env file.

POC Version - Simplified for local storage only.
"""

import os
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    APP_NAME: str = "QE Test Case Generator"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: str = "development"

    # OpenAI Configuration
    OPENAI_API_KEY: Optional[str] = None  # Required for embeddings and RAG

    # Pinecone Configuration
    PINECONE_API_KEY: Optional[str] = None  # Required for vector storage
    PINECONE_ENVIRONMENT: str = "us-east-1-aws"
    PINECONE_INDEX_NAME: str = "tc-generator"

    # Text Chunking Configuration
    CHUNK_SIZE: int = 1024
    MIN_CHUNK_SIZE: int = 512  # Minimum chunk size - smaller chunks will be merged
    CHUNK_OVERLAP: int = 50

    # Storage paths (local only for POC)
    @property
    def UPLOAD_DIR(self) -> str:
        return "data/uploads"

    @property
    def CACHE_DIR(self) -> str:
        return "data/cached_chunks"

    # Jira Integration (Optional - for Streamlit POC)
    JIRA_URL: Optional[str] = None
    JIRA_EMAIL: Optional[str] = None
    JIRA_API_TOKEN: Optional[str] = None

    # Confluence Integration (Optional - for Streamlit POC)
    CONFLUENCE_URL: Optional[str] = None
    CONFLUENCE_EMAIL: Optional[str] = None
    CONFLUENCE_API_TOKEN: Optional[str] = None

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        extra = "ignore"  # Ignore extra env variables not defined in Settings


# Global settings instance
settings = Settings()
