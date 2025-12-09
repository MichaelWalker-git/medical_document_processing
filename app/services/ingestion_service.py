"""
Document ingestion service for RAG pipeline
"""
import time
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.services.embedding_service import get_embedding_service
from app.utils.chunking import get_chunker
from app.core.logging import get_logger
from app.core.exceptions import DocumentNotFoundException

logger = get_logger(__name__)


class IngestionService:
    """Service for ingesting documents into the RAG pipeline"""
    
    def __init__(self):
        """Initialize ingestion service"""
        self.embedding_service = get_embedding_service()
        self.chunker = get_chunker(chunk_size=500, overlap=50)
    
    async def ingest_document(
        self,
        db: AsyncSession,
        document_id: int,
        force: bool = False
    ) -> dict:
        """
        Ingest a document: chunk it and generate embeddings
        
        Args:
            db: Database session
            document_id: ID of document to ingest
            force: If True, re-ingest even if already processed
            
        Returns:
            Dictionary with ingestion statistics
            
        Raises:
            DocumentNotFoundException: If document doesn't exist
        """
        start_time = time.time()
        
        # Get document
        result = await db.execute(
            select(Document).where(Document.id == document_id)
        )
        document = result.scalar_one_or_none()
        
        if not document:
            raise DocumentNotFoundException(document_id)
        
        # Check if already ingested
        if not force:
            result = await db.execute(
                select(DocumentChunk).where(DocumentChunk.document_id == document_id)
            )
            existing_chunks = result.scalars().all()
            
            if existing_chunks:
                logger.info(
                    "document_already_ingested",
                    document_id=document_id,
                    num_chunks=len(existing_chunks),
                )
                return {
                    "document_id": document_id,
                    "status": "already_ingested",
                    "num_chunks": len(existing_chunks),
                    "duration": 0,
                }
        
        # Delete existing chunks if force=True
        if force:
            await db.execute(
                delete(DocumentChunk).where(DocumentChunk.document_id == document_id)
            )
            await db.commit()
            logger.info(
                "deleted_existing_chunks",
                document_id=document_id,
            )
        
        logger.info(
            "ingestion_started",
            document_id=document_id,
            content_length=len(document.content),
        )
        
        # Chunk the document
        chunks = self.chunker.chunk_text(document.content)
        
        if not chunks:
            logger.warning(
                "no_chunks_generated",
                document_id=document_id,
            )
            return {
                "document_id": document_id,
                "status": "no_content",
                "num_chunks": 0,
                "duration": time.time() - start_time,
            }
        
        # Generate embeddings for chunks
        chunk_texts = [chunk[0] for chunk in chunks]
        embeddings = await self.embedding_service.generate_embeddings_batch(chunk_texts)
        
        # Create chunk records
        chunk_records = []
        for idx, ((chunk_text, start_char, end_char), embedding) in enumerate(zip(chunks, embeddings)):
            token_count = self.chunker.count_tokens(chunk_text)
            
            chunk_record = DocumentChunk(
                document_id=document_id,
                content=chunk_text,
                chunk_index=idx,
                embedding=embedding,
                token_count=token_count,
                start_char=start_char,
                end_char=end_char,
            )
            chunk_records.append(chunk_record)
        
        # Save to database
        db.add_all(chunk_records)
        await db.commit()
        
        duration = time.time() - start_time
        
        logger.info(
            "ingestion_completed",
            document_id=document_id,
            num_chunks=len(chunk_records),
            total_tokens=sum(c.token_count for c in chunk_records),
            duration=f"{duration:.2f}s",
        )
        
        return {
            "document_id": document_id,
            "status": "ingested",
            "num_chunks": len(chunk_records),
            "total_tokens": sum(c.token_count for c in chunk_records),
            "duration": duration,
        }
    
    async def get_ingestion_status(
        self,
        db: AsyncSession,
        document_id: int
    ) -> dict:
        """
        Get ingestion status for a document
        
        Args:
            db: Database session
            document_id: ID of document
            
        Returns:
            Dictionary with ingestion status
        """
        # Check if document exists
        result = await db.execute(
            select(Document).where(Document.id == document_id)
        )
        document = result.scalar_one_or_none()
        
        if not document:
            raise DocumentNotFoundException(document_id)
        
        # Get chunks
        result = await db.execute(
            select(DocumentChunk).where(DocumentChunk.document_id == document_id)
        )
        chunks = result.scalars().all()
        
        if not chunks:
            return {
                "document_id": document_id,
                "ingested": False,
                "num_chunks": 0,
            }
        
        return {
            "document_id": document_id,
            "ingested": True,
            "num_chunks": len(chunks),
            "total_tokens": sum(c.token_count for c in chunks),
        }
