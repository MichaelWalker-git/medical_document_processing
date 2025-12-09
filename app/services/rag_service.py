"""
RAG service for question answering using vector search
"""
import time
from typing import List, Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text

from app.models.document_chunk import DocumentChunk
from app.models.document import Document
from app.services.embedding_service import get_embedding_service
from app.services.bedrock_service import get_bedrock_service
from app.core.logging import get_logger

logger = get_logger(__name__)


class RAGService:
    """Service for Retrieval-Augmented Generation (RAG)"""
    
    def __init__(self):
        """Initialize RAG service"""
        self.embedding_service = get_embedding_service()
        self.bedrock_service = get_bedrock_service()
    
    async def answer_question(
        self,
        db: AsyncSession,
        question: str,
        top_k: int = 5,
        document_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Answer a question using RAG
        
        Args:
            db: Database session
            question: Question to answer
            top_k: Number of chunks to retrieve
            document_id: Optional document ID to restrict search
            
        Returns:
            Dictionary with answer, sources, and metadata
        """
        start_time = time.time()
        
        logger.info(
            "rag_question_started",
            question_length=len(question),
            top_k=top_k,
            document_id=document_id,
        )
        
        # Generate embedding for question
        query_embedding = await self.embedding_service.generate_embedding(question)
        
        # Perform vector similarity search
        relevant_chunks = await self._vector_search(
            db=db,
            query_embedding=query_embedding,
            top_k=top_k,
            document_id=document_id,
        )
        
        if not relevant_chunks:
            logger.warning(
                "no_relevant_chunks",
                question=question[:100],
            )
            return {
                "answer": "I could not find any relevant information to answer this question.",
                "sources": [],
                "num_sources": 0,
                "confidence": 0.0,
                "duration": time.time() - start_time,
            }
        
        # Build context from chunks
        context = self._build_context(relevant_chunks)
        
        # Generate answer using LLM
        prompt = self._build_rag_prompt(question, context)
        answer = await self.bedrock_service.generate_text(
            prompt=prompt,
            max_tokens=500,
        )
        
        # Format sources
        sources = []
        for chunk, distance in relevant_chunks:
            sources.append({
                "document_id": chunk.document_id,
                "chunk_id": chunk.id,
                "chunk_index": chunk.chunk_index,
                "content": chunk.content[:200] + "..." if len(chunk.content) > 200 else chunk.content,
                "similarity_score": 1.0 - distance,  # Convert distance to similarity
            })
        
        duration = time.time() - start_time
        
        logger.info(
            "rag_answer_generated",
            num_sources=len(sources),
            answer_length=len(answer),
            duration=f"{duration:.2f}s",
        )
        
        return {
            "answer": answer,
            "sources": sources,
            "num_sources": len(sources),
            "confidence": sources[0]["similarity_score"] if sources else 0.0,
            "duration": duration,
        }
    
    async def _vector_search(
        self,
        db: AsyncSession,
        query_embedding: List[float],
        top_k: int,
        document_id: Optional[int] = None,
    ) -> List[tuple]:
        """
        Perform vector similarity search
        
        Args:
            db: Database session
            query_embedding: Query embedding vector
            top_k: Number of results to return
            document_id: Optional document ID filter
            
        Returns:
            List of (chunk, distance) tuples
        """
        # Convert embedding to pgvector format
        embedding_str = "[" + ",".join(map(str, query_embedding)) + "]"
        
        # Build query with optional document filter
        if document_id:
            query = text("""
                SELECT id, document_id, content, chunk_index, token_count,
                       embedding <-> :embedding::vector AS distance
                FROM document_chunks
                WHERE document_id = :document_id
                ORDER BY distance
                LIMIT :limit
            """)
            params = {
                "embedding": embedding_str,
                "document_id": document_id,
                "limit": top_k,
            }
        else:
            query = text("""
                SELECT id, document_id, content, chunk_index, token_count,
                       embedding <-> :embedding::vector AS distance
                FROM document_chunks
                ORDER BY distance
                LIMIT :limit
            """)
            params = {
                "embedding": embedding_str,
                "limit": top_k,
            }
        
        result = await db.execute(query, params)
        rows = result.fetchall()
        
        # Convert rows to chunk objects with distances
        chunks_with_distances = []
        for row in rows:
            chunk = DocumentChunk(
                id=row[0],
                document_id=row[1],
                content=row[2],
                chunk_index=row[3],
                token_count=row[4],
            )
            distance = row[5]
            chunks_with_distances.append((chunk, distance))
        
        logger.info(
            "vector_search_completed",
            num_results=len(chunks_with_distances),
            top_distance=chunks_with_distances[0][1] if chunks_with_distances else None,
        )
        
        return chunks_with_distances
    
    def _build_context(
        self,
        chunks_with_distances: List[tuple],
        max_context_length: int = 3000,
    ) -> str:
        """
        Build context string from retrieved chunks
        
        Args:
            chunks_with_distances: List of (chunk, distance) tuples
            max_context_length: Maximum context length in characters
            
        Returns:
            Formatted context string
        """
        context_parts = []
        current_length = 0
        
        for idx, (chunk, distance) in enumerate(chunks_with_distances):
            chunk_text = chunk.content
            
            # Add chunk with metadata
            chunk_part = f"[Source {idx + 1}]\n{chunk_text}\n"
            
            if current_length + len(chunk_part) > max_context_length:
                break
            
            context_parts.append(chunk_part)
            current_length += len(chunk_part)
        
        return "\n".join(context_parts)
    
    def _build_rag_prompt(self, question: str, context: str) -> str:
        """
        Build RAG prompt for LLM
        
        Args:
            question: User's question
            context: Retrieved context
            
        Returns:
            Formatted prompt
        """
        prompt = f"""You are a helpful medical AI assistant. Answer the following question based on the provided context from medical documents.

Context:
{context}

Question: {question}

Instructions:
- Answer the question accurately based on the context provided
- If the context doesn't contain enough information to answer fully, say so
- Cite which source(s) you used (e.g., "According to Source 1...")
- Be concise but complete
- Use medical terminology appropriately

Answer:"""
        
        return prompt


# Singleton instance
_rag_service: Optional[RAGService] = None


def get_rag_service() -> RAGService:
    """Get or create RAG service singleton"""
    global _rag_service
    if _rag_service is None:
        _rag_service = RAGService()
    return _rag_service
