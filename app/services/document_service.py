"""
Document service layer - business logic for document operations
"""
from typing import Optional
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import SQLAlchemyError

from app.models.document import Document
from app.schemas.document import DocumentCreate, DocumentUpdate
from app.core.exceptions import DocumentNotFoundException, DatabaseException
from app.core.logging import get_logger

logger = get_logger(__name__)


class DocumentService:
    """Service for document operations"""
    
    @staticmethod
    async def create_document(
        db: AsyncSession,
        document_data: DocumentCreate
    ) -> Document:
        """
        Create a new document
        
        Args:
            db: Database session
            document_data: Document creation data
            
        Returns:
            Created document
            
        Raises:
            DatabaseException: If database operation fails
        """
        try:
            document = Document(**document_data.model_dump())
            db.add(document)
            await db.flush()
            await db.refresh(document)
            
            logger.info(
                "document_created",
                document_id=document.id,
                title=document.title,
            )
            
            return document
            
        except SQLAlchemyError as e:
            logger.error("document_creation_failed", error=str(e))
            raise DatabaseException(f"Failed to create document: {str(e)}")
    
    @staticmethod
    async def get_document(
        db: AsyncSession,
        document_id: int
    ) -> Document:
        """
        Get a document by ID
        
        Args:
            db: Database session
            document_id: Document ID
            
        Returns:
            Document
            
        Raises:
            DocumentNotFoundException: If document not found
        """
        try:
            stmt = select(Document).where(Document.id == document_id)
            result = await db.execute(stmt)
            document = result.scalar_one_or_none()
            
            if not document:
                raise DocumentNotFoundException(document_id)
            
            return document
            
        except DocumentNotFoundException:
            raise
        except SQLAlchemyError as e:
            logger.error("document_retrieval_failed", document_id=document_id, error=str(e))
            raise DatabaseException(f"Failed to retrieve document: {str(e)}")
    
    @staticmethod
    async def list_documents(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        sort_by: str = "created_at",
        order: str = "desc"
    ) -> tuple[list[Document], int]:
        """
        List documents with pagination
        
        Args:
            db: Database session
            skip: Number of records to skip
            limit: Maximum number of records to return
            sort_by: Field to sort by
            order: Sort order (asc or desc)
            
        Returns:
            Tuple of (documents list, total count)
            
        Raises:
            DatabaseException: If database operation fails
        """
        try:
            # Build query
            stmt = select(Document)
            
            # Add sorting
            sort_column = getattr(Document, sort_by, Document.created_at)
            if order.lower() == "desc":
                stmt = stmt.order_by(sort_column.desc())
            else:
                stmt = stmt.order_by(sort_column.asc())
            
            # Add pagination
            stmt = stmt.offset(skip).limit(limit)
            
            # Execute query
            result = await db.execute(stmt)
            documents = result.scalars().all()
            
            # Get total count
            count_stmt = select(func.count()).select_from(Document)
            total_result = await db.execute(count_stmt)
            total = total_result.scalar()
            
            logger.info(
                "documents_listed",
                count=len(documents),
                total=total,
                skip=skip,
                limit=limit,
            )
            
            return list(documents), total
            
        except SQLAlchemyError as e:
            logger.error("document_listing_failed", error=str(e))
            raise DatabaseException(f"Failed to list documents: {str(e)}")
    
    @staticmethod
    async def update_document(
        db: AsyncSession,
        document_id: int,
        document_data: DocumentUpdate
    ) -> Document:
        """
        Update a document
        
        Args:
            db: Database session
            document_id: Document ID
            document_data: Document update data
            
        Returns:
            Updated document
            
        Raises:
            DocumentNotFoundException: If document not found
            DatabaseException: If database operation fails
        """
        try:
            # Get existing document
            document = await DocumentService.get_document(db, document_id)
            
            # Update fields
            update_data = document_data.model_dump(exclude_unset=True)
            for field, value in update_data.items():
                setattr(document, field, value)
            
            await db.flush()
            await db.refresh(document)
            
            logger.info(
                "document_updated",
                document_id=document.id,
                updated_fields=list(update_data.keys()),
            )
            
            return document
            
        except DocumentNotFoundException:
            raise
        except SQLAlchemyError as e:
            logger.error("document_update_failed", document_id=document_id, error=str(e))
            raise DatabaseException(f"Failed to update document: {str(e)}")
    
    @staticmethod
    async def delete_document(
        db: AsyncSession,
        document_id: int
    ) -> None:
        """
        Delete a document (and cascade to chunks and extractions)
        
        Args:
            db: Database session
            document_id: Document ID
            
        Raises:
            DocumentNotFoundException: If document not found
            DatabaseException: If database operation fails
        """
        try:
            # Get existing document
            document = await DocumentService.get_document(db, document_id)
            
            # Delete document (cascades to chunks and extractions)
            await db.delete(document)
            await db.flush()
            
            logger.info(
                "document_deleted",
                document_id=document_id,
                title=document.title,
            )
            
        except DocumentNotFoundException:
            raise
        except SQLAlchemyError as e:
            logger.error("document_deletion_failed", document_id=document_id, error=str(e))
            raise DatabaseException(f"Failed to delete document: {str(e)}")
